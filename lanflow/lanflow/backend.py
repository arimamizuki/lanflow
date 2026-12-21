from __future__ import annotations

from .numeric import UINT_BITS

from dataclasses import fields, is_dataclass

from .ast import (
    ArrayLiteral, AssignStmt, AsyncExpr, AwaitExpr, BinaryExpr, BoolLiteral, BorrowExpr, BreakStmt, CallExpr,
    CastExpr, CharLiteral, ComptimeExpr, ContinueStmt, DerefAssignStmt, DerefExpr, DoWhileStmt, ExprStmt, FieldAssignStmt,
    FieldExpr, FloatLiteral, ForStmt, FunctionDecl, IfExpr, IfStmt,
    IndexAssignStmt, IndexExpr, IntLiteral, LambdaExpr, LetStmt, MapLiteral, MatchExpr,
    MatchStmt, NameExpr, Program, RangeExpr, RecordLiteral, ReturnStmt,
    SelectStmt, SpawnStmt, StageDecl, PipelineDecl, StringLiteral, TupleLiteral, TryExpr, UnaryExpr, WhileStmt,
)
from .errors import LanFlowError
from .monomorph import monomorphize_program
from .native_stdlib import BYTES_BUILTINS, BYTES_RUNTIME, NATIVE_BUILTINS, SUSPENDING_TCP, UTF8_RUNTIME, native_headers, native_runtime
from .typesys import ANY, BOOL, BYTES, CANCEL_TOKEN, CHAR, FLOAT, INT, PY_VALUE, TEXT, UNIT, Type, TypeChecker, convert_type


def _sanitize_c_id(name: str) -> str:
    return "".join(ch if ch.isalnum() or ch == "_" else "_" for ch in name)


def _node_matches(node, pred) -> bool:
    if pred(node):
        return True
    if isinstance(node, (list, tuple)):
        return any(_node_matches(item, pred) for item in node)
    if is_dataclass(node):
        return any(
            _node_matches(getattr(node, item.name), pred)
            for item in fields(node)
            if item.name != "span"
        )
    return False


def _node_modifies_var(node, targets: set[str]) -> bool:
    return _node_matches(
        node,
        lambda n: isinstance(n, (AssignStmt, LetStmt, ForStmt)) and n.name in targets,
    )


def _is_arena_alloc_node(node) -> bool:
    if isinstance(node, (ArrayLiteral, MapLiteral)):
        return True
    if isinstance(node, CallExpr) and isinstance(node.callee, NameExpr) and node.callee.name in {
        "text_slice", "text_from_utf8", "tcp_read_bytes", "py_text", "read_file", "text_split", "text_replace", "text_join", "int_to_text", "program_args",
    }:
        return True
    if isinstance(node, CallExpr) and isinstance(node.callee, FieldExpr) and node.callee.field_name == "push":
        return True
    if isinstance(node, IndexAssignStmt):
        coll_t = getattr(node.target.collection, "inferred_type", None)
        return coll_t is None or coll_t.name == "Map"
    if isinstance(node, LambdaExpr) and bool(getattr(node, "captured_vars", [])):
        return True
    if isinstance(node, BinaryExpr) and node.operator == "+":
        lt = getattr(node.left, "inferred_type", None)
        rt = getattr(node.right, "inferred_type", None)
        return lt == TEXT or rt == TEXT
    return False


_CHANNEL_BUFFERS = r"""
/* One block per published payload. Only the winning producer constructs it.
   A successful dequeue links the block into exactly one lifetime. */
static LFArena lf_rt_messages = {0};
static inline LFArenaBlock *lf_message_alloc(size_t size) {
    if (size > SIZE_MAX - sizeof(LFArenaBlock)) abort();
    LFArenaBlock *block = (LFArenaBlock *)malloc(sizeof(*block) + size);
    if (!block) abort();
    block->used = block->cap = size;
    block->next = NULL;
    return block;
}
static inline LFArenaBlock *lf_message_copy(const void *src, size_t size) {
    LFArenaBlock *block = lf_message_alloc(size);
    memcpy(block->data, src, size);
    return block;
}
static inline void lf_message_take(LFArena *arena, LFArenaBlock *block) {
    if (!block) return;
    if (arena) {
        block->next = arena->head;
        arena->head = block;
    } else {
        lf_mutex_base_lock(&lf_rt_mu);
        block->next = lf_rt_messages.head;
        lf_rt_messages.head = block;
        lf_mutex_base_unlock(&lf_rt_mu);
    }
}
"""


class _CEmitter:
    def __init__(self, program: Program, *, debug_info: bool = False, source_name: str | None = None):
        self.program = program
        self.debug_info = debug_info
        self.dbg_file = (source_name or "main.lf").replace("\\", "/").replace('"', '\\"')
        self.stages = {stage.name: stage for stage in getattr(program, "stages", [])}
        self.pipelines = {pipeline.name: pipeline for pipeline in getattr(program, "pipelines", [])}
        self.used_pipelines: set[str] = set()
        self._collect_used_pipelines(getattr(program, "functions", []))
        self.records = {r.name: r for r in program.records}
        self.enums = {e.name: e for e in program.enums}
        self.equality_helpers: dict[Type, tuple[str, str, str]] = {}
        self.needs_unsigned_divisor = False
        self.needs_unsigned_check = False
        self.aliases = {a.name: a.target for a in program.type_aliases}
        self.byte_externs = {
            ext.name: self._resolve_type(ext.return_type) == BYTES
            for ext in getattr(program, "externs", [])
            if self._resolve_type(ext.return_type) == BYTES
            or any(self._resolve_type(p.type_name) == BYTES for p in ext.params)
        }
        self.tmp_counter = 0
        self.current_return: Type = UNIT
        self.use_local_arena = False
        self.arena_needed = False
        self.any_arena_used = False

        self.options: dict[str, Type] = {}
        self.results: dict[str, tuple[Type, Type]] = {}
        self.tuples: dict[str, tuple[Type, ...]] = {}
        self.arrays: dict[str, Type] = {}
        self.maps: dict[str, tuple[Type, Type]] = {}
        self.uses_text_concat = False
        self.uses_stdlib_file = False
        self.uses_stdlib_text = False
        self.uses_text_bytes = False
        self.uses_text_slice = False
        self.uses_bytes = False
        self.uses_program_args = self._program_uses_args()
        self.py_imports = {d.alias: d for d in getattr(program, "py_imports", [])}
        self.uses_python = bool(self.py_imports)
        self.py_box_types: dict[str, Type] = {}
        self.safe_loop_indices: dict[str, set[str]] = {}
        self.uses_concurrency = self._program_uses_concurrency()
        self.user_functions = {fn.name for fn in program.functions}
        self.native_builtins = {
            name for name in NATIVE_BUILTINS
            if _node_matches(program, lambda node: isinstance(node, CallExpr)
                             and isinstance(node.callee, NameExpr) and node.callee.name == name)
        }
        self.uses_net = any(name.startswith("tcp_") for name in self.native_builtins)
        self.uses_clock = self.uses_net or bool(self.native_builtins & {"now_ms", "sleep_ms"})
        self.uses_reactor = False
        if self.uses_net:
            self.ctype(Type("Result", (INT, TEXT)))
            self.ctype(Type("Result", (TEXT, TEXT)))
        if self.native_builtins & {"tcp_read_bytes", "tcp_write_bytes"}:
            self.ctype(Type("Result", (BYTES, TEXT)))
        if "text_from_utf8" in self.native_builtins:
            self.ctype(Type("Result", (TEXT, TEXT)))
        if "env_get" in self.native_builtins:
            self.ctype(Type("Option", (TEXT,)))
        self.channels: dict[str, Type] = {}
        self.mutexes: dict[str, Type] = {}
        self.atomics: dict[str, Type] = {}
        self.futures: dict[str, Type] = {}
        self.fn_types: dict[str, tuple[str, tuple[Type, ...], Type]] = {}
        self.task_protos: list[str] = []
        self.task_defs: list[str] = []
        self.in_main = False
        self.async_future_tag: str | None = None
        self.async_future_elem: Type | None = None
        self.stmt_py_tmps: list[str] = []
        self.block_py_locals_stack: list[list[str]] = []
        self.loop_cleanup_stack: list[tuple[int, str | None]] = []
        self.heap_var_names: set[str] = set()
        self.stage_finish_lines: list[str] | None = None

    def _wrap_owned_py(self, expr_code: str, prelude: list[str] | None) -> str:
        if prelude is None:
            return expr_code
        tmp = self._next_tmp("_pytmp_")
        prelude.append(f"LF_PyValue {tmp} = {expr_code};")
        self.stmt_py_tmps.append(tmp)
        return tmp

    def _emit_py_decref_tmps(self, out: list[str], ind: str) -> None:
        if self.stmt_py_tmps:
            for pt in reversed(self.stmt_py_tmps):
                out.append(f"{ind}Py_XDECREF({pt});")
            self.stmt_py_tmps.clear()

    def _emit_py_decref_frames(self, out: list[str], ind: str, start_depth: int = 0, keep_var: str | None = None) -> None:
        for frame in reversed(self.block_py_locals_stack[start_depth:]):
            for name in reversed(frame):
                if name != keep_var:
                    out.append(f"{ind}Py_XDECREF({name});")

    def _is_py_local(self, name: str) -> bool:
        return any(name in frame for frame in self.block_py_locals_stack)

    def _loop_can_rewind_arena(self, body) -> bool:
        if not self.use_local_arena:
            return False
        if not _node_matches(body, self._may_allocate):
            return False
        if _node_matches(body, lambda n: isinstance(n, ReturnStmt)):
            return False
        if not self.heap_var_names:
            return True

        def mutates_outer_heap(n) -> bool:
            if isinstance(n, AssignStmt):
                return n.name in self.heap_var_names
            if isinstance(n, (FieldAssignStmt, IndexAssignStmt)):
                root = n.target
                while isinstance(root, (FieldExpr, IndexExpr)):
                    root = root.target if isinstance(root, FieldExpr) else root.collection
                return isinstance(root, NameExpr) and root.name in self.heap_var_names
            if isinstance(n, CallExpr) and isinstance(n.callee, FieldExpr) and n.callee.field_name in {"push", "pop", "set", "clear"}:
                root = n.callee.target
                while isinstance(root, (FieldExpr, IndexExpr)):
                    root = root.target if isinstance(root, FieldExpr) else root.collection
                return isinstance(root, NameExpr) and root.name in self.heap_var_names
            if isinstance(n, DerefAssignStmt):
                return True
            return False

        return not _node_matches(body, mutates_outer_heap)

    def _next_tmp(self, prefix: str = "_t") -> str:
        self.tmp_counter += 1
        return f"{prefix}{self.tmp_counter}"

    def _resolve_type(self, type_or_name, seen: set[str] | None = None) -> Type:
        obj = convert_type(type_or_name) if hasattr(type_or_name, "name") else type_or_name
        seen = set() if seen is None else seen
        if obj.name in self.aliases:
            if obj.name in seen:
                raise LanFlowError(f"recursive type alias {obj.name}")
            return self._resolve_type(self.aliases[obj.name], seen | {obj.name})
        if obj.args:
            return Type(obj.name, tuple(self._resolve_type(arg, seen) for arg in obj.args))
        return obj

    def _collect_used_pipelines(self, node) -> None:
        if node is None:
            return
        if isinstance(node, CallExpr) and isinstance(node.callee, NameExpr):
            if node.callee.name in self.pipelines:
                self.used_pipelines.add(node.callee.name)
        if isinstance(node, (list, tuple)):
            for item in node:
                self._collect_used_pipelines(item)
        elif hasattr(node, "__dict__"):
            for key, value in vars(node).items():
                if key not in {"span", "inferred_type", "captured_vars"}:
                    self._collect_used_pipelines(value)

    def _node_uses_concurrency(self, node) -> bool:
        if node is None:
            return False
        if isinstance(node, FunctionDecl) and getattr(node, "is_async", False):
            return True
        if isinstance(node, (SpawnStmt, SelectStmt, AsyncExpr, AwaitExpr)):
            return True
        if isinstance(node, CallExpr) and isinstance(node.callee, NameExpr):
            if node.callee.name in {
                "channel", "send", "recv", "recv_cancel", "select", "close",
                "mutex", "lock", "unlock", "mutex_get", "mutex_set",
                "atomic", "atomic_load", "atomic_store", "atomic_add",
                "cancel_token", "cancel", "is_cancelled",
            }:
                return True
            if node.callee.name in self.pipelines:
                return True
        if isinstance(node, (list, tuple)):
            return any(self._node_uses_concurrency(x) for x in node)
        if hasattr(node, "__dict__"):
            for k, v in vars(node).items():
                if k in {"span", "inferred_type", "captured_vars"}:
                    continue
                if self._node_uses_concurrency(v):
                    return True
        return False

    def _program_uses_concurrency(self) -> bool:
        for fn in self.program.functions:
            if getattr(fn, "is_async", False) or self._node_uses_concurrency(fn.body):
                return True
        for impl in self.program.impls:
            for m in impl.methods:
                if getattr(m, "is_async", False) or self._node_uses_concurrency(m.body):
                    return True
        return False

    def _program_uses_args(self) -> bool:
        def _has_args_call(n) -> bool:
            return isinstance(n, CallExpr) and isinstance(n.callee, NameExpr) and n.callee.name == "program_args"

        for fn in self.program.functions:
            if _node_matches(fn.body, _has_args_call):
                return True
        for impl in self.program.impls:
            for m in impl.methods:
                if _node_matches(m.body, _has_args_call):
                    return True
        for stage in getattr(self.program, "stages", []):
            if _node_matches(stage.body, _has_args_call):
                return True
        return False

    def _is_heap_free_type(self, type_or_name, seen: set[str] | None = None) -> bool:
        t = self._resolve_type(type_or_name)
        if t.name in {"Array", "Map", "Text", "Bytes", "Channel", "Mutex", "Atomic", "Future", "CancelToken", "Fn"}:
            return False
        if t.name == "Ref" and len(t.args) == 1:
            return True
        if t.name == "MutRef" and len(t.args) == 1:
            return self._is_heap_free_type(t.args[0], seen)
        if t.name in self.records:
            seen = set() if seen is None else seen
            if t.name in seen:
                return True
            rec = self.records[t.name]
            return all(self._is_heap_free_type(f.type_name, seen | {t.name}) for f in rec.fields)
        if t.name in self.enums:
            seen = set() if seen is None else seen
            if t.name in seen:
                return True
            enum = self.enums[t.name]
            return all(
                self._is_heap_free_type(pt, seen | {t.name})
                for v in enum.variants
                for pt in v.payload_types
            )
        if t.args:
            return all(self._is_heap_free_type(arg, seen) for arg in t.args)
        return True

    def _message_fields(self, elem: Type) -> list[tuple[str, str, Type]]:
        """Return guarded buffer paths only if the entire value can be copied."""
        paths = []

        def visit(t, path, guard, seen):
            if t in {TEXT, BYTES}:
                paths.append((path, guard, t))
                return True
            if t.name == "Option" and len(t.args) == 1:
                return visit(t.args[0], path + ".value", guard + path + ".is_some && ", seen)
            if t.name == "Result" and len(t.args) == 2:
                return (visit(t.args[0], path + ".ok", guard + path + ".is_ok && ", seen)
                        and visit(t.args[1], path + ".err", guard + "!" + path + ".is_ok && ", seen))
            if t.name == "Tuple":
                return all(visit(part, f"{path}._{i}", guard, seen) for i, part in enumerate(t.args))
            if t.name in self.records and not t.args and t.name not in seen:
                return all(visit(self._resolve_type(f.type_name), f"{path}.{f.name}", guard, seen | {t.name})
                           for f in self.records[t.name].fields)
            if t.name in self.enums and not t.args and t.name not in seen:
                for variant in self.enums[t.name].variants:
                    active = guard + f"{path}.tag == {t.name}_TAG_{variant.name} && "
                    for i, part in enumerate(variant.payload_types):
                        field = f"{path}.as.{variant.name}._{i}"
                        if not visit(self._resolve_type(part), field, active, seen | {t.name}):
                            return False
                return True
            # References, handles and mutable containers retain their previous lifetime.
            return t in {INT, BOOL, CHAR, FLOAT, UNIT} or t.name in {"UInt8", "UInt16", "UInt32", "UInt64"}

        return paths if visit(self._resolve_type(elem), "v", "", set()) else []

    def _snapshot_fields(self, paths: list[tuple[str, str, Type]]) -> list[str]:
        # All active fields share a single allocation that the queue already
        # knows how to transfer or release. Never read an inactive union arm.
        lines = ["    size_t total = 0;"]
        copies = []
        for i, (path, guard, ty) in enumerate(paths):
            if ty == TEXT:
                size = f"{guard}{path} ? strlen({path}) + 1u : 0"
                source, cast = path, "(const char *)"
            else:
                size = f"{guard}{path}.len > LF_BYTES_INLINE ? (size_t){path}.len : 0"
                source, cast = path + ".storage.ptr", ""
            lines.extend([
                f"    size_t n{i} = {size};",
                f"    if (n{i} > SIZE_MAX - total) abort();",
                f"    total += n{i};",
            ])
            copies.extend([
                f"        if (n{i}) {{",
                f"            memcpy(dst, {source}, n{i});",
                f"            {source} = {cast}dst;",
                f"            dst += n{i};",
                "        }",
            ])
        return lines + [
            "    slot->payload = total ? lf_message_alloc(total) : NULL;",
            "    if (slot->payload) {",
            "        unsigned char *dst = slot->payload->data;",
            *copies,
            "    }",
        ]

    def _may_allocate(self, node) -> bool:
        if isinstance(node, CallExpr) and isinstance(node.callee, NameExpr) and self.byte_externs.get(node.callee.name):
            return True
        if isinstance(node, CallExpr) and isinstance(node.callee, NameExpr) and node.callee.name in {"recv", "recv_cancel", "select"}:
            t = getattr(node, "inferred_type", None)
            return bool(t and self._message_fields(t))
        return _is_arena_alloc_node(node)

    def _is_arena_safe_param_type(self, type_or_name) -> bool:
        t = self._resolve_type(type_or_name)
        if t.name in {"FileCap", "CancelToken"}:
            return True
        if t.name == "Channel" and t.args and self._message_fields(t.args[0]):
            return True  # The queue owns a snapshot of the active buffers.
        if t.name in {"Channel", "Mutex", "Atomic"} and len(t.args) == 1:
            return self._is_heap_free_type(t.args[0])
        return self._is_heap_free_type(t)

    def _node_escapes_concurrency(self, node) -> bool:
        def _escapes(n) -> bool:
            if isinstance(n, (SpawnStmt, AsyncExpr)):
                return True
            if self.uses_concurrency and isinstance(n, LambdaExpr) and bool(getattr(n, "captured_vars", [])):
                return True
            if isinstance(n, CallExpr) and isinstance(n.callee, NameExpr):
                cname = n.callee.name
                if cname in self.pipelines:
                    return True
                if self.uses_concurrency and cname in self.user_functions and any(
                    not self._is_heap_free_type(arg.inferred_type) for arg in n.arguments
                    if getattr(arg, "inferred_type", None) is not None
                ):
                    # A callee can publish the buffer to a channel.
                    return True
                if cname in {"send", "mutex_set", "atomic_store"} and len(n.arguments) >= 2:
                    vt = getattr(n.arguments[1], "inferred_type", None)
                    ch = getattr(n.arguments[0], "inferred_type", None)
                    if cname == "send" and ch and ch.args and self._message_fields(ch.args[0]):
                        return False
                    if vt is None or not self._is_heap_free_type(vt):
                        return True
            return False

        return _node_matches(node, _escapes)

    def _fn_can_use_local_arena(self, fn: FunctionDecl) -> bool:
        if self._node_escapes_concurrency(fn.body):
            return False
        if not self._is_heap_free_type(fn.return_type):
            return False
        if not all(self._is_arena_safe_param_type(p.type_name) for p in fn.params):
            return False
        return _node_matches(fn.body, self._may_allocate)

    def _channel_arena(self, elem: Type) -> str:
        return f", {self._arena_arg()}" if self._message_fields(elem) else ""

    def _arena_arg(self) -> str:
        if self.use_local_arena:
            self.arena_needed = True
            return "&_arena"
        return "NULL"

    def _mangle(self, type_obj: Type) -> str:
        t = self._resolve_type(type_obj)
        if not t.args:
            return _sanitize_c_id(t.name)
        return f"{_sanitize_c_id(t.name)}_{'_'.join(self._mangle(arg) for arg in t.args)}"

    def _field_ctype(self, type_obj: Type) -> str:
        t = self._resolve_type(type_obj)
        if t == UNIT:
            return "int32_t"
        return self.ctype(t)

    def _equal(self, t: Type, a: str, b: str) -> str:
        """Compare values without reading padding or inactive union fields."""
        t = self._resolve_type(t)
        if t == TEXT:
            return f"(strcmp({a}, {b}) == 0)"
        if t == BYTES:
            self.uses_bytes = True
            return f"(lf_bytes_cmp({a}, {b}) == 0)"
        if t.name in self.enums and not any(v.payload_types for v in self.enums[t.name].variants):
            return f"({a} == {b})"
        if t.name not in self.enums and t.name not in self.records and t.name not in {"Tuple", "Array"}:
            if t.args:
                raise LanFlowError(f"C11 equality not implemented for {t}")
            return f"({a} == {b})"
        if t not in self.equality_helpers:
            # Register before descending. A nested array can refer back to its parent.
            name = f"lf_equal_{len(self.equality_helpers)}"
            ty = self._field_ctype(t)
            proto = f"static inline bool {name}({ty} a, {ty} b)"
            self.equality_helpers[t] = (name, proto, "")

            def fields(items):
                return " && ".join(self._equal(typ, "a." + field, "b." + field)
                                    for field, typ in items) or "true"

            if t.name == "Array":
                eq = self._equal(t.args[0], "a.data[i]", "b.data[i]")
                body = ["if (a.len != b.len) return false;",
                        f"for (int32_t i = 0; i < a.len; ++i) if (!{eq}) return false;",
                        "return true;"]
            elif t.name in self.enums:
                body = ["if (a.tag != b.tag) return false;", "switch (a.tag) {"]
                for v in self.enums[t.name].variants:
                    eq = fields((f"as.{v.name}._{i}", pt) for i, pt in enumerate(v.payload_types))
                    body.append(f"case {t.name}_TAG_{v.name}: return {eq};")
                body.append("default: return false; }")
            else:
                items = ([(f"_{i}", pt) for i, pt in enumerate(t.args)] if t.name == "Tuple" else
                         [(f.name, f.type_name) for f in self.records[t.name].fields])
                body = [f"return {fields(items)};"]
            self.equality_helpers[t] = (name, proto, proto + " {\n    " + "\n    ".join(body) + "\n}")
        return f"{self.equality_helpers[t][0]}({a}, {b})"

    def aggregate_comparison(self, op: str, t: Type | None, a: str, b: str) -> str | None:
        if op not in {"==", "!="} or t is None:
            return None
        t = self._resolve_type(t)
        if t.name not in self.enums and t.name not in self.records and t.name not in {"Tuple", "Array"}:
            return None
        equal = self._equal(t, a, b)
        return equal if op == "==" else f"(!{equal})"

    def ctype(self, type_name, seen: set[str] | None = None) -> str:
        obj = self._resolve_type(type_name, seen)
        if obj.args:
            specialized = f"{obj.name}_{'_'.join(self._mangle(arg) for arg in obj.args)}"
            if specialized in self.records or specialized in self.enums:
                return specialized
        if obj == BYTES:
            self.uses_bytes = True
            return "LFBytes"
        scalar = {
            "Int32": "int32_t",
            "Float64": "double",
            "Bool": "bool",
            "Char": "char",
            "Text": "const char *",
            "Unit": "void",
            "UInt8": "uint8_t",
            "UInt16": "uint16_t",
            "UInt32": "uint32_t",
            "UInt64": "uint64_t",
        }
        if obj.name == "PyValue" and not obj.args:
            self.uses_python = True
            return "LF_PyValue"
        if obj == CANCEL_TOKEN or (obj.name == "CancelToken" and not obj.args):
            self.uses_concurrency = True
            return "LFCancelToken"
        if obj.name == "FileCap" and not obj.args:
            return "int32_t"
        if obj.name == "Channel" and len(obj.args) == 1:
            elem = INT if obj.args[0] == ANY else obj.args[0]
            self.ctype(elem)
            tag = self._mangle(elem)
            self.uses_concurrency = True
            self.channels.setdefault(tag, elem)
            self.ctype(Type("Option", (elem,)))
            return f"LFChannel_{tag}"
        if obj.name == "Mutex" and len(obj.args) == 1:
            elem = INT if obj.args[0] == ANY else obj.args[0]
            self.ctype(elem)
            tag = self._mangle(elem)
            self.uses_concurrency = True
            self.mutexes.setdefault(tag, elem)
            return f"LFMutex_{tag}"
        if obj.name == "Atomic" and len(obj.args) == 1:
            elem = INT if obj.args[0] == ANY else obj.args[0]
            self.ctype(elem)
            tag = self._mangle(elem)
            self.uses_concurrency = True
            self.atomics.setdefault(tag, elem)
            return f"LFAtomic_{tag}"
        if obj.name == "Future" and len(obj.args) == 1:
            elem = UNIT if obj.args[0] == ANY else obj.args[0]
            if elem != UNIT:
                self.ctype(elem)
            tag = self._mangle(elem)
            self.uses_concurrency = True
            self.futures.setdefault(tag, elem)
            return f"LFFuture_{tag}"
        if obj.name == "Fn" and len(obj.args) >= 1:
            param_ts = tuple(INT if a == ANY else self._resolve_type(a) for a in obj.args[:-1])
            ret_t = UNIT if obj.args[-1] == ANY else self._resolve_type(obj.args[-1])
            for pt in param_ts:
                self.ctype(pt)
            if ret_t != UNIT:
                self.ctype(ret_t)
            canon = Type("Fn", param_ts + (ret_t,))
            tag = self._mangle(canon)
            key = f"LFFn_{tag}"
            self.fn_types.setdefault(key, (tag, param_ts, ret_t))
            return key
        if obj.name in scalar and not obj.args:
            return scalar[obj.name]
        if obj.name in self.records and not obj.args:
            return obj.name
        if obj.name in self.enums and not obj.args:
            return obj.name
        if obj.name == "Option" and len(obj.args) == 1:
            inner = INT if obj.args[0] == ANY else obj.args[0]
            key = f"LFOption_{self._mangle(inner)}"
            self.options.setdefault(key, inner)
            return key
        if obj.name == "Result" and len(obj.args) == 2:
            ok_t = INT if obj.args[0] == ANY else obj.args[0]
            err_t = TEXT if obj.args[1] == ANY else obj.args[1]
            key = f"LFResult_{self._mangle(ok_t)}_{self._mangle(err_t)}"
            self.results.setdefault(key, (ok_t, err_t))
            return key
        if obj.name == "Tuple" and obj.args:
            key = "LFTuple_" + "_".join(self._mangle(arg) for arg in obj.args)
            self.tuples.setdefault(key, obj.args)
            return key
        if obj.name == "Array" and len(obj.args) == 1:
            elem = INT if obj.args[0] == ANY else obj.args[0]
            key = f"LFArray_{self._mangle(elem)}"
            self.arrays.setdefault(key, elem)
            return key
        if obj.name == "Map" and len(obj.args) == 2:
            k_t = TEXT if obj.args[0] == ANY else obj.args[0]
            v_t = INT if obj.args[1] == ANY else obj.args[1]
            self.ctype(Type("Option", (v_t,)))
            key = f"LFMap_{self._mangle(k_t)}_{self._mangle(v_t)}"
            self.maps.setdefault(key, (k_t, v_t))
            return key
        if obj.name == "Ref" and len(obj.args) == 1:
            return f"const {self.ctype(obj.args[0])} *"
        if obj.name == "MutRef" and len(obj.args) == 1:
            return f"{self.ctype(obj.args[0])} *"
        raise LanFlowError(f"C11 backend does not support type {obj.name}")

    def _param_ctype(self, type_name) -> str:
        t = self._resolve_type(type_name)
        base = self.ctype(t)
        if t.name in {"Ref", "MutRef"} and len(t.args) == 1:
            return f"{base} restrict"
        return base

    def checked_unsigned(self, value: str, t: str) -> str:
        self.needs_unsigned_check = True
        bits = UINT_BITS[t]
        return f"((uint{bits}_t)lf_checked_unsigned({value}, UINT{bits}_MAX))"

    def unsigned_binary(self, op: str, left: str, right: str, bits: int) -> str:
        # Large unsuffixed C literals can otherwise promote both operands
        # to a signed long, and a shift by the word width is undefined in C.
        # Promote small operands to unsigned int, avoiding signed overflow
        # after the implicit C integer promotion of uint16_t multiplication.
        wide = "uint64_t" if bits == 64 else "uint32_t"
        right = f"({wide})({right})"
        if op in {"<<", ">>"}:
            right = f"({right} & {bits - 1}u)"
        elif op in {"/", "%"}:
            self.needs_unsigned_divisor = True
            right = f"(({wide})lf_unsigned_divisor({right}))"
        expr = f"(({wide})({left}) {op} {right})"
        if bits < 32 and op not in {"==", "!=", "<", ">", "<=", ">="}:
            return f"((uint{bits}_t){expr})"
        return expr

    def _expr_type(self, expression, span=None) -> Type:
        inferred = getattr(expression, "inferred_type", None)
        if inferred is None:
            raise LanFlowError(f"C11 backend missing inferred type for {type(expression).__name__}", span)
        return self._resolve_type(inferred)

    def _is_safe_array_index(self, coll_expr, idx_expr) -> bool:
        return (
            isinstance(coll_expr, NameExpr)
            and isinstance(idx_expr, NameExpr)
            and coll_expr.name in self.safe_loop_indices.get(idx_expr.name, ())
        )

    def expr(self, expression, prelude: list[str] | None = None) -> str:
        if isinstance(expression, IntLiteral):
            if getattr(expression.inferred_type, "name", None) == "UInt64":
                return f"{expression.value}ULL"
            return str(expression.value)
        if isinstance(expression, FloatLiteral):
            return repr(expression.value)
        if isinstance(expression, BoolLiteral):
            return "true" if expression.value else "false"
        if isinstance(expression, CharLiteral):
            escaped = expression.value.replace("\\", "\\\\").replace("'", "\\'")
            return f"'{escaped}'"
        if isinstance(expression, StringLiteral):
            escaped = (
                expression.value.replace("\\", "\\\\")
                .replace('"', '\\"')
                .replace("\n", "\\n")
                .replace("\r", "\\r")
                .replace("\t", "\\t")
            )
            return f'"{escaped}"'
        if isinstance(expression, NameExpr):
            if expression.name in self.py_imports:
                return f"lf_py_mod_{_sanitize_c_id(expression.name)}()"
            return expression.name
        if isinstance(expression, CastExpr):
            if expression.checked:
                return self.checked_unsigned(self.expr(expression.operand, prelude), expression.target_type.name)
            if expression.target_type.name == "Int32" and expression.operand.inferred_type.name == "Float64":
                return f"lf_sat_i32({self.expr(expression.operand, prelude)})"
            return f"(({self.ctype(expression.target_type)})({self.expr(expression.operand, prelude)}))"
        if isinstance(expression, AsyncExpr):
            if prelude is None:
                raise LanFlowError("C11 backend requires statement context for async", expression.span)
            self.uses_concurrency = True
            fut_t = self._expr_type(expression, expression.span)
            elem_t = UNIT if not fut_t.args else (INT if fut_t.args[0] == ANY else fut_t.args[0])
            self.ctype(Type("Future", (elem_t,)))
            tag = self._mangle(elem_t)
            fut_var = self._next_tmp("_fut_")
            prelude.append(f"LFFuture_{tag} {fut_var} = lf_future_new_{tag}();")
            arg_var = self._emit_task_helper("async", expression.body, getattr(expression, "captured_vars", []), fut_var, tag, elem_t, prelude)
            prelude.append(f"{arg_var};")
            return fut_var
        if isinstance(expression, AwaitExpr):
            self.uses_concurrency = True
            fut_t = self._expr_type(expression.operand, expression.span)
            elem_t = UNIT if not fut_t.args else (INT if fut_t.args[0] == ANY else fut_t.args[0])
            self.ctype(Type("Future", (elem_t,)))
            tag = self._mangle(elem_t)
            return f"lf_future_await_{tag}({self.expr(expression.operand, prelude)})"
        if isinstance(expression, BorrowExpr):
            op = expression.operand

            def is_c_lvalue(node) -> bool:
                if isinstance(node, (NameExpr, DerefExpr)):
                    return True
                if isinstance(node, IndexExpr):
                    return self._is_safe_array_index(node.collection, node.index)
                if isinstance(node, FieldExpr):
                    tt = getattr(node.target, "inferred_type", None)
                    return is_c_lvalue(node.target) or (tt is not None and self._resolve_type(tt).name in {"Ref", "MutRef"})
                return False

            if isinstance(op, IndexExpr) and not self._is_safe_array_index(op.collection, op.index):
                coll_t = self._expr_type(op.collection, op.span)
                if coll_t.name == "Map" and len(coll_t.args) == 2:
                    self.ctype(coll_t)
                    kt = TEXT if coll_t.args[0] == ANY else coll_t.args[0]
                    vt = INT if coll_t.args[1] == ANY else coll_t.args[1]
                    coll_s = self.expr(op.collection, prelude)
                    idx_s = self.expr(op.index, prelude)
                    return f"lf_map_at_{self._mangle(kt)}_{self._mangle(vt)}({coll_s}, {idx_s})"
                if coll_t.name == "Array" and len(coll_t.args) == 1 and is_c_lvalue(op.collection):
                    self.ctype(coll_t)
                    elem = INT if coll_t.args[0] == ANY else coll_t.args[0]
                    coll_s = self.expr(op.collection, prelude)
                    idx_s = self.expr(op.index, prelude)
                    return f"lf_arr_at_{self._mangle(elem)}({coll_s}, {idx_s})"

            if is_c_lvalue(op):
                return f"(&({self.expr(op, prelude)}))"
            if prelude is None:
                raise LanFlowError("C11 rvalue borrow requires statement context", expression.span)
            op_t = self._expr_type(op, expression.span)
            tmp = self._next_tmp("_btmp_")
            prelude.append(f"{self.ctype(op_t)} {tmp} = {self.expr(op, prelude)};")
            return f"(&({tmp}))"
        if isinstance(expression, DerefExpr):
            return f"(*({self.expr(expression.operand, prelude)}))"
        if isinstance(expression, ComptimeExpr):
            raise LanFlowError("comptime expression must be evaluated by TypeChecker before C11 emission", expression.span)
        if isinstance(expression, ArrayLiteral):
            arr_type = self._expr_type(expression, expression.span)
            self.ctype(arr_type)
            elem_type = INT if arr_type.args[0] == ANY else arr_type.args[0]
            c_elem = self.ctype(elem_type)
            tag = self._mangle(elem_type)
            arena = self._arena_arg()
            if not expression.elements:
                return f"lf_arr_alloc_{tag}({arena}, 0, NULL)"
            values = ", ".join(self.expr(v, prelude) for v in expression.elements)
            return f"lf_arr_alloc_{tag}({arena}, {len(expression.elements)}, ({c_elem} const[]){{{values}}})"
        if isinstance(expression, TupleLiteral):
            tup_type = self._expr_type(expression, expression.span)
            c_tup = self.ctype(tup_type)
            flds = ", ".join(f"._{i} = {self.expr(v, prelude)}" for i, v in enumerate(expression.elements))
            return f"({c_tup}){{{flds}}}"
        if isinstance(expression, MapLiteral):
            map_type = self._expr_type(expression, expression.span)
            self.ctype(map_type)
            k_t = TEXT if map_type.args[0] == ANY else map_type.args[0]
            v_t = INT if map_type.args[1] == ANY else map_type.args[1]
            mtag = f"{self._mangle(k_t)}_{self._mangle(v_t)}"
            arena = self._arena_arg()
            if not expression.entries:
                return f"lf_map_alloc_{mtag}({arena}, 0, NULL, NULL)"
            c_k = self._field_ctype(k_t)
            c_v = self._field_ctype(v_t)
            ks = ", ".join(self.expr(k, prelude) for k, _ in expression.entries)
            vs = ", ".join(self.expr(v, prelude) for _, v in expression.entries)
            return f"lf_map_alloc_{mtag}({arena}, {len(expression.entries)}, ({c_k} const[]){{{ks}}}, ({c_v} const[]){{{vs}}})"
        if isinstance(expression, IndexExpr):
            coll_type = self._expr_type(expression.collection, expression.span)
            coll_expr = self.expr(expression.collection, prelude)
            if coll_type == PY_VALUE:
                idx_t = self._expr_type(expression.index, expression.index.span)
                idx_expr = self.expr(expression.index, prelude)
                return self._wrap_owned_py(f"lf_py_getitem({coll_expr}, {self._py_box_expr(idx_t, idx_expr)})", prelude)
            if coll_type.name == "Tuple":
                if not isinstance(expression.index, IntLiteral):
                    raise LanFlowError("C11 tuple index must be an integer literal", expression.index.span)
                return f"({coll_expr})._{expression.index.value}"
            if coll_type.name == "Array" and len(coll_type.args) == 1:
                self.ctype(coll_type)
                elem = INT if coll_type.args[0] == ANY else coll_type.args[0]
                idx_expr = self.expr(expression.index, prelude)
                if self._is_safe_array_index(expression.collection, expression.index):
                    return f"{coll_expr}.data[{idx_expr}]"
                return f"lf_arr_get_{self._mangle(elem)}({coll_expr}, {idx_expr})"
            if coll_type.name == "Map" and len(coll_type.args) == 2:
                self.ctype(coll_type)
                k_t = TEXT if coll_type.args[0] == ANY else coll_type.args[0]
                v_t = INT if coll_type.args[1] == ANY else coll_type.args[1]
                idx_expr = self.expr(expression.index, prelude)
                return f"lf_map_get_or_die_{self._mangle(k_t)}_{self._mangle(v_t)}({coll_expr}, {idx_expr})"
            raise LanFlowError(f"C11 backend does not support indexing {coll_type}", expression.span)
        if isinstance(expression, IfExpr):
            cond = self.expr(expression.condition, prelude)
            then_s = self.expr(expression.then_expr, prelude)
            else_s = self.expr(expression.else_expr, prelude)
            return f"({cond} ? {then_s} : {else_s})"
        if isinstance(expression, MatchExpr):
            if not expression.arms:
                raise LanFlowError("empty match expression", expression.span)
            subj_t = self._expr_type(expression.subject, expression.span)
            enum = self.enums.get(subj_t.name)
            tagged = enum is not None and any(v.payload_types for v in enum.variants)
            has_wildcard = any(en == "_" or var == "_" for en, var, _ in expression.arms)
            has_bindings = any(expression.arm_bindings)
            if not tagged and not has_wildcard and not has_bindings:
                subject = self.expr(expression.subject, prelude)
                rendered = self.expr(expression.arms[-1][2], prelude)
                for enum_name, variant, value in reversed(expression.arms[:-1]):
                    rendered = f"({subject} == {enum_name}_{variant} ? {self.expr(value, prelude)} : {rendered})"
                return rendered
            if prelude is None:
                raise LanFlowError("C11 destructuring match expression requires statement context", expression.span)
            c_subj = self.ctype(subj_t)
            c_res = self.ctype(self._expr_type(expression, expression.span))
            subj_tmp = self._next_tmp("_ms_")
            res_tmp = self._next_tmp("_mr_")
            subj_expr = self.expr(expression.subject, prelude)
            prelude.append(f"{c_subj} {subj_tmp} = {subj_expr};")
            prelude.append(f"{c_res} {res_tmp} = {{0}};")
            prelude.append(f"switch ({subj_tmp}{'.tag' if tagged else ''}) {{")
            for idx, (enum_name, variant, branch) in enumerate(expression.arms):
                bindings = expression.arm_bindings[idx] if idx < len(expression.arm_bindings) else []
                branch_prelude: list[str] = []
                branch_val = self.expr(branch, branch_prelude)
                if enum_name == "_" or variant == "_":
                    prelude.append("    default: {")
                else:
                    case_lbl = f"{enum_name}_TAG_{variant}" if tagged else f"{enum_name}_{variant}"
                    prelude.append(f"    case {case_lbl}: {{")
                    if tagged and bindings and enum is not None:
                        vdecl = next(v for v in enum.variants if v.name == variant)
                        for bi, (bname, pt) in enumerate(zip(bindings, vdecl.payload_types)):
                            if bname != "_":
                                prelude.append(f"        {self._field_ctype(self._resolve_type(pt))} {bname} = {subj_tmp}.as.{variant}._{bi};")
                for bp in branch_prelude:
                    prelude.append(f"        {bp}")
                prelude.append(f"        {res_tmp} = {branch_val};")
                prelude.append("        break;")
                prelude.append("    }")
            prelude.append("}")
            return res_tmp
        if isinstance(expression, TryExpr):
            if prelude is None:
                raise LanFlowError("C11 ? operator requires statement context", expression.span)
            res_type = self._expr_type(expression.operand, expression.span)
            c_res = self.ctype(res_type)
            ret_type = self._resolve_type(self.current_return)
            if ret_type.name != "Result" or len(ret_type.args) != 2:
                raise LanFlowError("? requires function returning Result<T, E>", expression.span)
            ret_ctype = self.ctype(ret_type)
            ret_ok = INT if ret_type.args[0] == ANY else ret_type.args[0]
            ret_err = TEXT if ret_type.args[1] == ANY else ret_type.args[1]
            operand_expr = self.expr(expression.operand, prelude)
            tmp = self._next_tmp("_try_")
            prelude.append(f"{c_res} {tmp} = {operand_expr};")
            err_ret = f"lf_err_{self._mangle(ret_ok)}_{self._mangle(ret_err)}({tmp}.err)"
            join_stmt = "lf_runtime_join_all(); " if (self.in_main and self.uses_concurrency) else ""
            if self.async_future_tag is not None:
                prelude.append(f"if (!{tmp}.is_ok) {{")
                prelude.append(f"    {ret_ctype} _ret_err = {err_ret};")
                for name in reversed(self.stmt_py_tmps or []):
                    prelude.append(f"    Py_XDECREF({name});")
                self._emit_py_decref_frames(prelude, "    ")
                prelude.append(f"    lf_future_complete_{self.async_future_tag}(_fut, _ret_err);")
                if self.use_local_arena:
                    self.arena_needed = True
                    prelude.append("    lf_arena_free(&_arena);")
                prelude.append("    return;")
                prelude.append("}")
            elif self.use_local_arena:
                prelude.append(f"if (!{tmp}.is_ok) {{ {ret_ctype} _ret_err = {err_ret}; {join_stmt}lf_arena_free(&_arena); return _ret_err; }}")
            elif join_stmt:
                prelude.append(f"if (!{tmp}.is_ok) {{ {ret_ctype} _ret_err = {err_ret}; {join_stmt}return _ret_err; }}")
            else:
                prelude.append(f"if (!{tmp}.is_ok) {{ return {err_ret}; }}")
            return f"{tmp}.ok"
        if isinstance(expression, RecordLiteral):
            flds = ", ".join(f".{name} = {self.expr(value, prelude)}" for name, value in expression.fields)
            return f"({expression.record_name}){{{flds}}}"
        if isinstance(expression, FieldExpr):
            if isinstance(expression.target, NameExpr) and expression.target.name in self.enums:
                enum = self.enums[expression.target.name]
                if any(v.payload_types for v in enum.variants):
                    return f"lf_enum_{enum.name}_{expression.field_name}()"
                return f"{expression.target.name}_{expression.field_name}"
            target_t = getattr(expression.target, "inferred_type", None)
            if target_t is not None and self._resolve_type(target_t) == PY_VALUE:
                return self._wrap_owned_py(f'lf_py_getattr({self.expr(expression.target, prelude)}, "{expression.field_name}")', prelude)
            is_ptr = target_t is not None and self._resolve_type(target_t).name in {"Ref", "MutRef"}
            op_sep = "->" if is_ptr else "."
            if isinstance(expression.target, NameExpr):
                return f"{expression.target.name}{op_sep}{expression.field_name}"
            return f"({self.expr(expression.target, prelude)}){op_sep}{expression.field_name}"
        if isinstance(expression, RangeExpr):
            raise LanFlowError("C11 backend only supports ranges in for statements", expression.span)
        if isinstance(expression, LambdaExpr):
            return self._emit_lambda(expression, prelude)
        if isinstance(expression, UnaryExpr):
            return f"({expression.operator}{self.expr(expression.operand, prelude)})"
        if isinstance(expression, BinaryExpr):
            left_type = getattr(expression.left, "inferred_type", None)
            right_type = getattr(expression.right, "inferred_type", None)
            if (expression.operator in {"==", "!="} and left_type is not None
                    and (left_type.name in self.enums or left_type.name in self.records
                         or left_type.name in {"Tuple", "Array"})):
                return self.aggregate_comparison(expression.operator, left_type,
                                                 self.expr(expression.left, prelude),
                                                 self.expr(expression.right, prelude))
            if left_type is not None and left_type.name in UINT_BITS:
                return self.unsigned_binary(expression.operator, self.expr(expression.left, prelude),
                                            self.expr(expression.right, prelude), UINT_BITS[left_type.name])
            if expression.operator == "+" and (left_type == TEXT or right_type == TEXT):
                self.uses_text_concat = True
                arena = self._arena_arg()
                l_expr = self.expr(expression.left, prelude)
                r_expr = self.expr(expression.right, prelude)
                if left_type == TEXT and right_type == CHAR:
                    return f"lf_text_concat_char({arena}, {l_expr}, {r_expr})"
                if left_type == CHAR and right_type == TEXT:
                    return f"lf_char_concat_text({arena}, {l_expr}, {r_expr})"
                return f"lf_text_concat({arena}, {l_expr}, {r_expr})"
            if left_type == BYTES and right_type == BYTES:
                left = self.expr(expression.left, prelude)
                right = self.expr(expression.right, prelude)
                return f"(lf_bytes_cmp({left}, {right}) {expression.operator} 0)"
            if expression.operator in {"==", "!="} and (left_type == TEXT or right_type == TEXT):
                l_expr = self.expr(expression.left, prelude)
                r_expr = self.expr(expression.right, prelude)
                return f"(strcmp({l_expr}, {r_expr}) {expression.operator} 0)"
            return f"({self.expr(expression.left, prelude)} {expression.operator} {self.expr(expression.right, prelude)})"
        if isinstance(expression, CallExpr):
            if isinstance(expression.callee, FieldExpr):
                if isinstance(expression.callee.target, NameExpr) and expression.callee.target.name in self.enums:
                    return f"lf_enum_{expression.callee.target.name}_{expression.callee.field_name}({', '.join(self.expr(a, prelude) for a in expression.arguments)})"
                recv_type = self._expr_type(expression.callee.target, expression.span)
                recv_expr = self.expr(expression.callee.target, prelude)
                if recv_type == PY_VALUE:
                    return self._wrap_owned_py(
                        self._format_py_call_method(
                            recv_expr,
                            expression.callee.field_name,
                            [(self._expr_type(a, a.span), self.expr(a, prelude)) for a in expression.arguments],
                        ),
                        prelude,
                    )
                arg_exprs = [recv_expr] + [self.expr(a, prelude) for a in expression.arguments]
                target = f"{recv_type.name}_{expression.callee.field_name}"
                if prelude is not None and expression.arguments:
                    # C leaves argument order unspecified. Sequence assignments
                    # at the call site, including inside short-circuit operands.
                    slots, steps = [], []
                    for arg, code in zip([expression.callee.target, *expression.arguments], arg_exprs):
                        slot = self._next_tmp("_lf_method_")
                        prelude.append(f"{self.ctype(self._expr_type(arg, arg.span))} {slot};")
                        steps.append(f"{slot} = ({code})")
                        slots.append(slot)
                    return f"({', '.join(steps)}, {target}({', '.join(slots)}))"
                return f"{target}({', '.join(arg_exprs)})"
            if not isinstance(expression.callee, NameExpr):
                callee_t = self._expr_type(expression.callee, expression.callee.span)
                if callee_t == PY_VALUE:
                    return self._wrap_owned_py(
                        self._format_py_call(
                            self.expr(expression.callee, prelude),
                            [(self._expr_type(a, a.span), self.expr(a, prelude)) for a in expression.arguments],
                        ),
                        prelude,
                    )
                if callee_t.name == "Fn" and len(callee_t.args) >= 1:
                    return self._emit_fn_call(expression.callee, callee_t, expression.arguments, prelude)
                raise LanFlowError("C11 backend requires named calls", expression.span)
            cname = expression.callee.name
            callee_inf = getattr(expression.callee, "inferred_type", None)
            if callee_inf == PY_VALUE:
                return self._wrap_owned_py(
                    self._format_py_call(
                        self.expr(expression.callee, prelude),
                        [(self._expr_type(a, a.span), self.expr(a, prelude)) for a in expression.arguments],
                    ),
                    prelude,
                )
            if callee_inf is not None and self._resolve_type(callee_inf).name == "Fn":
                return self._emit_fn_call(expression.callee, self._resolve_type(callee_inf), expression.arguments, prelude)
            if cname == "file_cap":
                return "0"
            if cname in NATIVE_BUILTINS:
                arguments = ", ".join(self.expr(arg, prelude) for arg in expression.arguments)
                if cname == "tcp_read_bytes":
                    arguments += f", {self._arena_arg()}"
                if cname == "text_from_utf8":
                    arguments = f"{self._arena_arg()}, {arguments}"
                if cname in SUSPENDING_TCP:
                    arguments += ", 0, NULL"
                return f"lf_{cname}({arguments})"
            if cname == "read_file":
                self.uses_stdlib_file = True
                self.ctype(Type("Result", (TEXT, TEXT)))
                cap_s = self.expr(expression.arguments[0], prelude)
                path_s = self.expr(expression.arguments[1], prelude)
                return f"lf_read_file({cap_s}, {path_s}, {self._arena_arg()})"
            if cname == "write_file":
                self.uses_stdlib_file = True
                self.ctype(Type("Result", (UNIT, TEXT)))
                cap_s = self.expr(expression.arguments[0], prelude)
                path_s = self.expr(expression.arguments[1], prelude)
                content_s = self.expr(expression.arguments[2], prelude)
                return f"lf_write_file({cap_s}, {path_s}, {content_s}, {self._arena_arg()})"
            if cname == "text_contains":
                self.uses_stdlib_text = True
                s_s = self.expr(expression.arguments[0], prelude)
                sub_s = self.expr(expression.arguments[1], prelude)
                return f"lf_text_contains({s_s}, {sub_s})"
            if cname == "text_len":
                self.uses_text_bytes = True
                return f"lf_text_len({self.expr(expression.arguments[0], prelude)})"
            if cname == "text_byte_at":
                self.uses_text_bytes = True
                return f"lf_text_byte_at({self.expr(expression.arguments[0], prelude)}, {self.expr(expression.arguments[1], prelude)})"
            if cname == "text_slice":
                self.uses_text_bytes = True
                self.uses_text_slice = True
                args = [self.expr(arg, prelude) for arg in expression.arguments]
                return f"lf_text_slice({self._arena_arg()}, {', '.join(args)})"
            if cname == "text_split":
                self.uses_stdlib_text = True
                self.ctype(Type("Array", (TEXT,)))
                s_s = self.expr(expression.arguments[0], prelude)
                sep_s = self.expr(expression.arguments[1], prelude)
                return f"lf_text_split({self._arena_arg()}, {s_s}, {sep_s})"
            if cname == "text_replace":
                self.uses_stdlib_text = True
                s_s = self.expr(expression.arguments[0], prelude)
                old_s = self.expr(expression.arguments[1], prelude)
                new_s = self.expr(expression.arguments[2], prelude)
                return f"lf_text_replace({self._arena_arg()}, {s_s}, {old_s}, {new_s})"
            if cname == "text_join":
                self.uses_stdlib_text = True
                self.ctype(Type("Array", (TEXT,)))
                parts_s = self.expr(expression.arguments[0], prelude)
                sep_s = self.expr(expression.arguments[1], prelude)
                return f"lf_text_join({self._arena_arg()}, {parts_s}, {sep_s})"
            if cname == "int_to_text":
                self.uses_stdlib_text = True
                return f"lf_int_to_text({self._arena_arg()}, {self.expr(expression.arguments[0], prelude)})"
            if cname == "program_args":
                self.uses_program_args = True
                self.ctype(Type("Array", (TEXT,)))
                return f"lf_program_args({self._arena_arg()})"
            if cname in self.pipelines:
                self.uses_concurrency = True
                self.used_pipelines.add(cname)
                args = ", ".join(self.expr(a, prelude) for a in expression.arguments)
                return f"{cname}({args})"
            if cname == "channel":
                self.uses_concurrency = True
                ch_t = self._expr_type(expression, expression.span)
                elem = INT if not ch_t.args or ch_t.args[0] == ANY else ch_t.args[0]
                self.ctype(Type("Channel", (elem,)))
                return f"lf_chan_new_{self._mangle(elem)}({self.expr(expression.arguments[0], prelude)})"
            if cname == "send":
                self.uses_concurrency = True
                ch_t = self._expr_type(expression.arguments[0], expression.arguments[0].span)
                elem = INT if not ch_t.args or ch_t.args[0] == ANY else ch_t.args[0]
                self.ctype(Type("Channel", (elem,)))
                ch_s = self.expr(expression.arguments[0], prelude)
                v_s = self.expr(expression.arguments[1], prelude)
                return f"lf_chan_send_{self._mangle(elem)}({ch_s}, {v_s})"
            if cname == "recv":
                self.uses_concurrency = True
                ch_t = self._expr_type(expression.arguments[0], expression.arguments[0].span)
                elem = INT if not ch_t.args or ch_t.args[0] == ANY else ch_t.args[0]
                self.ctype(Type("Channel", (elem,)))
                return f"lf_chan_recv_{self._mangle(elem)}({self.expr(expression.arguments[0], prelude)}{self._channel_arena(elem)})"
            if cname == "recv_cancel":
                self.uses_concurrency = True
                ch_t = self._expr_type(expression.arguments[0], expression.arguments[0].span)
                elem = INT if not ch_t.args or ch_t.args[0] == ANY else ch_t.args[0]
                self.ctype(Type("Channel", (elem,)))
                ch_s = self.expr(expression.arguments[0], prelude)
                tok_s = self.expr(expression.arguments[1], prelude)
                return f"lf_chan_recv_cancel_{self._mangle(elem)}({ch_s}, {tok_s}{self._channel_arena(elem)})"
            if cname == "close":
                self.uses_concurrency = True
                ch_t = self._expr_type(expression.arguments[0], expression.arguments[0].span)
                elem = INT if not ch_t.args or ch_t.args[0] == ANY else ch_t.args[0]
                self.ctype(Type("Channel", (elem,)))
                return f"lf_chan_close_{self._mangle(elem)}({self.expr(expression.arguments[0], prelude)})"
            if cname == "select":
                self.uses_concurrency = True
                arg_t = self._expr_type(expression.arguments[0], expression.arguments[0].span)
                arg_s = self.expr(expression.arguments[0], prelude)
                if arg_t.name == "Array" and arg_t.args and arg_t.args[0].name == "Channel":
                    ch_t = arg_t.args[0]
                    elem = INT if not ch_t.args or ch_t.args[0] == ANY else ch_t.args[0]
                    self.ctype(arg_t)
                    return f"lf_chan_select_arr_{self._mangle(elem)}({arg_s}{self._channel_arena(elem)})"
                elem = INT if not arg_t.args or arg_t.args[0] == ANY else arg_t.args[0]
                self.ctype(Type("Channel", (elem,)))
                return f"lf_chan_select_one_{self._mangle(elem)}({arg_s}{self._channel_arena(elem)})"
            if cname == "mutex":
                self.uses_concurrency = True
                m_t = self._expr_type(expression, expression.span)
                elem = INT if not m_t.args or m_t.args[0] == ANY else m_t.args[0]
                self.ctype(Type("Mutex", (elem,)))
                return f"lf_mutex_new_{self._mangle(elem)}({self.expr(expression.arguments[0], prelude)})"
            if cname == "lock":
                self.uses_concurrency = True
                m_t = self._expr_type(expression.arguments[0], expression.arguments[0].span)
                elem = INT if not m_t.args or m_t.args[0] == ANY else m_t.args[0]
                self.ctype(Type("Mutex", (elem,)))
                return f"lf_mutex_lock_{self._mangle(elem)}({self.expr(expression.arguments[0], prelude)})"
            if cname == "unlock":
                self.uses_concurrency = True
                m_t = self._expr_type(expression.arguments[0], expression.arguments[0].span)
                elem = INT if not m_t.args or m_t.args[0] == ANY else m_t.args[0]
                self.ctype(Type("Mutex", (elem,)))
                return f"lf_mutex_unlock_{self._mangle(elem)}({self.expr(expression.arguments[0], prelude)})"
            if cname == "mutex_get":
                self.uses_concurrency = True
                m_t = self._expr_type(expression.arguments[0], expression.arguments[0].span)
                elem = INT if not m_t.args or m_t.args[0] == ANY else m_t.args[0]
                self.ctype(Type("Mutex", (elem,)))
                return f"lf_mutex_get_{self._mangle(elem)}({self.expr(expression.arguments[0], prelude)})"
            if cname == "mutex_set":
                self.uses_concurrency = True
                m_t = self._expr_type(expression.arguments[0], expression.arguments[0].span)
                elem = INT if not m_t.args or m_t.args[0] == ANY else m_t.args[0]
                self.ctype(Type("Mutex", (elem,)))
                m_s = self.expr(expression.arguments[0], prelude)
                v_s = self.expr(expression.arguments[1], prelude)
                return f"lf_mutex_set_{self._mangle(elem)}({m_s}, {v_s})"
            if cname == "atomic":
                self.uses_concurrency = True
                a_t = self._expr_type(expression, expression.span)
                elem = INT if not a_t.args or a_t.args[0] == ANY else a_t.args[0]
                self.ctype(Type("Atomic", (elem,)))
                return f"lf_atomic_new_{self._mangle(elem)}({self.expr(expression.arguments[0], prelude)})"
            if cname == "atomic_load":
                self.uses_concurrency = True
                a_t = self._expr_type(expression.arguments[0], expression.arguments[0].span)
                elem = INT if not a_t.args or a_t.args[0] == ANY else a_t.args[0]
                self.ctype(Type("Atomic", (elem,)))
                return f"lf_atomic_load_{self._mangle(elem)}({self.expr(expression.arguments[0], prelude)})"
            if cname == "atomic_store":
                self.uses_concurrency = True
                a_t = self._expr_type(expression.arguments[0], expression.arguments[0].span)
                elem = INT if not a_t.args or a_t.args[0] == ANY else a_t.args[0]
                self.ctype(Type("Atomic", (elem,)))
                a_s = self.expr(expression.arguments[0], prelude)
                v_s = self.expr(expression.arguments[1], prelude)
                return f"lf_atomic_store_{self._mangle(elem)}({a_s}, {v_s})"
            if cname == "atomic_add":
                self.uses_concurrency = True
                a_t = self._expr_type(expression.arguments[0], expression.arguments[0].span)
                elem = INT if not a_t.args or a_t.args[0] == ANY else a_t.args[0]
                self.ctype(Type("Atomic", (elem,)))
                a_s = self.expr(expression.arguments[0], prelude)
                v_s = self.expr(expression.arguments[1], prelude)
                return f"lf_atomic_add_{self._mangle(elem)}({a_s}, {v_s})"
            if cname == "cancel_token":
                self.uses_concurrency = True
                return "lf_cancel_token_new()"
            if cname == "cancel":
                self.uses_concurrency = True
                return f"lf_cancel({self.expr(expression.arguments[0], prelude)})"
            if cname == "is_cancelled":
                self.uses_concurrency = True
                return f"lf_is_cancelled({self.expr(expression.arguments[0], prelude)})"
            if cname in {"spawn", "await"}:
                raise LanFlowError(f"C11 backend does not support bare {cname}", expression.span)
            if cname == "py_int":
                self.uses_python = True
                return f"lf_py_as_int({self.expr(expression.arguments[0], prelude)})"
            if cname == "py_float":
                self.uses_python = True
                return f"lf_py_as_float({self.expr(expression.arguments[0], prelude)})"
            if cname == "py_bool":
                self.uses_python = True
                return f"lf_py_as_bool({self.expr(expression.arguments[0], prelude)})"
            if cname == "py_text":
                self.uses_python = True
                return f"lf_py_as_text({self._arena_arg()}, {self.expr(expression.arguments[0], prelude)})"
            if cname == "py_len":
                self.uses_python = True
                return f"lf_py_len({self.expr(expression.arguments[0], prelude)})"
            if cname == "py_from":
                at = self._expr_type(expression.arguments[0], expression.arguments[0].span)
                return self._wrap_owned_py(self._py_box_expr(at, self.expr(expression.arguments[0], prelude)), prelude)
            if cname == "map_contains":
                map_t = self._expr_type(expression.arguments[0], expression.span)
                self.ctype(map_t)
                k_t = TEXT if map_t.args[0] == ANY else map_t.args[0]
                v_t = INT if map_t.args[1] == ANY else map_t.args[1]
                m_expr = self.expr(expression.arguments[0], prelude)
                k_expr = self.expr(expression.arguments[1], prelude)
                return f"lf_map_contains_{self._mangle(k_t)}_{self._mangle(v_t)}({m_expr}, {k_expr})"
            if cname == "map_get":
                map_t = self._expr_type(expression.arguments[0], expression.span)
                self.ctype(map_t)
                k_t = TEXT if map_t.args[0] == ANY else map_t.args[0]
                v_t = INT if map_t.args[1] == ANY else map_t.args[1]
                self.ctype(Type("Option", (v_t,)))
                m_expr = self.expr(expression.arguments[0], prelude)
                k_expr = self.expr(expression.arguments[1], prelude)
                return f"lf_map_get_{self._mangle(k_t)}_{self._mangle(v_t)}({m_expr}, {k_expr})"
            if cname == "print":
                if len(expression.arguments) != 1:
                    raise LanFlowError("C11 print expects one argument", expression.span)
                arg = expression.arguments[0]
                arg_expr = self.expr(arg, prelude)
                arg_t = getattr(arg, "inferred_type", None)
                if arg_t == PY_VALUE:
                    self.uses_python = True
                    return f"lf_py_print({arg_expr})"
                if arg_t == TEXT or isinstance(arg, StringLiteral):
                    return f'printf("%s\\n", {arg_expr})'
                if arg_t == FLOAT or isinstance(arg, FloatLiteral):
                    return f'printf("%g\\n", {arg_expr})'
                if arg_t == CHAR or isinstance(arg, CharLiteral):
                    return f'printf("%c\\n", {arg_expr})'
                if arg_t and arg_t.name == "UInt64":
                    return f'printf("%llu\\n", (unsigned long long)({arg_expr}))'
                if arg_t and arg_t.name in {"UInt8", "UInt16", "UInt32"}:
                    return f'printf("%u\\n", (unsigned)({arg_expr}))'
                return f'printf("%d\\n", (int)({arg_expr}))'
            if cname == "len":
                target = expression.arguments[0]
                value = self.expr(target, prelude)
                if getattr(getattr(target, "inferred_type", None), "name", "") == "Map":
                    return f"({value}).state->len"
                return f"({value}).len"
            if cname == "some":
                opt_t = self._expr_type(expression, expression.span)
                self.ctype(opt_t)
                inner = INT if opt_t.args[0] == ANY else opt_t.args[0]
                return f"lf_some_{self._mangle(inner)}({self.expr(expression.arguments[0], prelude)})"
            if cname == "none":
                opt_t = self._expr_type(expression, expression.span)
                self.ctype(opt_t)
                inner = INT if opt_t.args[0] == ANY else opt_t.args[0]
                return f"lf_none_{self._mangle(inner)}()"
            if cname == "is_some":
                return f"({self.expr(expression.arguments[0], prelude)}).is_some"
            if cname == "ok":
                res_t = self._expr_type(expression, expression.span)
                self.ctype(res_t)
                ok_t = INT if res_t.args[0] == ANY else res_t.args[0]
                err_t = TEXT if res_t.args[1] == ANY else res_t.args[1]
                val_expr = "0" if ok_t == UNIT else self.expr(expression.arguments[0], prelude)
                return f"lf_ok_{self._mangle(ok_t)}_{self._mangle(err_t)}({val_expr})"
            if cname == "err":
                res_t = self._expr_type(expression, expression.span)
                self.ctype(res_t)
                ok_t = INT if res_t.args[0] == ANY else res_t.args[0]
                err_t = TEXT if res_t.args[1] == ANY else res_t.args[1]
                return f"lf_err_{self._mangle(ok_t)}_{self._mangle(err_t)}({self.expr(expression.arguments[0], prelude)})"
            if cname == "$result_error":
                return f"({self.expr(expression.arguments[0], prelude)}).err"
            if cname == "is_ok":
                return f"({self.expr(expression.arguments[0], prelude)}).is_ok"
            if cname == "unwrap":
                inner_t = self._expr_type(expression.arguments[0], expression.span)
                self.ctype(inner_t)
                arg_expr = self.expr(expression.arguments[0], prelude)
                if inner_t.name == "Option":
                    inner = INT if inner_t.args[0] == ANY else inner_t.args[0]
                    return f"lf_unwrap_opt_{self._mangle(inner)}({arg_expr})"
                if inner_t.name == "Result":
                    ok_t = INT if inner_t.args[0] == ANY else inner_t.args[0]
                    err_t = TEXT if inner_t.args[1] == ANY else inner_t.args[1]
                    return f"lf_unwrap_res_{self._mangle(ok_t)}_{self._mangle(err_t)}({arg_expr})"
                raise LanFlowError(f"C11 unwrap expects Option or Result, got {inner_t}", expression.span)
            args = [self.expr(a, prelude) for a in expression.arguments]
            if cname in self.byte_externs:
                if self.byte_externs[cname]:
                    args.append(self._arena_arg())
                cname = "lf_cabi_" + cname
            call_str = f"{cname}({', '.join(args)})"
            if getattr(expression, "inferred_type", None) == PY_VALUE:
                return self._wrap_owned_py(call_str, prelude)
            return call_str
        raise LanFlowError(f"C11 backend does not support {type(expression).__name__}", expression.span)

    @staticmethod
    def _condition(node, code: str) -> str:
        # Equality already has parentheses. Clang warns on a second pair.
        if isinstance(node, BinaryExpr) and node.operator == "==" and code.startswith("("):
            return code
        return f"({code})"

    def block(self, statements, level: int) -> list[str]:
        out: list[str] = []
        ind = "    " * level
        self.block_py_locals_stack.append([])
        try:
            for s in statements:
                prelude: list[str] = []
                if self.debug_info and getattr(s, "span", None) is not None:
                    line = s.span.line
                    if getattr(self, "_last_dbg_line", None) != line:
                        out.append(f'{ind}#line {line} "{self.dbg_file}"')
                        self._last_dbg_line = line
                if isinstance(s, LetStmt):
                    target_type = s.type_name if s.type_name is not None else getattr(s.initializer, "inferred_type", None)
                    if target_type is None:
                        raise LanFlowError("C11 backend requires explicit type for let", s.span)
                    if not self._is_heap_free_type(target_type):
                        self.heap_var_names.add(s.name)
                    c_type = self.ctype(target_type)
                    init_expr = self.expr(s.initializer, prelude)
                    out.extend(f"{ind}{p}" for p in prelude)
                    if self._resolve_type(target_type) == PY_VALUE:
                        if init_expr in self.stmt_py_tmps:
                            self.stmt_py_tmps.remove(init_expr)
                            out.append(f"{ind}{c_type} {s.name} = {init_expr};")
                        else:
                            out.append(f"{ind}{c_type} {s.name} = {init_expr};")
                            out.append(f"{ind}Py_XINCREF({s.name});")
                        self.block_py_locals_stack[-1].append(s.name)
                    else:
                        out.append(f"{ind}{c_type} {s.name} = {init_expr};")
                    self._emit_py_decref_tmps(out, ind)
                elif isinstance(s, AssignStmt):
                    val_expr = self.expr(s.value, prelude)
                    out.extend(f"{ind}{p}" for p in prelude)
                    if self._is_py_local(s.name):
                        nxt_tmp = self._next_tmp("_pynew_")
                        if val_expr in self.stmt_py_tmps:
                            self.stmt_py_tmps.remove(val_expr)
                            out.append(f"{ind}LF_PyValue {nxt_tmp} = {val_expr};")
                        else:
                            out.append(f"{ind}LF_PyValue {nxt_tmp} = {val_expr}; Py_XINCREF({nxt_tmp});")
                        out.append(f"{ind}Py_XDECREF({s.name}); {s.name} = {nxt_tmp};")
                    else:
                        out.append(f"{ind}{s.name} = {val_expr};")
                    self._emit_py_decref_tmps(out, ind)
                elif isinstance(s, IndexAssignStmt):
                    coll_type = self._expr_type(s.target.collection, s.span)
                    self.ctype(coll_type)
                    coll_expr = self.expr(s.target.collection, prelude)
                    idx_expr = self.expr(s.target.index, prelude)
                    val_expr = self.expr(s.value, prelude)
                    out.extend(f"{ind}{p}" for p in prelude)
                    if coll_type == PY_VALUE:
                        idx_t = self._expr_type(s.target.index, s.target.index.span)
                        val_t = self._expr_type(s.value, s.value.span)
                        out.append(f"{ind}lf_py_setitem({coll_expr}, {self._py_box_expr(idx_t, idx_expr)}, {self._py_box_expr(val_t, val_expr)});")
                    elif coll_type.name == "Array" and len(coll_type.args) == 1:
                        elem = INT if coll_type.args[0] == ANY else coll_type.args[0]
                        if self._is_safe_array_index(s.target.collection, s.target.index):
                            out.append(f"{ind}{coll_expr}.data[{idx_expr}] = {val_expr};")
                        else:
                            out.append(f"{ind}lf_arr_set_{self._mangle(elem)}({coll_expr}, {idx_expr}, {val_expr});")
                    elif coll_type.name == "Map" and len(coll_type.args) == 2:
                        k_t = TEXT if coll_type.args[0] == ANY else coll_type.args[0]
                        v_t = INT if coll_type.args[1] == ANY else coll_type.args[1]
                        arena = self._arena_arg()
                        out.append(f"{ind}lf_map_set_{self._mangle(k_t)}_{self._mangle(v_t)}({arena}, {coll_expr}, {idx_expr}, {val_expr});")
                    else:
                        raise LanFlowError(f"C11 index assignment only supports Array<T> or Map<K,V>, got {coll_type}", s.span)
                    self._emit_py_decref_tmps(out, ind)
                elif isinstance(s, FieldAssignStmt):
                    def _lvalue(node):
                        if isinstance(node, FieldExpr):
                            base_t = self._expr_type(node.target, node.span)
                            sep = "->" if base_t.name in {"Ref", "MutRef"} else "."
                            base_s = _lvalue(node.target)
                            if isinstance(node.target, (NameExpr, FieldExpr)):
                                return f"{base_s}{sep}{node.field_name}"
                            return f"({base_s}){sep}{node.field_name}"
                        if isinstance(node, IndexExpr):
                            coll_t = self._expr_type(node.collection, node.span)
                            self.ctype(coll_t)
                            coll_s = _lvalue(node.collection)
                            idx_s = self.expr(node.index, prelude)
                            if coll_t.name == "Map" and len(coll_t.args) == 2:
                                kt = TEXT if coll_t.args[0] == ANY else coll_t.args[0]
                                vt = INT if coll_t.args[1] == ANY else coll_t.args[1]
                                return f"(*lf_map_at_{self._mangle(kt)}_{self._mangle(vt)}({coll_s}, {idx_s}))"
                            if coll_t.name == "Array" and len(coll_t.args) == 1:
                                elem = INT if coll_t.args[0] == ANY else coll_t.args[0]
                                return f"(*lf_arr_at_{self._mangle(elem)}({coll_s}, {idx_s}))"
                        return self.expr(node, prelude)
                    lhs = _lvalue(s.target)
                    rhs = self.expr(s.value, prelude)
                    out.extend(f"{ind}{p}" for p in prelude)
                    out.append(f"{ind}{lhs} = {rhs};")
                    self._emit_py_decref_tmps(out, ind)
                elif isinstance(s, DerefAssignStmt):
                    lhs = self.expr(s.target, prelude)
                    rhs = self.expr(s.value, prelude)
                    out.extend(f"{ind}{p}" for p in prelude)
                    out.append(f"{ind}*({lhs}) = {rhs};")
                    self._emit_py_decref_tmps(out, ind)
                elif isinstance(s, ReturnStmt):
                    if s.value is None:
                        self._emit_py_decref_tmps(out, ind)
                        self._emit_py_decref_frames(out, ind, 0)
                        if self.async_future_tag is not None:
                            out.append(f"{ind}lf_future_complete_{self.async_future_tag}(_fut, 0);")
                            if self.use_local_arena:
                                self.arena_needed = True
                                out.append(f"{ind}lf_arena_free(&_arena);")
                            out.append(f"{ind}return;")
                        else:
                            if self.in_main and self.uses_concurrency:
                                out.append(f"{ind}lf_runtime_join_all();")
                            if self.use_local_arena:
                                self.arena_needed = True
                                out.append(f"{ind}lf_arena_free(&_arena);")
                            if self.stage_finish_lines:
                                out.extend(f"{ind}{line}" for line in self.stage_finish_lines)
                            out.append(f"{ind}return;")
                    else:
                        val_expr = self.expr(s.value, prelude)
                        out.extend(f"{ind}{p}" for p in prelude)
                        is_py_ret = self._resolve_type(self.current_return) == PY_VALUE
                        has_py_cleanup = bool(self.stmt_py_tmps or any(self.block_py_locals_stack))
                        if is_py_ret:
                            ret_tmp = self._next_tmp("_ret_")
                            out.append(f"{ind}LF_PyValue {ret_tmp} = {val_expr};")
                            if val_expr in self.stmt_py_tmps:
                                self.stmt_py_tmps.remove(val_expr)
                            else:
                                out.append(f"{ind}Py_XINCREF({ret_tmp});")
                            self._emit_py_decref_tmps(out, ind)
                            self._emit_py_decref_frames(out, ind, 0)
                            if self.async_future_tag is not None:
                                out.append(f"{ind}lf_future_complete_{self.async_future_tag}(_fut, {ret_tmp});")
                                out.append(f"{ind}return;")
                            else:
                                if self.in_main and self.uses_concurrency:
                                    out.append(f"{ind}lf_runtime_join_all();")
                                if self.use_local_arena:
                                    self.arena_needed = True
                                    out.append(f"{ind}lf_arena_free(&_arena);")
                                out.append(f"{ind}return {ret_tmp};")
                        elif self.async_future_tag is not None:
                            ret_c = self.ctype(self.current_return)
                            ret_tmp = self._next_tmp("_ret_")
                            out.append(f"{ind}{ret_c} {ret_tmp} = {val_expr};")
                            self._emit_py_decref_tmps(out, ind)
                            self._emit_py_decref_frames(out, ind, 0)
                            out.append(f"{ind}lf_future_complete_{self.async_future_tag}(_fut, {ret_tmp});")
                            if self.use_local_arena:
                                self.arena_needed = True
                                out.append(f"{ind}lf_arena_free(&_arena);")
                            out.append(f"{ind}return;")
                        elif self.use_local_arena or (self.in_main and self.uses_concurrency) or has_py_cleanup:
                            ret_c = self.ctype(self.current_return)
                            ret_tmp = self._next_tmp("_ret_")
                            out.append(f"{ind}{ret_c} {ret_tmp} = {val_expr};")
                            self._emit_py_decref_tmps(out, ind)
                            self._emit_py_decref_frames(out, ind, 0)
                            if self.in_main and self.uses_concurrency:
                                out.append(f"{ind}lf_runtime_join_all();")
                            if self.use_local_arena:
                                self.arena_needed = True
                                out.append(f"{ind}lf_arena_free(&_arena);")
                            out.append(f"{ind}return {ret_tmp};")
                        else:
                            out.append(f"{ind}return {val_expr};")
                elif isinstance(s, ExprStmt):
                    expr_str = self.expr(s.expression, prelude)
                    out.extend(f"{ind}{p}" for p in prelude)
                    out.append(f"{ind}{expr_str};")
                    self._emit_py_decref_tmps(out, ind)
                elif isinstance(s, IfStmt):
                    cond_expr = self.expr(s.condition, prelude)
                    out.extend(f"{ind}{p}" for p in prelude)
                    if self.stmt_py_tmps:
                        cond_var = self._next_tmp("_cond_")
                        out.append(f"{ind}bool {cond_var} = {cond_expr};")
                        self._emit_py_decref_tmps(out, ind)
                        cond_expr = cond_var
                    out.append(f"{ind}if {self._condition(s.condition, cond_expr)} {{")
                    out.extend(self.block(s.then_block.statements, level + 1))
                    if s.else_block is None:
                        out.append(f"{ind}}}")
                    else:
                        out.append(f"{ind}}} else {{")
                        out.extend(self.block(s.else_block.statements, level + 1))
                        out.append(f"{ind}}}")
                elif isinstance(s, WhileStmt):
                    mark_var: str | None = None
                    if self._loop_can_rewind_arena(s.body):
                        self.arena_needed = True
                        mark_var = self._next_tmp("_mark_")
                        out.append(f"{ind}LFArenaMark {mark_var} = lf_arena_mark(&_arena);")
                    cond_expr = self.expr(s.condition, None)
                    out.append(f"{ind}while {self._condition(s.condition, cond_expr)} {{")
                    self.loop_cleanup_stack.append((len(self.block_py_locals_stack), mark_var))
                    try:
                        out.extend(self.block(s.body.statements, level + 1))
                    finally:
                        self.loop_cleanup_stack.pop()
                    if mark_var is not None and not (s.body.statements and isinstance(s.body.statements[-1], (ReturnStmt, BreakStmt, ContinueStmt))):
                        out.append(f"{ind}    lf_arena_rewind(&_arena, {mark_var});")
                    out.append(f"{ind}}}")
                    if mark_var is not None:
                        out.append(f"{ind}lf_arena_rewind(&_arena, {mark_var});")
                elif isinstance(s, DoWhileStmt):
                    mark_var = None
                    if self._loop_can_rewind_arena(s.body):
                        self.arena_needed = True
                        mark_var = self._next_tmp("_mark_")
                        out.append(f"{ind}LFArenaMark {mark_var} = lf_arena_mark(&_arena);")
                    cond_expr = self.expr(s.condition, None)
                    out.append(f"{ind}do {{")
                    self.loop_cleanup_stack.append((len(self.block_py_locals_stack), mark_var))
                    try:
                        out.extend(self.block(s.body.statements, level + 1))
                    finally:
                        self.loop_cleanup_stack.pop()
                    if mark_var is not None and not (s.body.statements and isinstance(s.body.statements[-1], (ReturnStmt, BreakStmt, ContinueStmt))):
                        out.append(f"{ind}    lf_arena_rewind(&_arena, {mark_var});")
                    out.append(f"{ind}}} while {self._condition(s.condition, cond_expr)};")
                    if mark_var is not None:
                        out.append(f"{ind}lf_arena_rewind(&_arena, {mark_var});")
                elif isinstance(s, ForStmt):
                    if isinstance(s.iterable, RangeExpr):
                        # Evaluate bounds once, in order, before the loop
                        # variable shadows any enclosing binding.
                        bounds = []
                        for bound in (s.iterable.start, s.iterable.end):
                            value = self.expr(bound, prelude)
                            out.extend(f"{ind}{p}" for p in prelude)
                            prelude.clear()
                            if not isinstance(bound, IntLiteral):
                                tmp = self._next_tmp("_lf_bound_")
                                out.append(f"{ind}const int32_t {tmp} = {value};")
                                value = tmp
                            bounds.append(value)
                            self._emit_py_decref_tmps(out, ind)
                        start_expr, end_expr = bounds
                        safe_arr: str | None = None
                        if (
                            isinstance(s.iterable.start, IntLiteral)
                            and s.iterable.start.value >= 0
                            and isinstance(s.iterable.end, CallExpr)
                            and isinstance(s.iterable.end.callee, NameExpr)
                            and s.iterable.end.callee.name == "len"
                            and len(s.iterable.end.arguments) == 1
                            and isinstance(s.iterable.end.arguments[0], NameExpr)
                        ):
                            candidate = s.iterable.end.arguments[0].name
                            if not _node_modifies_var(s.body, {candidate, s.name}):
                                safe_arr = candidate
                        mark_var = None
                        if self._loop_can_rewind_arena(s.body):
                            self.arena_needed = True
                            mark_var = self._next_tmp("_mark_")
                            out.append(f"{ind}LFArenaMark {mark_var} = lf_arena_mark(&_arena);")
                        out.append(f"{ind}for (int32_t {s.name} = {start_expr}; {s.name} < {end_expr}; {s.name}++) {{")
                        self.loop_cleanup_stack.append((len(self.block_py_locals_stack), mark_var))
                        prev = self.safe_loop_indices.pop(s.name, None)
                        try:
                            if safe_arr is not None:
                                self.safe_loop_indices[s.name] = {safe_arr}
                            out.extend(self.block(s.body.statements, level + 1))
                        finally:
                            self.safe_loop_indices.pop(s.name, None)
                            if prev is not None:
                                self.safe_loop_indices[s.name] = prev
                            self.loop_cleanup_stack.pop()
                        if mark_var is not None and not (s.body.statements and isinstance(s.body.statements[-1], (ReturnStmt, BreakStmt, ContinueStmt))):
                            out.append(f"{ind}    lf_arena_rewind(&_arena, {mark_var});")
                        out.append(f"{ind}}}")
                    else:
                        arr_type = self._expr_type(s.iterable, s.span)
                        if arr_type.name != "Array" or len(arr_type.args) != 1:
                            raise LanFlowError(f"C11 for-in requires Array<T> or Range, got {arr_type}", s.span)
                        c_arr = self.ctype(arr_type)
                        elem = INT if arr_type.args[0] == ANY else arr_type.args[0]
                        c_elem = self.ctype(elem)
                        arr_expr = self.expr(s.iterable, prelude)
                        out.extend(f"{ind}{p}" for p in prelude)
                        self._emit_py_decref_tmps(out, ind)
                        arr_var = self._next_tmp("_arr_")
                        idx_var = self._next_tmp("_idx_")
                        out.append(f"{ind}{c_arr} {arr_var} = {arr_expr};")
                        mark_var = None
                        if self._loop_can_rewind_arena(s.body):
                            self.arena_needed = True
                            mark_var = self._next_tmp("_mark_")
                            out.append(f"{ind}LFArenaMark {mark_var} = lf_arena_mark(&_arena);")
                        out.append(f"{ind}for (int32_t {idx_var} = 0; {idx_var} < {arr_var}.len; {idx_var}++) {{")
                        out.append(f"{ind}    {c_elem} {s.name} = {arr_var}.data[{idx_var}];")
                        self.loop_cleanup_stack.append((len(self.block_py_locals_stack), mark_var))
                        try:
                            out.extend(self.block(s.body.statements, level + 1))
                        finally:
                            self.loop_cleanup_stack.pop()
                        if mark_var is not None and not (s.body.statements and isinstance(s.body.statements[-1], (ReturnStmt, BreakStmt, ContinueStmt))):
                            out.append(f"{ind}    lf_arena_rewind(&_arena, {mark_var});")
                        out.append(f"{ind}}}")
                elif isinstance(s, MatchStmt):
                    subj_t = self._expr_type(s.subject, s.span)
                    enum = self.enums.get(subj_t.name)
                    tagged = enum is not None and any(v.payload_types for v in enum.variants)
                    subj_expr = self.expr(s.subject, prelude)
                    out.extend(f"{ind}{p}" for p in prelude)
                    subj_var = self._next_tmp("_m_")
                    if tagged:
                        out.append(f"{ind}{self.ctype(subj_t)} {subj_var} = {subj_expr};")
                        self._emit_py_decref_tmps(out, ind)
                        out.append(f"{ind}switch ({subj_var}.tag) {{")
                    else:
                        if self.stmt_py_tmps:
                            tag_var = self._next_tmp("_mtag_")
                            out.append(f"{ind}{self.ctype(subj_t)} {tag_var} = {subj_expr};")
                            self._emit_py_decref_tmps(out, ind)
                            subj_expr = tag_var
                        out.append(f"{ind}switch ({subj_expr}) {{")
                    for idx, (enum_name, variant, body) in enumerate(s.arms):
                        bindings = s.arm_bindings[idx] if idx < len(s.arm_bindings) else []
                        if enum_name == "_" or variant == "_":
                            out.append(f"{ind}    default: {{")
                        else:
                            case_lbl = f"{enum_name}_TAG_{variant}" if tagged else f"{enum_name}_{variant}"
                            out.append(f"{ind}    case {case_lbl}: {{")
                            if tagged and bindings and enum is not None:
                                vdecl = next(v for v in enum.variants if v.name == variant)
                                for bi, (bname, pt) in enumerate(zip(bindings, vdecl.payload_types)):
                                    if bname != "_":
                                        out.append(f"{ind}        {self._field_ctype(self._resolve_type(pt))} {bname} = {subj_var}.as.{variant}._{bi};")
                        out.extend(self.block(body.statements, level + 2))
                        out.append(f"{ind}        break;")
                        out.append(f"{ind}    }}")
                    out.append(f"{ind}}}")
                elif isinstance(s, BreakStmt):
                    if self.loop_cleanup_stack:
                        loop_depth, mark_var = self.loop_cleanup_stack[-1]
                        self._emit_py_decref_frames(out, ind, start_depth=loop_depth)
                        if mark_var is not None:
                            out.append(f"{ind}lf_arena_rewind(&_arena, {mark_var});")
                    out.append(f"{ind}break;")
                elif isinstance(s, ContinueStmt):
                    if self.loop_cleanup_stack:
                        loop_depth, mark_var = self.loop_cleanup_stack[-1]
                        self._emit_py_decref_frames(out, ind, start_depth=loop_depth)
                        if mark_var is not None:
                            out.append(f"{ind}lf_arena_rewind(&_arena, {mark_var});")
                    out.append(f"{ind}continue;")
                elif isinstance(s, SpawnStmt):
                    self.uses_concurrency = True
                    spawn_prelude: list[str] = []
                    spawn_call = self._emit_task_helper("spawn", s.body, getattr(s, "captured_vars", []), None, None, None, spawn_prelude)
                    out.extend(f"{ind}{p}" for p in spawn_prelude)
                    out.append(f"{ind}{spawn_call};")
                elif isinstance(s, SelectStmt):
                    self.uses_concurrency = True
                    sel_id = self._next_tmp("_sel_")
                    picked_var = f"{sel_id}_picked"
                    cur_var = f"{sel_id}_cur"
                    out.append(f"{ind}int {picked_var} = -1;")
                    case_infos = []
                    for idx, case in enumerate(s.cases):
                        op = case.operation
                        if not isinstance(op, CallExpr) or not op.arguments:
                            raise LanFlowError("select case must call recv(channel)", s.span)
                        ch_expr = op.arguments[0]
                        ch_t = self._expr_type(ch_expr, ch_expr.span)
                        elem = INT if not ch_t.args or ch_t.args[0] == ANY else ch_t.args[0]
                        self.ctype(Type("Channel", (elem,)))
                        tag = self._mangle(elem)
                        c_elem = self._field_ctype(elem)
                        ch_s = self.expr(ch_expr, prelude)
                        ch_var = f"{sel_id}_ch_{idx}"
                        val_var = f"{sel_id}_val_{idx}"
                        case_infos.append((idx, case, elem, tag, c_elem, ch_var, val_var, ch_s))
                    out.extend(f"{ind}{p}" for p in prelude)
                    self._emit_py_decref_tmps(out, ind)
                    for idx, case, elem, tag, c_elem, ch_var, val_var, ch_s in case_infos:
                        out.append(f"{ind}LFChannel_{tag} {ch_var} = {ch_s};")
                        out.append(f"{ind}{c_elem} {val_var} = {{0}};")
                    out.append(f"{ind}static atomic_size_t {cur_var} = 0;")
                    num_cases = len(case_infos)
                    if num_cases > 0:
                        if s.default_block is None:
                            sources = ", ".join(f"&{info[5]}->select_source" for info in case_infos)
                            out.append(f"{ind}LFSelectSource *{sel_id}_sources[] = {{{sources}}};")
                            out.append(f"{ind}LFSelectWait {sel_id}_wait;")
                            out.append(f"{ind}LFSelectLink {sel_id}_links[{num_cases}];")
                            out.append(f"{ind}for (;;) {{")
                            inner = ind + "    "
                            out.append(f"{inner}lf_select_begin(&{sel_id}_wait, {sel_id}_links, {sel_id}_sources, {num_cases});")
                        else:
                            inner = ind
                        out.append(f"{inner}size_t {sel_id}_base = atomic_fetch_add_explicit(&{cur_var}, 1, memory_order_relaxed) % (size_t){num_cases};")
                        out.append(f"{inner}for (size_t {sel_id}_off = 0; {sel_id}_off < (size_t){num_cases}; {sel_id}_off++) {{")
                        out.append(f"{inner}    size_t {sel_id}_idx = ({sel_id}_base + {sel_id}_off) % (size_t){num_cases};")
                        for idx, case, elem, tag, c_elem, ch_var, val_var, ch_s in case_infos:
                            out.append(f"{inner}    if ({sel_id}_idx == (size_t){idx} && lf_chan_try_recv_{tag}({ch_var}, &{val_var}{self._channel_arena(elem)})) {{ {picked_var} = {idx}; break; }}")
                        out.append(f"{inner}}}")
                        if s.default_block is None:
                            out.append(f"{inner}if ({picked_var} >= 0) {{ lf_select_end(&{sel_id}_wait); break; }}")
                            out.append(f"{inner}lf_select_wait(&{sel_id}_wait);")
                            out.append(f"{ind}}}")
                    for idx, case, elem, tag, c_elem, ch_var, val_var, ch_s in case_infos:
                        prefix = "if" if idx == 0 else "} else if"
                        out.append(f"{ind}{prefix} ({picked_var} == {idx}) {{")
                        if case.binding and case.binding != "_":
                            out.append(f"{ind}    {c_elem} {case.binding} = {val_var};")
                        out.extend(self.block(case.body.statements, level + 1))
                    if s.default_block is not None:
                        if case_infos:
                            out.append(f"{ind}}} else {{")
                            out.extend(self.block(s.default_block.statements, level + 1))
                            out.append(f"{ind}}}")
                        else:
                            out.extend(self.block(s.default_block.statements, level))
                    elif case_infos:
                        out.append(f"{ind}}}")
                else:
                    raise LanFlowError(f"C11 backend does not support {type(s).__name__}", s.span)
            if not (statements and isinstance(statements[-1], (ReturnStmt, BreakStmt, ContinueStmt))):
                for name in reversed(self.block_py_locals_stack[-1]):
                    out.append(f"{ind}Py_XDECREF({name});")
        finally:
            self.block_py_locals_stack.pop()
        return out

    def _emit_task_helper(
        self,
        kind: str,
        body,
        captured_vars: list[tuple[str, Type]],
        fut_var: str | None,
        fut_tag: str | None,
        fut_elem: Type | None,
        prelude: list[str],
    ) -> str:
        task_id = self._next_tmp(f"_lf_task_{kind}_")
        args_struct = f"_LFTArgs{task_id}"
        caps = [(n, t) for (n, t) in (captured_vars or []) if n not in self.py_imports]
        fields: list[str] = []
        if fut_var is not None and fut_tag is not None:
            fields.append(f"    LFFuture_{fut_tag} _fut;")
        for cname, ct in caps:
            fields.append(f"    {self.ctype(ct)} {cname};")
        has_args = bool(fields)
        if has_args:
            self.task_protos.append(f"typedef struct {args_struct} {{")
            # A captured task owns its queue node until the entry stub unpacks it.
            node_field = "_lf_queue_node"
            while any(name == node_field for name, _ in caps):
                node_field += "_"
            self.task_protos.append(f"    LFTaskNode {node_field};")
            self.task_protos.extend(fields)
            self.task_protos.append(f"}} {args_struct};")
        self.task_protos.append(f"static void {task_id}(void *_raw);")

        prev_ret = self.current_return
        prev_arena = self.use_local_arena
        prev_arena_needed = self.arena_needed
        prev_main = self.in_main
        prev_fut_tag = self.async_future_tag
        prev_fut_elem = self.async_future_elem
        prev_safe = self.safe_loop_indices
        prev_py_tmps = self.stmt_py_tmps
        prev_py_frames = self.block_py_locals_stack
        prev_loop_cleanup = self.loop_cleanup_stack
        prev_heap_vars = self.heap_var_names
        prev_stage_finish = self.stage_finish_lines
        task_arena_needed = False
        try:
            self.current_return = fut_elem if fut_elem is not None else UNIT
            self.use_local_arena = (
                (not self._node_escapes_concurrency(body))
                and self._is_heap_free_type(self.current_return)
                and all(self._is_arena_safe_param_type(ct) for _, ct in caps)
                and _node_matches(body, self._may_allocate)
            )
            self.arena_needed = False
            self.in_main = False
            self.async_future_tag = fut_tag
            self.async_future_elem = fut_elem
            self.safe_loop_indices = {}
            self.stmt_py_tmps = []
            self.block_py_locals_stack = []
            self.loop_cleanup_stack = []
            self.heap_var_names = set()
            self.stage_finish_lines = None
            task_body = self.block(body.statements, 1)
            if self.use_local_arena and self.arena_needed:
                self.any_arena_used = True
                task_arena_needed = True
        finally:
            self.current_return = prev_ret
            self.use_local_arena = prev_arena
            self.arena_needed = prev_arena_needed
            self.in_main = prev_main
            self.async_future_tag = prev_fut_tag
            self.async_future_elem = prev_fut_elem
            self.safe_loop_indices = prev_safe
            self.stmt_py_tmps = prev_py_tmps
            self.block_py_locals_stack = prev_py_frames
            self.loop_cleanup_stack = prev_loop_cleanup
            self.heap_var_names = prev_heap_vars
            self.stage_finish_lines = prev_stage_finish

        tlines: list[str] = [f"static void {task_id}(void *_raw) {{"]
        if task_arena_needed:
            tlines.append("    LFArena _arena = {0};")
        if has_args:
            tlines.append(f"    {args_struct} *_args = ({args_struct} *)_raw;")
            if fut_var is not None and fut_tag is not None:
                tlines.append(f"    LFFuture_{fut_tag} _fut = _args->_fut;")
            for cname, ct in caps:
                tlines.append(f"    {self.ctype(ct)} {cname} = _args->{cname};")
            tlines.append("    free(_args);")
        else:
            tlines.append("    (void)_raw;")
        tlines.extend(task_body)
        if fut_var is not None and fut_tag is not None:
            if fut_elem == UNIT or fut_elem is None:
                tlines.append(f"    lf_future_complete_{fut_tag}(_fut, 0);")
            else:
                tlines.append(f"    lf_future_complete_{fut_tag}(_fut, ({self._field_ctype(fut_elem)}){{0}});")
        tlines.extend(["}", ""])
        if task_arena_needed:
            # A spawn block may fall through without an explicit return.
            tlines.insert(-2, "    lf_arena_free(&_arena);")
        self.task_defs.extend(tlines)

        if not has_args:
            return f"lf_runtime_spawn({task_id}, NULL)"
        arg_var = self._next_tmp("_targ_")
        prelude.append(f"{args_struct} *{arg_var} = ({args_struct} *)calloc(1, sizeof({args_struct}));")
        prelude.append(f'if (!{arg_var}) {{ fprintf(stderr, "task allocation failed\\n"); exit(1); }}')
        if fut_var is not None:
            prelude.append(f"{arg_var}->_fut = {fut_var};")
        for cname, _ in caps:
            prelude.append(f"{arg_var}->{cname} = {cname};")
        return f"lf_runtime_spawn_owned({task_id}, &{arg_var}->{node_field})"

    def _emit_fn_call(self, callee_expr, callee_t: Type, arguments: list, prelude: list[str] | None) -> str:
        c_fn = self.ctype(callee_t)
        callee_s = self.expr(callee_expr, prelude)
        arg_exprs = [self.expr(a, prelude) for a in arguments]
        ret_t = UNIT if callee_t.args[-1] == ANY else self._resolve_type(callee_t.args[-1])
        if prelude is None:
            if not isinstance(callee_expr, NameExpr):
                raise LanFlowError("C11 complex Fn callee requires statement context", callee_expr.span)
            fn_tmp = callee_s
        else:
            fn_tmp = self._next_tmp("_fn_")
            prelude.append(f"{c_fn} {fn_tmp} = {callee_s};")
        call_s = f"{fn_tmp}.call({', '.join([f'{fn_tmp}.env'] + arg_exprs)})"
        if ret_t == PY_VALUE:
            return self._wrap_owned_py(call_s, prelude)
        return call_s

    def _emit_lambda(self, expression: LambdaExpr, prelude: list[str] | None) -> str:
        lam_t = self._expr_type(expression, expression.span)
        fn_ctype = self.ctype(lam_t)
        ret_t = UNIT if lam_t.args[-1] == ANY else self._resolve_type(lam_t.args[-1])
        ret_ctype = self.ctype(ret_t)
        caps = [(n, self._resolve_type(t)) for (n, t) in (getattr(expression, "captured_vars", []) or []) if n not in self.py_imports]
        lam_id = self._next_tmp("_lf_lam_")
        env_struct = f"_LFLamEnv{lam_id}"
        c_params = ", ".join(["void *_raw"] + [f"{self._param_ctype(p.type_name)} {p.name}" for p in expression.params])
        if caps:
            self.task_protos.append(f"typedef struct {env_struct} {{")
            for cname, ct in caps:
                self.task_protos.append(f"    {self.ctype(ct)} {cname};")
            self.task_protos.append(f"}} {env_struct};")
        self.task_protos.append(f"static {ret_ctype} {lam_id}({c_params});")

        prev_state = (
            self.current_return,
            self.use_local_arena,
            self.arena_needed,
            self.in_main,
            self.async_future_tag,
            self.async_future_elem,
            self.safe_loop_indices,
            self.stmt_py_tmps,
            self.block_py_locals_stack,
            self.loop_cleanup_stack,
            self.heap_var_names,
        )
        try:
            self.current_return = ret_t
            self.use_local_arena = False
            self.arena_needed = False
            self.in_main = False
            self.async_future_tag = None
            self.async_future_elem = None
            self.safe_loop_indices = {}
            self.stmt_py_tmps = []
            self.block_py_locals_stack = []
            self.loop_cleanup_stack = []
            self.heap_var_names = set()
            lam_body = self.block(expression.body.statements, 1)
        finally:
            (
                self.current_return,
                self.use_local_arena,
                self.arena_needed,
                self.in_main,
                self.async_future_tag,
                self.async_future_elem,
                self.safe_loop_indices,
                self.stmt_py_tmps,
                self.block_py_locals_stack,
                self.loop_cleanup_stack,
                self.heap_var_names,
            ) = prev_state

        llines = [f"static {ret_ctype} {lam_id}({c_params}) {{"]
        if caps:
            llines.append(f"    {env_struct} *_env = ({env_struct} *)_raw;")
            for cname, ct in caps:
                llines.append(f"    {self.ctype(ct)} {cname} = _env->{cname};")
        else:
            llines.append("    (void)_raw;")
        llines.extend(lam_body)
        llines.extend(["}", ""])
        self.task_defs.extend(llines)

        if not caps:
            return f"({fn_ctype}){{ .env = NULL, .call = {lam_id} }}"
        if prelude is None:
            raise LanFlowError("C11 capturing closure requires statement context", expression.span)
        env_var = self._next_tmp("_env_")
        if self.use_local_arena:
            self.arena_needed = True
            alloc_expr = f"({env_struct} *)lf_arena_alloc(&_arena, sizeof({env_struct}))"
        else:
            alloc_expr = f"({env_struct} *)calloc(1, sizeof({env_struct}))"
        prelude.append(f"{env_struct} *{env_var} = {alloc_expr};")
        for cname, _ in caps:
            prelude.append(f"{env_var}->{cname} = {cname};")
        return f"({fn_ctype}){{ .env = {env_var}, .call = {lam_id} }}"

    @staticmethod
    def _type_depth(type_obj: Type) -> int:
        if not type_obj.args:
            return 0
        return 1 + max(_CEmitter._type_depth(arg) for arg in type_obj.args)

    def _collect_deps(self, type_or_name) -> list[str]:
        t = self._resolve_type(type_or_name)
        if t.name in self.records and not t.args:
            return [t.name]
        if t.name in self.enums and not t.args and any(v.payload_types for v in self.enums[t.name].variants):
            return [t.name]
        if t.name == "Array" and len(t.args) == 1:
            elem = INT if t.args[0] == ANY else t.args[0]
            return [f"LFArray_{self._mangle(elem)}"]
        if t.name == "Tuple" and t.args:
            return ["LFTuple_" + "_".join(self._mangle(a) for a in t.args)]
        if t.name == "Option" and len(t.args) == 1:
            inner = INT if t.args[0] == ANY else t.args[0]
            return [f"LFOption_{self._mangle(inner)}"]
        if t.name == "Result" and len(t.args) == 2:
            ok_t = INT if t.args[0] == ANY else t.args[0]
            err_t = TEXT if t.args[1] == ANY else t.args[1]
            return [f"LFResult_{self._mangle(ok_t)}_{self._mangle(err_t)}"]
        if t.name == "Map" and len(t.args) == 2:
            k_t = TEXT if t.args[0] == ANY else t.args[0]
            v_t = INT if t.args[1] == ANY else t.args[1]
            return [f"LFMap_{self._mangle(k_t)}_{self._mangle(v_t)}"]
        if t.name == "Channel" and len(t.args) == 1:
            elem = INT if t.args[0] == ANY else t.args[0]
            return [f"LFChannel_{self._mangle(elem)}"]
        if t.name == "Mutex" and len(t.args) == 1:
            elem = INT if t.args[0] == ANY else t.args[0]
            return [f"LFMutex_{self._mangle(elem)}"]
        if t.name == "Atomic" and len(t.args) == 1:
            elem = INT if t.args[0] == ANY else t.args[0]
            return [f"LFAtomic_{self._mangle(elem)}"]
        if t.name == "Future" and len(t.args) == 1:
            elem = UNIT if t.args[0] == ANY else t.args[0]
            return [f"LFFuture_{self._mangle(elem)}"]
        if t.name == "Fn" and len(t.args) >= 1:
            param_ts = tuple(INT if a == ANY else self._resolve_type(a) for a in t.args[:-1])
            ret_t = UNIT if t.args[-1] == ANY else self._resolve_type(t.args[-1])
            return [f"LFFn_{self._mangle(Type('Fn', param_ts + (ret_t,)))}"]
        return []

    def _register_py_box(self, type_or_name) -> str:
        t = self._resolve_type(type_or_name)
        self.uses_python = True
        self.ctype(t)
        tag = self._mangle(t)
        if tag not in self.py_box_types:
            self.py_box_types[tag] = t
            if t.name == "Array" and t.args:
                elem = INT if t.args[0] == ANY else t.args[0]
                self._register_py_box(elem)
            elif t.name == "Map" and len(t.args) == 2:
                kt = TEXT if t.args[0] == ANY else t.args[0]
                vt = INT if t.args[1] == ANY else t.args[1]
                self._register_py_box(kt)
                self._register_py_box(vt)
        return tag

    def _py_box_expr(self, t: Type, expr_s: str) -> str:
        return f"lf_py_box_{self._register_py_box(t)}({expr_s})"

    def _format_py_call(self, fn_expr: str, typed_args: list[tuple[Type, str]]) -> str:
        self.uses_python = True
        if not typed_args:
            return f"lf_py_call({fn_expr}, 0, NULL)"
        boxed = ", ".join(self._py_box_expr(t, e) for t, e in typed_args)
        return f"lf_py_call({fn_expr}, {len(typed_args)}, (LF_PyValue[]){{{boxed}}})"

    def _format_py_call_method(self, recv_expr: str, attr: str, typed_args: list[tuple[Type, str]]) -> str:
        self.uses_python = True
        if not typed_args:
            return f'lf_py_call_method({recv_expr}, "{attr}", 0, NULL)'
        boxed = ", ".join(self._py_box_expr(t, e) for t, e in typed_args)
        return f'lf_py_call_method({recv_expr}, "{attr}", {len(typed_args)}, (LF_PyValue[]){{{boxed}}})'

    def _emit_cpython_runtime(self) -> list[str]:
        if not self.uses_python:
            return []
        lines = [
            "static inline void lf_py_init(void) {",
            "    if (Py_IsInitialized()) return;",
            "    PyConfig config;",
            "    PyConfig_InitPythonConfig(&config);",
            "    PyStatus st = PyConfig_SetString(&config, &config.program_name, L\"lanflow\");",
            "#ifdef LF_PY_HOME",
            "    if (!PyStatus_Exception(st) && !getenv(\"PYTHONHOME\")) {",
            "        st = PyConfig_SetString(&config, &config.home, LF_PY_HOME);",
            "    }",
            "#endif",
            "    if (!PyStatus_Exception(st)) {",
            "        st = Py_InitializeFromConfig(&config);",
            "    }",
            "    PyConfig_Clear(&config);",
            "    if (PyStatus_Exception(st)) { fprintf(stderr, \"failed to initialize CPython\\n\"); exit(1); }",
            "}",
            "static inline void lf_py_check(const char *ctx) {",
            "    if (PyErr_Occurred()) { fprintf(stderr, \"Python error in %s:\\n\", ctx); PyErr_Print(); exit(1); }",
            "}",
            "static inline LF_PyValue lf_py_import(const char *mod_name) {",
            "    lf_py_init();",
            "    PyObject *m = PyImport_ImportModule(mod_name);",
            '    if (!m) { lf_py_check(mod_name); fprintf(stderr, "cannot import Python module %s\\n", mod_name); exit(1); }',
            "    return m;",
            "}",
            "static inline LF_PyValue lf_py_getattr(LF_PyValue obj, const char *attr) {",
            "    PyObject *r = PyObject_GetAttrString(obj, attr);",
            "    if (!r) lf_py_check(attr);",
            "    return r;",
            "}",
            "static inline LF_PyValue lf_py_call(LF_PyValue fn_obj, int32_t nargs, const LF_PyValue *args) {",
            "    PyObject *tup = PyTuple_New((Py_ssize_t)nargs);",
            "    for (int32_t i = 0; i < nargs; i++) { PyTuple_SetItem(tup, (Py_ssize_t)i, args[i]); }",
            "    PyObject *res = PyObject_CallObject(fn_obj, tup);",
            "    Py_DECREF(tup);",
            '    if (!res) lf_py_check("call");',
            "    return res;",
            "}",
            "static inline LF_PyValue lf_py_call_method(LF_PyValue obj, const char *attr, int32_t nargs, const LF_PyValue *args) {",
            "    LF_PyValue fn_obj = lf_py_getattr(obj, attr);",
            "    LF_PyValue res = lf_py_call(fn_obj, nargs, args);",
            "    Py_DECREF(fn_obj);",
            "    return res;",
            "}",
            "static inline LF_PyValue lf_py_getitem(LF_PyValue obj, LF_PyValue key) {",
            "    PyObject *res = PyObject_GetItem(obj, key);",
            "    Py_DECREF(key);",
            '    if (!res) lf_py_check("getitem");',
            "    return res;",
            "}",
            "static inline void lf_py_setitem(LF_PyValue obj, LF_PyValue key, LF_PyValue val) {",
            "    int rc = PyObject_SetItem(obj, key, val);",
            "    Py_DECREF(key);",
            "    Py_DECREF(val);",
            '    if (rc < 0) lf_py_check("setitem");',
            "}",
            "static inline int32_t lf_py_as_int(LF_PyValue v) {",
            "    long r = PyLong_AsLong(v);",
            '    lf_py_check("py_int");',
            "    return (int32_t)r;",
            "}",
            "static inline double lf_py_as_float(LF_PyValue v) {",
            "    double r = PyFloat_AsDouble(v);",
            '    lf_py_check("py_float");',
            "    return r;",
            "}",
            "static inline bool lf_py_as_bool(LF_PyValue v) {",
            "    int r = PyObject_IsTrue(v);",
            '    if (r < 0) lf_py_check("py_bool");',
            "    return r > 0;",
            "}",
            "static inline const char *lf_py_as_text(LFArena * restrict arena, LF_PyValue v) {",
            "    PyObject *s = PyObject_Str(v);",
            '    if (!s) lf_py_check("py_text");',
            "    Py_ssize_t sz = 0;",
            "    const char *utf = PyUnicode_AsUTF8AndSize(s, &sz);",
            '    if (!utf) { Py_DECREF(s); lf_py_check("py_text_utf8"); }',
            "    char *buf = (char *)lf_arena_alloc(arena, (size_t)sz + 1);",
            "    memcpy(buf, utf, (size_t)sz);",
            "    buf[sz] = '\\0';",
            "    Py_DECREF(s);",
            "    return buf;",
            "}",
            "static inline int32_t lf_py_len(LF_PyValue v) {",
            "    Py_ssize_t n = PyObject_Length(v);",
            '    if (n < 0) lf_py_check("py_len");',
            "    return (int32_t)n;",
            "}",
            "static inline void lf_py_print(LF_PyValue v) {",
            "    PyObject *s = PyObject_Str(v);",
            '    if (!s) lf_py_check("print");',
            "    const char *utf = PyUnicode_AsUTF8(s);",
            '    printf("%s\\n", utf ? utf : "<py>");',
            "    Py_DECREF(s);",
            "}",
        ]
        for alias, decl in self.py_imports.items():
            cid = _sanitize_c_id(alias)
            mod_esc = decl.module.replace("\\", "\\\\").replace('"', '\\"')
            lines.append(
                f'static inline LF_PyValue lf_py_mod_{cid}(void) {{ static LF_PyValue _m = NULL; if (!_m) _m = lf_py_import("{mod_esc}"); return _m; }}'
            )
        lines.append("")
        return lines

    def _emit_cpython_boxers(self) -> list[str]:
        if not self.uses_python or not self.py_box_types:
            return []
        lines: list[str] = []
        for tag, t in sorted(self.py_box_types.items(), key=lambda kv: self._type_depth(kv[1])):
            rt = self._resolve_type(t)
            ct = self.ctype(rt)
            if rt == UNIT:
                lines.append(f"static inline LF_PyValue lf_py_box_{tag}(int32_t v) {{ (void)v; Py_INCREF(Py_None); return Py_None; }}")
            elif rt == PY_VALUE:
                lines.append(f"static inline LF_PyValue lf_py_box_{tag}(LF_PyValue v) {{ if (!v) {{ Py_INCREF(Py_None); return Py_None; }} Py_INCREF(v); return v; }}")
            elif rt in {INT, Type("UInt8"), Type("UInt16"), Type("UInt32")}:
                lines.append(f"static inline LF_PyValue lf_py_box_{tag}({ct} v) {{ return PyLong_FromLong((long)v); }}")
            elif rt == Type("UInt64"):
                lines.append(f"static inline LF_PyValue lf_py_box_{tag}({ct} v) {{ return PyLong_FromUnsignedLongLong((unsigned long long)v); }}")
            elif rt == FLOAT:
                lines.append(f"static inline LF_PyValue lf_py_box_{tag}({ct} v) {{ return PyFloat_FromDouble(v); }}")
            elif rt == BOOL:
                lines.append(f"static inline LF_PyValue lf_py_box_{tag}({ct} v) {{ return PyBool_FromLong((long)v); }}")
            elif rt == CHAR:
                lines.append(f"static inline LF_PyValue lf_py_box_{tag}({ct} v) {{ return PyUnicode_FromStringAndSize(&v, 1); }}")
            elif rt == TEXT:
                lines.append(f"static inline LF_PyValue lf_py_box_{tag}({ct} v) {{ return PyUnicode_FromString(v); }}")
            elif rt.name == "Array" and rt.args:
                elem = INT if rt.args[0] == ANY else rt.args[0]
                etag = self._mangle(elem)
                lines.extend([
                    f"static inline LF_PyValue lf_py_box_{tag}({ct} a) {{",
                    "    PyObject *lst = PyList_New((Py_ssize_t)a.len);",
                    f"    for (int32_t i = 0; i < a.len; i++) {{ PyList_SetItem(lst, (Py_ssize_t)i, lf_py_box_{etag}(a.data[i])); }}",
                    "    return lst;",
                    "}",
                ])
            elif rt.name == "Map" and len(rt.args) == 2:
                kt = TEXT if rt.args[0] == ANY else rt.args[0]
                vt = INT if rt.args[1] == ANY else rt.args[1]
                ktag, vtag = self._mangle(kt), self._mangle(vt)
                lines.extend([
                    f"static inline LF_PyValue lf_py_box_{tag}({ct} m) {{",
                    "    PyObject *d = PyDict_New();",
                    "    if (m.state) {",
                    "        for (int32_t i = 0; i < m.state->cap; i++) {",
                    "            if (!m.state->buckets[i].occupied) continue;",
                    f"            PyObject *pk = lf_py_box_{ktag}(m.state->buckets[i].key);",
                    f"            PyObject *pv = lf_py_box_{vtag}(*lf_map_value_{ktag}_{vtag}(&m.state->buckets[i]));",
                    "            PyDict_SetItem(d, pk, pv);",
                    "            Py_DECREF(pk); Py_DECREF(pv);",
                    "        }",
                    "    }",
                    "    return d;",
                    "}",
                ])
            else:
                raise LanFlowError(f"C11 backend cannot box type {rt} into PyValue")
        lines.append("")
        return lines

    def _emit_concurrency_runtime(self) -> list[str]:
        if not self.uses_concurrency:
            return []
        blocking_select = _node_matches(self.program, lambda n: isinstance(n, SelectStmt) and bool(n.cases) and n.default_block is None)
        grow_guard = "lf_rt_blocked && " if self.uses_reactor else ""
        select_init = " lf_mutex_base_init(&lf_select_mu);" if blocking_select else ""
        buffers = any(self._message_fields(elem) for elem in self.channels.values())
        return [
            "#ifndef LF_CHANNEL_TRACE",
            "#define LF_CHANNEL_TRACE(event) ((void)0)",
            "#endif",
            "#ifndef LF_STAGE_RETRIES",
            "#define LF_STAGE_RETRIES 64",
            "#endif",
            "static inline void lf_stage_pause(void) {",
            "#if defined(_WIN32)",
            "    YieldProcessor();",
            "#elif defined(__i386__) || defined(__x86_64__)",
            "    __builtin_ia32_pause();",
            "#elif defined(__aarch64__)",
            '    __asm__ volatile("yield");',
            "#else",
            "    atomic_signal_fence(memory_order_seq_cst);",
            "#endif",
            "}",
            "#ifdef _WIN32",
            "typedef CRITICAL_SECTION LFMutexBase;",
            "typedef CRITICAL_SECTION LFRecMutexBase;",
            "typedef CONDITION_VARIABLE LFCondVar;",
            "static inline void lf_mutex_base_init(LFMutexBase *m) { InitializeCriticalSection(m); }",
            "static inline void lf_rec_mutex_init(LFRecMutexBase *m) { InitializeCriticalSection(m); }",
            "static inline void lf_mutex_base_lock(LFMutexBase *m) { EnterCriticalSection(m); }",
            "static inline void lf_mutex_base_unlock(LFMutexBase *m) { LeaveCriticalSection(m); }",
            "static inline void lf_cond_init(LFCondVar *c) { InitializeConditionVariable(c); }",
            "static inline void lf_cond_wait(LFCondVar *c, LFMutexBase *m) { SleepConditionVariableCS(c, m, INFINITE); }",
            "static inline void lf_cond_broadcast(LFCondVar *c) { WakeAllConditionVariable(c); }",
            "static inline void lf_thread_yield(void) { SwitchToThread(); }",
            "static inline void lf_thread_yield_backoff(int spin) { if (spin < 64) SwitchToThread(); else Sleep(1); }",
            "#else",
            "typedef pthread_mutex_t LFMutexBase;",
            "typedef pthread_mutex_t LFRecMutexBase;",
            "typedef pthread_cond_t LFCondVar;",
            "static inline void lf_mutex_base_init(LFMutexBase *m) { pthread_mutex_init(m, NULL); }",
            "static inline void lf_rec_mutex_init(LFRecMutexBase *m) { pthread_mutexattr_t a; pthread_mutexattr_init(&a); pthread_mutexattr_settype(&a, PTHREAD_MUTEX_RECURSIVE); pthread_mutex_init(m, &a); pthread_mutexattr_destroy(&a); }",
            "static inline void lf_mutex_base_lock(LFMutexBase *m) { pthread_mutex_lock(m); }",
            "static inline void lf_mutex_base_unlock(LFMutexBase *m) { pthread_mutex_unlock(m); }",
            "static inline void lf_cond_init(LFCondVar *c) { pthread_cond_init(c, NULL); }",
            "static inline void lf_cond_wait(LFCondVar *c, LFMutexBase *m) { pthread_cond_wait(c, m); }",
            "static inline void lf_cond_broadcast(LFCondVar *c) { pthread_cond_broadcast(c); }",
            "static inline void lf_thread_yield(void) { sched_yield(); }",
            "static inline void lf_thread_yield_backoff(int spin) { if (spin < 64) sched_yield(); else { struct timespec ts = {0, 1000000L}; nanosleep(&ts, NULL); } }",
            "#endif",
            "typedef int (*LFCoroPollFn)(void *frame);",
            "typedef struct LFCoroWaiter { LFCoroPollFn poll; void *frame; struct LFCoroWaiter *next; } LFCoroWaiter;",
            "typedef struct LFTaskNode { void (*fn)(void *); LFCoroPollFn poll; void *arg; struct LFTaskNode *next; } LFTaskNode;",
            "static LFMutexBase lf_rt_mu;",
            "static LFCondVar lf_rt_cv, lf_rt_work;",
            *([
                "#define LF_HAS_BLOCKING_SELECT 1",
                "static LFMutexBase lf_select_mu;",

            ] if blocking_select else []),
            "static LFTaskNode *lf_rt_head = NULL, *lf_rt_tail = NULL;",
            "static atomic_size_t lf_rt_active = 0;",
            "static size_t lf_rt_busy = 0, lf_rt_blocked = 0, lf_rt_workers = 0;",
            "#define LF_RT_MAX_WORKERS 256u",
            "static _Thread_local int _lf_rt_worker = 0;",
            "static inline void _lf_rt_thread_done(void) {",
            "    lf_mutex_base_lock(&lf_rt_mu);",
            "    if (lf_rt_busy) lf_rt_busy--;",
            "    size_t prev = atomic_fetch_sub_explicit(&lf_rt_active, 1u, memory_order_acq_rel);",
            "    if (prev == 1u) lf_cond_broadcast(&lf_rt_cv);",
            "    lf_mutex_base_unlock(&lf_rt_mu);",
            "}",
            "static inline void _lf_rt_coro_suspended(void) {",
            "    lf_mutex_base_lock(&lf_rt_mu);",
            "    if (lf_rt_busy) lf_rt_busy--;",
            "    lf_mutex_base_unlock(&lf_rt_mu);",
            "}",
            "static void _lf_rt_worker_loop(void);",
            "#ifdef _WIN32",
            "static INIT_ONCE lf_rt_once = INIT_ONCE_STATIC_INIT;",
            "static unsigned __stdcall lf_win_worker_entry(void *unused);",
            "static void _lf_rt_start_worker_locked(void) {",
            "    if (lf_rt_workers >= LF_RT_MAX_WORKERS) return;",
            "    uintptr_t h = _beginthreadex(NULL, 0, lf_win_worker_entry, NULL, 0, NULL);",
            "    if (h) { CloseHandle((HANDLE)h); lf_rt_workers++; }",
            "}",
            "static BOOL CALLBACK _lf_rt_init_once(PINIT_ONCE o, PVOID p, PVOID *c) {",
            f"    (void)o; (void)p; (void)c; lf_mutex_base_init(&lf_rt_mu); lf_cond_init(&lf_rt_cv); lf_cond_init(&lf_rt_work);{select_init}",
            "    lf_mutex_base_lock(&lf_rt_mu); for (size_t i = 0; i < 4u; i++) _lf_rt_start_worker_locked(); lf_mutex_base_unlock(&lf_rt_mu); return TRUE;",
            "}",
            "static inline void lf_runtime_init(void) { InitOnceExecuteOnce(&lf_rt_once, _lf_rt_init_once, NULL, NULL); }",
            "static unsigned __stdcall lf_win_worker_entry(void *unused) { (void)unused; _lf_rt_worker_loop(); return 0; }",
            "#else",
            "static pthread_once_t lf_rt_once = PTHREAD_ONCE_INIT;",
            "static void *_lf_rt_posix_worker(void *unused);",
            "static void _lf_rt_start_worker_locked(void) {",
            "    if (lf_rt_workers >= LF_RT_MAX_WORKERS) return;",
            "    pthread_attr_t attr; pthread_attr_init(&attr); pthread_attr_setdetachstate(&attr, PTHREAD_CREATE_DETACHED);",
            "    pthread_t h; if (pthread_create(&h, &attr, _lf_rt_posix_worker, NULL) == 0) lf_rt_workers++; pthread_attr_destroy(&attr);",
            "}",
            f"static void _lf_rt_init_once(void) {{ lf_mutex_base_init(&lf_rt_mu); lf_cond_init(&lf_rt_cv); lf_cond_init(&lf_rt_work);{select_init} lf_mutex_base_lock(&lf_rt_mu); for (size_t i = 0; i < 4u; i++) _lf_rt_start_worker_locked(); lf_mutex_base_unlock(&lf_rt_mu); }}",
            "static inline void lf_runtime_init(void) { pthread_once(&lf_rt_once, _lf_rt_init_once); }",
            "static void *_lf_rt_posix_worker(void *unused) { (void)unused; _lf_rt_worker_loop(); return NULL; }",
            "#endif",
            "static void _lf_rt_worker_loop(void) {",
            "    _lf_rt_worker = 1;",
            "    for (;;) { LFTaskNode *task; lf_mutex_base_lock(&lf_rt_mu);",
            "        while (!lf_rt_head) lf_cond_wait(&lf_rt_work, &lf_rt_mu);",
            "        task = lf_rt_head; lf_rt_head = task->next; if (!lf_rt_head) lf_rt_tail = NULL; lf_rt_busy++; lf_mutex_base_unlock(&lf_rt_mu);",
            "        if (task->poll) {",
            "            LFCoroPollFn poll = task->poll; void *frame = task->arg; free(task);",
            "            if (poll(frame) == 0) { free(frame); _lf_rt_thread_done(); }",
            "            else { _lf_rt_coro_suspended(); }",
            "        } else {",
            "            void (*fn)(void *) = task->fn; void *arg = task->arg; if (arg != (void *)task) free(task);",
            "            fn(arg); _lf_rt_thread_done();",
            "        }",
            "    }",
            "}",
            "static inline void _lf_rt_enter_block(void) {",
            "    lf_mutex_base_lock(&lf_rt_mu);",
            "    if (_lf_rt_worker) {",
            "        if (lf_rt_busy) lf_rt_busy--;",
            "        lf_rt_blocked++;",
            "    }",
            f"    if (lf_rt_head && {grow_guard}lf_rt_busy + lf_rt_blocked >= lf_rt_workers && lf_rt_workers < LF_RT_MAX_WORKERS) _lf_rt_start_worker_locked();",
            "    lf_mutex_base_unlock(&lf_rt_mu);",
            "}",
            "static inline void _lf_rt_exit_block(void) {",
            "    if (!_lf_rt_worker) return;",
            "    lf_mutex_base_lock(&lf_rt_mu);",
            "    if (lf_rt_blocked) lf_rt_blocked--;",
            "    lf_rt_busy++;",
            "    lf_mutex_base_unlock(&lf_rt_mu);",
            "}",
            "static inline void _lf_rt_submit(LFTaskNode *task, void (*fn)(void *), LFCoroPollFn poll, void *arg, int inc_active) {",
            "    task->fn = fn; task->poll = poll; task->arg = arg; task->next = NULL;",
            "    lf_mutex_base_lock(&lf_rt_mu); if (lf_rt_tail) lf_rt_tail->next = task; else lf_rt_head = task; lf_rt_tail = task;",
            "    if (inc_active) atomic_fetch_add_explicit(&lf_rt_active, 1u, memory_order_acq_rel);",
            f"    if ({grow_guard}lf_rt_busy + lf_rt_blocked >= lf_rt_workers && lf_rt_workers < LF_RT_MAX_WORKERS) _lf_rt_start_worker_locked();",
            "    lf_cond_broadcast(&lf_rt_work); lf_mutex_base_unlock(&lf_rt_mu);",
            "}",
            "static inline void lf_runtime_spawn_owned(void (*fn)(void *), LFTaskNode *task) {",
            "    lf_runtime_init(); _lf_rt_submit(task, fn, NULL, task, 1);",
            "}",
            "static inline void _lf_rt_enqueue(void (*fn)(void *), LFCoroPollFn poll, void *arg, int inc_active) {",
            "    lf_runtime_init(); LFTaskNode *task = (LFTaskNode *)malloc(sizeof(LFTaskNode));",
            "    if (!task) { fprintf(stderr, \"failed to allocate task\\n\"); exit(1); }",
            "    _lf_rt_submit(task, fn, poll, arg, inc_active);",
            "}",
            "static inline void lf_runtime_spawn(void (*fn)(void *), void *arg) { _lf_rt_enqueue(fn, NULL, arg, 1); }",
            "static inline void lf_runtime_spawn_coro(LFCoroPollFn poll, void *frame) { _lf_rt_enqueue(NULL, poll, frame, 1); }",
            "static inline void _lf_rt_requeue_coro(LFCoroPollFn poll, void *frame) { LF_CHANNEL_TRACE(requeue); _lf_rt_enqueue(NULL, poll, frame, 0); }",
            *([
                "typedef struct LFSelectWait LFSelectWait;",
                "typedef struct LFSelectLink LFSelectLink;",
                "typedef struct {",
                "    atomic_size_t count;",
                "    LFSelectLink *head;",
                "} LFSelectSource;",
                "struct LFSelectLink {",
                "    LFSelectSource *source;",
                "    LFSelectLink *next, **previous;",
                "    LFSelectWait *wait;",
                "};",
                "struct LFSelectWait {",
                "    LFSelectLink *links;",
                "    size_t count;",
                "    bool notified;",
                "    LFCondVar *cv;",
                "    LFCoroWaiter coro;",
                "};",
                "static inline void lf_select_begin(LFSelectWait *wait, LFSelectLink *links,",
                "                                   LFSelectSource *const *sources, size_t count) {",
                "    lf_mutex_base_lock(&lf_select_mu);",
                "    *wait = (LFSelectWait){.links = links, .count = count};",
                "    for (size_t i = 0; i < count; ++i) {",
                "        LFSelectSource *source = sources[i];",
                "        LFSelectLink *link = &links[i];",
                "        *link = (LFSelectLink){source, source->head, &source->head, wait};",
                "        if (link->next) link->next->previous = &link->next;",
                "        source->head = link;",
                "        atomic_fetch_add_explicit(&source->count, 1u, memory_order_seq_cst);",
                "    }",
                "    lf_mutex_base_unlock(&lf_select_mu);",
                "    /* Pair with the publisher's fence before probing channel slots. */",
                "    atomic_thread_fence(memory_order_seq_cst);",
                "}",
                "static inline void lf_select_unlink_locked(LFSelectWait *wait) {",
                "    for (size_t i = 0; i < wait->count; ++i) {",
                "        LFSelectLink *link = &wait->links[i];",
                "        *link->previous = link->next;",
                "        if (link->next) link->next->previous = link->previous;",
                "        atomic_fetch_sub_explicit(&link->source->count, 1u, memory_order_seq_cst);",
                "    }",
                "    wait->count = 0;",
                "}",
                "static inline void lf_select_end(LFSelectWait *wait) {",
                "    lf_mutex_base_lock(&lf_select_mu);",
                "    lf_select_unlink_locked(wait);",
                "    lf_mutex_base_unlock(&lf_select_mu);",
                "}",
                "static inline void lf_select_notify(LFSelectSource *source) {",
                "    if (!atomic_load_explicit(&source->count, memory_order_seq_cst)) return;",
                "    LFCoroWaiter *ready = NULL;",
                "    lf_mutex_base_lock(&lf_select_mu);",
                "    while (source->head) {",
                "        LFSelectWait *wait = source->head->wait;",
                "        lf_select_unlink_locked(wait);",
                "        wait->notified = true;",
                "        if (wait->cv) lf_cond_broadcast(wait->cv);",
                "        if (wait->coro.poll) {",
                "            wait->coro.next = ready;",
                "            ready = &wait->coro;",
                "        }",
                "    }",
                "    lf_mutex_base_unlock(&lf_select_mu);",
                "    while (ready) {",
                "        LFCoroWaiter *next = ready->next;",
                "        _lf_rt_requeue_coro(ready->poll, ready->frame);",
                "        ready = next;",
                "    }",
                "}",
                "static inline void lf_select_wait(LFSelectWait *wait) {",
                "    lf_mutex_base_lock(&lf_select_mu);",
                "    if (!wait->notified) {",
                "        LFCondVar cv;",
                "        lf_cond_init(&cv);",
                "        wait->cv = &cv;",
                "        _lf_rt_enter_block();",
                "        do { lf_cond_wait(&cv, &lf_select_mu); } while (!wait->notified);",
                "        _lf_rt_exit_block();",
                "        wait->cv = NULL;",
                "#ifndef _WIN32",
                "        pthread_cond_destroy(&cv);",
                "#endif",
                "    }",
                "    lf_mutex_base_unlock(&lf_select_mu);",
                "}",
                "static inline int lf_select_park(LFSelectWait *wait, LFCoroPollFn poll, void *frame) {",
                "    lf_mutex_base_lock(&lf_select_mu);",
                "    int park = !wait->notified;",
                "    if (park) wait->coro = (LFCoroWaiter){poll, frame, NULL};",
                "    lf_mutex_base_unlock(&lf_select_mu);",
                "    return park;",
                "}",
            ] if blocking_select else []),
            "typedef struct LFResource { void (*drop)(void *); void *ptr; struct LFResource *next; } LFResource;",
            "static LFResource *lf_rt_resources = NULL;",
            "static inline void lf_register_resource(LFResource *node, void (*drop)(void *), void *ptr) {",
            "    lf_runtime_init();",
            "    lf_mutex_base_lock(&lf_rt_mu);",
            "    node->drop = drop; node->ptr = ptr; node->next = lf_rt_resources; lf_rt_resources = node;",
            "    lf_mutex_base_unlock(&lf_rt_mu);",
            "}",
            *(_CHANNEL_BUFFERS.splitlines() if buffers else []),
            "static inline void lf_runtime_join_all(void) {",
            "    lf_runtime_init(); lf_mutex_base_lock(&lf_rt_mu);",
            "    while (atomic_load_explicit(&lf_rt_active, memory_order_acquire) > 0u) lf_cond_wait(&lf_rt_cv, &lf_rt_mu);",
            "    LFResource *pending = lf_rt_resources; lf_rt_resources = NULL;",
            "    lf_mutex_base_unlock(&lf_rt_mu);",
            "    while (pending) { LFResource *next = pending->next; pending->drop(pending->ptr); pending = next; }",
            *(["    lf_arena_free(&lf_rt_messages);"] if buffers else []),
            "}",
            "typedef struct LFWaitGroup { LFMutexBase mu; LFCondVar cv; size_t remaining; } LFWaitGroup;",
            "static inline void lf_wait_group_init(LFWaitGroup *g) { lf_mutex_base_init(&g->mu); lf_cond_init(&g->cv); g->remaining = 0; }",
            "static inline void lf_wait_group_add(LFWaitGroup *g) { lf_mutex_base_lock(&g->mu); g->remaining++; lf_mutex_base_unlock(&g->mu); }",
            "static inline void lf_wait_group_done(LFWaitGroup *g) { lf_mutex_base_lock(&g->mu); if (g->remaining) g->remaining--; if (!g->remaining) lf_cond_broadcast(&g->cv); lf_mutex_base_unlock(&g->mu); }",
            "static inline void lf_wait_group_wait(LFWaitGroup *g) { lf_mutex_base_lock(&g->mu); while (g->remaining) { _lf_rt_enter_block(); lf_cond_wait(&g->cv, &g->mu); _lf_rt_exit_block(); } lf_mutex_base_unlock(&g->mu); }",
            "static inline void lf_wait_group_destroy(LFWaitGroup *g) {",
            "#ifdef _WIN32",
            "    DeleteCriticalSection(&g->mu);",
            "#else",
            "    pthread_mutex_destroy(&g->mu);",
            "    pthread_cond_destroy(&g->cv);",
            "#endif",
            "}",
            "typedef struct LFCancelWaiter { LFMutexBase *mu; LFCondVar *cv; struct LFCancelWaiter *next; } LFCancelWaiter;",
            "typedef struct LFCancelCoroWaiter {",
            "    LFCoroWaiter recv_waiter;",
            "    struct LFCancelTokenImpl *token;",
            "    struct LFCancelCoroWaiter *next;",
            "    struct LFCancelCoroWaiter **link;",
            "    void *channel;",
            "    void (*wake)(struct LFCancelCoroWaiter *);",
            "} LFCancelCoroWaiter;",
            "typedef struct LFCancelTokenImpl {",
            "    _Alignas(64) atomic_int cancelled;",
            "    LFMutexBase mu;",
            "    LFCancelWaiter *waiters;",
            "    LFCancelCoroWaiter *coro_waiters;",
            "} LFCancelTokenImpl;",
            "typedef LFCancelTokenImpl *LFCancelToken;",
            "static inline LFCancelToken lf_cancel_token_new(void) { LFCancelToken t = (LFCancelToken)calloc(1, sizeof(LFCancelTokenImpl)); atomic_init(&t->cancelled, 0); lf_mutex_base_init(&t->mu); return t; }",
            "static inline void lf_cancel_coro_unregister(LFCancelCoroWaiter *w) {",
            "    LFCancelToken t = w->token;",
            "    if (!t) return;",
            "    lf_mutex_base_lock(&t->mu);",
            "    if (w->link) {",
            "        *w->link = w->next;",
            "        if (w->next) w->next->link = w->link;",
            "    }",
            "    w->token = NULL;",
            "    w->link = NULL;",
            "    w->next = NULL;",
            "    lf_mutex_base_unlock(&t->mu);",
            "}",
            "static inline void lf_cancel(LFCancelToken t) {",
            "    lf_mutex_base_lock(&t->mu);",
            "    atomic_store_explicit(&t->cancelled, 1, memory_order_release);",
            "    LFCancelWaiter *w = t->waiters;",
            "    t->waiters = NULL;",
            "    while (w) {",
            "        LFCancelWaiter *next = w->next;",
            "        w->next = NULL;",
            "        lf_mutex_base_lock(w->mu);",
            "        lf_cond_broadcast(w->cv);",
            "        lf_mutex_base_unlock(w->mu);",
            "        w = next;",
            "    }",
            "    while (t->coro_waiters) {",
            "        LFCancelCoroWaiter *pending = t->coro_waiters;",
            "        t->coro_waiters = pending->next;",
            "        if (t->coro_waiters) t->coro_waiters->link = &t->coro_waiters;",
            "        pending->link = NULL;",
            "        pending->wake(pending);",
            "    }",
            "    lf_mutex_base_unlock(&t->mu);",
            "}",
            "static inline bool lf_is_cancelled(LFCancelToken t) { return atomic_load_explicit(&t->cancelled, memory_order_acquire) != 0; }",
            "",
        ]

    def _emit_helpers(self, record_defs: dict[str, tuple[list[str], list[str]]]) -> list[str]:
        lines: list[str] = []
        uses_heap = bool(
            self.arrays or self.maps or self.uses_text_concat or any(self.byte_externs.values())
            or self.any_arena_used or self.arena_needed or self.uses_python
            or any(self._message_fields(elem) for elem in self.channels.values())
            or self.native_builtins & {"text_from_utf8", "tcp_read_bytes", "tcp_write_bytes"}
            or self.uses_stdlib_file or self.uses_stdlib_text or self.uses_program_args or self.uses_text_slice
        )
        if uses_heap:
            lines.extend([
                "typedef struct LFArenaBlock { struct LFArenaBlock *next; size_t used; size_t cap; uint8_t data[]; } LFArenaBlock;",
                "typedef struct LFArena { LFArenaBlock *head; } LFArena;",
                "typedef struct LFArenaMark { LFArenaBlock *block; size_t used; } LFArenaMark;",
                "static inline void *lf_arena_alloc(LFArena * restrict arena, size_t size) {",
                "    if (!arena) return calloc(1, size ? size : 1);",
                "    size_t aligned = (size + 7u) & ~(size_t)7u;",
                "    if (aligned == 0) aligned = 8;",
                "    LFArenaBlock *b = arena->head;",
                "    if (!b || b->used + aligned > b->cap) {",
                "        size_t cap = aligned > 4096 ? aligned : 4096;",
                "        b = (LFArenaBlock *)malloc(sizeof(LFArenaBlock) + cap);",
                "        b->next = arena->head;",
                "        b->used = 0;",
                "        b->cap = cap;",
                "        arena->head = b;",
                "    }",
                "    void *ptr = b->data + b->used;",
                "    b->used += aligned;",
                "    return memset(ptr, 0, aligned);",
                "}",
                "static inline LFArenaMark lf_arena_mark(const LFArena * restrict arena) {",
                "    LFArenaMark m = { arena ? arena->head : NULL, (arena && arena->head) ? arena->head->used : 0 };",
                "    return m;",
                "}",
                "static inline void lf_arena_rewind(LFArena * restrict arena, LFArenaMark mark) {",
                "    if (!arena) return;",
                "    while (arena->head && arena->head != mark.block) {",
                "        if (mark.block == NULL && arena->head->next == NULL) {",
                "            arena->head->used = 0;",
                "            return;",
                "        }",
                "        LFArenaBlock *next = arena->head->next;",
                "        free(arena->head);",
                "        arena->head = next;",
                "    }",
                "    if (arena->head) arena->head->used = mark.used;",
                "}",
                "static inline void lf_arena_free(LFArena * restrict arena) {",
                "    if (!arena) return;",
                "    LFArenaBlock *b = arena->head;",
                "    while (b) { LFArenaBlock *next = b->next; free(b); b = next; }",
                "    arena->head = NULL;",
                "}",
                "",
            ])
        if self.uses_text_concat:
            lines.extend([
                "static inline const char *lf_text_concat(LFArena * restrict arena, const char *a, const char *b) {",
                "    size_t la = strlen(a), lb = strlen(b);",
                "    char *buf = (char *)lf_arena_alloc(arena, la + lb + 1);",
                "    memcpy(buf, a, la);",
                "    memcpy(buf + la, b, lb + 1);",
                "    return buf;",
                "}",
                "static inline const char *lf_text_concat_char(LFArena * restrict arena, const char *a, char c) {",
                "    size_t la = strlen(a);",
                "    char *buf = (char *)lf_arena_alloc(arena, la + 2);",
                "    memcpy(buf, a, la);",
                "    buf[la] = c; buf[la + 1] = '\\0';",
                "    return buf;",
                "}",
                "static inline const char *lf_char_concat_text(LFArena * restrict arena, char c, const char *b) {",
                "    size_t lb = strlen(b);",
                "    char *buf = (char *)lf_arena_alloc(arena, lb + 2);",
                "    buf[0] = c;",
                "    memcpy(buf + 1, b, lb + 1);",
                "    return buf;",
                "}",
                "",
            ])
        lines.extend(self._emit_cpython_runtime())

        lines.extend(self._emit_concurrency_runtime())
        nodes: dict[str, tuple[str, object, list[str]]] = {}
        for rname, (deps, rlines) in record_defs.items():
            nodes[rname] = ("record", rlines, deps)
        for key, elem in self.arrays.items():
            nodes[key] = ("array", (key, elem), self._collect_deps(elem))
        for key, elem_types in self.tuples.items():
            deps = [d for t in elem_types for d in self._collect_deps(t)]
            nodes[key] = ("tuple", (key, elem_types), deps)
        for key, inner in self.options.items():
            nodes[key] = ("option", (key, inner), self._collect_deps(inner))
        for key, (ok_t, err_t) in self.results.items():
            deps = self._collect_deps(ok_t) + self._collect_deps(err_t)
            nodes[key] = ("result", (key, ok_t, err_t), deps)
        for key, (k_t, v_t) in self.maps.items():
            opt_key = self.ctype(Type("Option", (v_t,)))
            if opt_key not in nodes:
                nodes[opt_key] = ("option", (opt_key, self.options[opt_key]), self._collect_deps(self.options[opt_key]))
            deps = self._collect_deps(k_t) + self._collect_deps(v_t) + [opt_key]
            nodes[key] = ("map", (key, k_t, v_t), deps)
        for tag, elem in self.channels.items():
            nodes[f"LFChannel_{tag}"] = ("channel", (f"LFChannel_{tag}", tag, elem), self._collect_deps(elem))
        for tag, elem in self.mutexes.items():
            nodes[f"LFMutex_{tag}"] = ("mutex", (f"LFMutex_{tag}", tag, elem), self._collect_deps(elem))
        for tag, elem in self.atomics.items():
            nodes[f"LFAtomic_{tag}"] = ("atomic", (f"LFAtomic_{tag}", tag, elem), self._collect_deps(elem))
        for tag, elem in self.futures.items():
            nodes[f"LFFuture_{tag}"] = ("future", (f"LFFuture_{tag}", tag, elem), self._collect_deps(elem))
        for key, (tag, param_ts, ret_t) in self.fn_types.items():
            deps = [d for pt in param_ts for d in self._collect_deps(pt)] + (self._collect_deps(ret_t) if ret_t != UNIT else [])
            nodes[key] = ("fn", (key, tag, param_ts, ret_t), deps)

        ordered: list[tuple[str, object]] = []
        visited: set[str] = set()

        def visit(nkey: str) -> None:
            if nkey in visited or nkey not in nodes:
                return
            visited.add(nkey)
            kind, payload, deps = nodes[nkey]
            for dep in deps:
                visit(dep)
            ordered.append((kind, payload))

        for nkey in list(nodes):
            visit(nkey)

        for kind, payload in ordered:
            if kind == "record":
                lines.extend(payload)
            elif kind == "array":
                key, elem = payload
                c_elem = self._field_ctype(elem)
                tag = self._mangle(elem)
                lines.extend([
                    f"typedef struct {key} {{ int32_t len; {c_elem} *data; }} {key};",
                    f"static inline {key} lf_arr_alloc_{tag}(LFArena * restrict arena, int32_t len, {c_elem} const * restrict src) {{",
                    f"    {c_elem} *buf = len > 0 ? ({c_elem} *)lf_arena_alloc(arena, (size_t)len * sizeof({c_elem})) : NULL;",
                    f"    if (len > 0 && src) memcpy(buf, src, (size_t)len * sizeof({c_elem}));",
                    f"    return ({key}){{ .len = len, .data = buf }};",
                    "}",
                    f"static inline {c_elem} lf_arr_get_{tag}({key} a, int32_t idx) {{",
                    '    if (idx < 0 || idx >= a.len) { fprintf(stderr, "index out of bounds: %d\\n", (int)idx); exit(1); }',
                    "    return a.data[idx];",
                    "}",
                    f"static inline {c_elem} *lf_arr_at_{tag}({key} a, int32_t idx) {{",
                    '    if (idx < 0 || idx >= a.len) { fprintf(stderr, "index out of bounds: %d\\n", (int)idx); exit(1); }',
                    "    return &a.data[idx];",
                    "}",
                    f"static inline void lf_arr_set_{tag}({key} a, int32_t idx, {c_elem} val) {{",
                    '    if (idx < 0 || idx >= a.len) { fprintf(stderr, "index out of bounds: %d\\n", (int)idx); exit(1); }',
                    "    a.data[idx] = val;",
                    "}",
                    "",
                ])
            elif kind == "tuple":
                key, elem_types = payload
                flds = " ".join(f"{self._field_ctype(t)} _{i};" for i, t in enumerate(elem_types))
                lines.extend([f"typedef struct {key} {{ {flds} }} {key};", ""])
            elif kind == "option":
                key, inner = payload
                c_inner = self._field_ctype(inner)
                tag = self._mangle(inner)
                lines.extend([
                    f"typedef struct {key} {{ bool is_some; {c_inner} value; }} {key};",
                    f"static inline {key} lf_some_{tag}({c_inner} v) {{ return ({key}){{ .is_some = true, .value = v }}; }}",
                    f"static inline {key} lf_none_{tag}(void) {{ return ({key}){{ .is_some = false }}; }}",
                    f"static inline {c_inner} lf_unwrap_opt_{tag}({key} o) {{ if (!o.is_some) {{ fprintf(stderr, \"unwrap called on none\\n\"); exit(1); }} return o.value; }}",
                    "",
                ])
            elif kind == "result":
                key, ok_t, err_t = payload
                c_ok = self._field_ctype(ok_t)
                c_err = self._field_ctype(err_t)
                tag_ok = self._mangle(ok_t)
                tag_err = self._mangle(err_t)
                lines.extend([
                    f"typedef struct {key} {{ bool is_ok; {c_ok} ok; {c_err} err; }} {key};",
                    f"static inline {key} lf_ok_{tag_ok}_{tag_err}({c_ok} v) {{ return ({key}){{ .is_ok = true, .ok = v }}; }}",
                    f"static inline {key} lf_err_{tag_ok}_{tag_err}({c_err} e) {{ return ({key}){{ .is_ok = false, .err = e }}; }}",
                    f"static inline {c_ok} lf_unwrap_res_{tag_ok}_{tag_err}({key} r) {{ if (!r.is_ok) {{ fprintf(stderr, \"unwrap called on err\\n\"); exit(1); }} return r.ok; }}",
                    "",
                ])
            elif kind == "map":
                key, k_t, v_t = payload
                c_k = self._field_ctype(k_t)
                c_v = self._field_ctype(v_t)
                tag_k = self._mangle(k_t)
                tag_v = self._mangle(v_t)
                mtag = f"{tag_k}_{tag_v}"
                opt_type = f"LFOption_{tag_v}"
                resolved_k = self._resolve_type(k_t)
                eq_expr = "strcmp(a, b) == 0" if resolved_k == TEXT else "a == b"
                if resolved_k == TEXT:
                    hash_body = (
                        "uint32_t h = 2166136261u; "
                        "for (const unsigned char *p = (const unsigned char *)k; *p; ++p) { h ^= *p; h *= 16777619u; } "
                        "return h;"
                    )
                elif resolved_k == BYTES:
                    eq_expr = "lf_bytes_cmp(a, b) == 0"
                    hash_body = (
                        "uint32_t h = 2166136261u; const unsigned char *p = lf_bytes_data(&k); "
                        "for (int32_t i = 0; i < k.len; ++i) { h ^= p[i]; h *= 16777619u; } "
                        "return h;"
                    )
                elif resolved_k == FLOAT:
                    hash_body = (
                        "uint64_t bits = 0; memcpy(&bits, &k, sizeof(bits)); "
                        "return (uint32_t)((bits ^ (bits >> 32)) * 2654435761ULL);"
                    )
                else:
                    hash_body = (
                        "uint32_t h = (uint32_t)(uint64_t)k; "
                        "h ^= h >> 16; h *= 0x7feb352du; h ^= h >> 15; return h;"
                    )
                lines.extend([
                    f"typedef struct LFMapEntry_{mtag} {{ uint8_t occupied; uint32_t hash; {c_k} key; union {{ {c_v} value; {c_v} *cell; }}; }} LFMapEntry_{mtag};",
                    # Empty=0, inline=1, borrowed=2. Rehash copies a borrowed
                    # entry's cell pointer unchanged, keeping live references valid.
                    f"static inline {c_v} *lf_map_value_{mtag}(LFMapEntry_{mtag} *entry) {{",
                    "    return entry->occupied == 2 ? entry->cell : &entry->value;",
                    "}",
                    f"typedef struct LFMapState_{mtag} {{ int32_t len; int32_t cap; LFArena *arena; LFMapEntry_{mtag} *buckets; }} LFMapState_{mtag};",
                    f"typedef struct {key} {{ LFMapState_{mtag} *state; }} {key};",
                    f"static inline uint32_t lf_map_hash_{mtag}({c_k} k) {{ {hash_body} }}",
                    f"static inline bool lf_map_key_eq_{mtag}({c_k} a, {c_k} b) {{ return {eq_expr}; }}",
                    f"static inline void lf_map_rehash_{mtag}(LFMapState_{mtag} * restrict st, int32_t ncap) {{",
                    f"    LFMapEntry_{mtag} *nb = (LFMapEntry_{mtag} *)lf_arena_alloc(st->arena, (size_t)ncap * sizeof(LFMapEntry_{mtag}));",
                    "    uint32_t mask = (uint32_t)(ncap - 1);",
                    "    for (int32_t i = 0; i < st->cap; i++) {",
                    "        if (!st->buckets[i].occupied) continue;",
                    "        uint32_t idx = st->buckets[i].hash & mask;",
                    "        while (nb[idx].occupied) { idx = (idx + 1u) & mask; }",
                    "        nb[idx] = st->buckets[i];",
                    "    }",
                    "    if (!st->arena) free(st->buckets);",
                    "    st->buckets = nb;",
                    "    st->cap = ncap;",
                    "}",
                    f"static inline void lf_map_set_{mtag}(LFArena * restrict arena, {key} m, {c_k} k, {c_v} v) {{",
                    "    LFMapState_" + mtag + " *st = m.state;",
                    "    if (arena && !st->arena) st->arena = arena;",
                    "    if (st->cap == 0 || (st->len + 1) * 10 >= st->cap * 7) {",
                    "        lf_map_rehash_" + mtag + "(st, st->cap > 0 ? st->cap * 2 : 16);",
                    "    }",
                    f"    uint32_t h = lf_map_hash_{mtag}(k);",
                    "    uint32_t mask = (uint32_t)(st->cap - 1);",
                    "    uint32_t idx = h & mask;",
                    "    while (st->buckets[idx].occupied) {",
                    f"        if (st->buckets[idx].hash == h && lf_map_key_eq_{mtag}(st->buckets[idx].key, k)) {{ *lf_map_value_{mtag}(&st->buckets[idx]) = v; return; }}",
                    "        idx = (idx + 1u) & mask;",
                    "    }",
                    f"    st->buckets[idx] = (LFMapEntry_{mtag}){{ .occupied = 1, .hash = h, .key = k, .value = v }};",
                    "    st->len++;",
                    "}",
                    f"static inline {key} lf_map_alloc_{mtag}(LFArena * restrict arena, int32_t n, {c_k} const * restrict ks, {c_v} const * restrict vs) {{",
                    f"    LFMapState_{mtag} *st = (LFMapState_{mtag} *)lf_arena_alloc(arena, sizeof(LFMapState_{mtag}));",
                    "    st->arena = arena;",
                    "    int32_t init_cap = 16;",
                    "    while (init_cap * 7 <= n * 10) { init_cap *= 2; }",
                    f"    st->buckets = (LFMapEntry_{mtag} *)lf_arena_alloc(arena, (size_t)init_cap * sizeof(LFMapEntry_{mtag}));",
                    "    st->cap = init_cap;",
                    f"    {key} m = ({key}){{ .state = st }};",
                    "    for (int32_t i = 0; i < n; i++) { lf_map_set_" + mtag + "(arena, m, ks[i], vs[i]); }",
                    "    return m;",
                    "}",
                    f"static inline int32_t lf_map_find_{mtag}({key} m, {c_k} k) {{",
                    "    LFMapState_" + mtag + " *st = m.state;",
                    "    if (!st || st->cap == 0) return -1;",
                    f"    uint32_t h = lf_map_hash_{mtag}(k);",
                    "    uint32_t mask = (uint32_t)(st->cap - 1);",
                    "    uint32_t idx = h & mask;",
                    "    while (st->buckets[idx].occupied) {",
                    f"        if (st->buckets[idx].hash == h && lf_map_key_eq_{mtag}(st->buckets[idx].key, k)) return (int32_t)idx;",
                    "        idx = (idx + 1u) & mask;",
                    "    }",
                    "    return -1;",
                    "}",
                    f"static inline bool lf_map_contains_{mtag}({key} m, {c_k} k) {{ return lf_map_find_{mtag}(m, k) >= 0; }}",
                    f"static inline {opt_type} lf_map_get_{mtag}({key} m, {c_k} k) {{",
                    f"    int32_t idx = lf_map_find_{mtag}(m, k);",
                    f"    return idx >= 0 ? lf_some_{tag_v}(*lf_map_value_{mtag}(&m.state->buckets[idx])) : lf_none_{tag_v}();",
                    "}",
                    f"static inline {c_v} *lf_map_at_{mtag}({key} m, {c_k} k) {{",
                    f"    int32_t idx = lf_map_find_{mtag}(m, k);",
                    '    if (idx < 0) { fprintf(stderr, "map key not found\\n"); exit(1); }',
                    f"    LFMapEntry_{mtag} *entry = &m.state->buckets[idx];",
                    "    if (entry->occupied == 1) {",
                    f"        {c_v} *cell = lf_arena_alloc(m.state->arena, sizeof(*cell));",
                    "        *cell = entry->value;",
                    "        entry->cell = cell;",
                    "        entry->occupied = 2;",
                    "    }",
                    "    return entry->cell;",
                    "}",
                    f"static inline {c_v} lf_map_get_or_die_{mtag}({key} m, {c_k} k) {{",
                    f"    int32_t idx = lf_map_find_{mtag}(m, k);",
                    f"    if (idx >= 0) return *lf_map_value_{mtag}(&m.state->buckets[idx]);",
                    '    fprintf(stderr, "map key not found\\n"); exit(1);',
                    "}",
                    "",
                ])
            elif kind == "channel":
                key, tag, elem = payload
                c_elem = self._field_ctype(elem)
                fields = self._message_fields(elem)
                buffered = bool(fields)
                arena_param = ", LFArena *arena" if buffered else ""
                arena_arg = ", arena" if buffered else ""
                payload_field = " LFArenaBlock *payload;" if buffered else ""
                snapshot = []
                if elem == TEXT:
                    snapshot = [
                        "    slot->payload = v ? lf_message_copy(v, strlen(v) + 1u) : NULL;",
                        "    if (slot->payload) v = (const char *)slot->payload->data;",
                    ]
                elif elem == BYTES:
                    snapshot = [
                        "    slot->payload = v.len > LF_BYTES_INLINE ? lf_message_copy(v.storage.ptr, (size_t)v.len) : NULL;",
                        "    if (slot->payload) v.storage.ptr = slot->payload->data;",
                    ]
                elif fields:
                    snapshot = self._snapshot_fields(fields)
                lines.extend([
                    f"typedef struct LFChanSlot_{tag} {{ _Alignas(64) atomic_size_t seq; {c_elem} val;{payload_field} }} LFChanSlot_{tag};",
                    f"typedef struct LFChanImpl_{tag} {{",
                    "    LFResource resource;",
                    f"    LFChanSlot_{tag} *slots;",
                    "    size_t ring_cap;",
                    "    size_t ring_mask;",
                    "    size_t max_cap;",
                    "    int strict_cap;",
                    "    int rendezvous;",
                    "    _Alignas(64) atomic_size_t enq_pos;",
                    "    _Alignas(64) atomic_size_t deq_pos;",
                    "    _Alignas(64) atomic_size_t wait_send;",
                    "    _Alignas(64) atomic_size_t wait_recv;",
                    "    _Alignas(64) atomic_int closed;",
                    "    LFMutexBase mu;",
                    "    LFCondVar cv_recv;",
                    "    LFCondVar cv_send;",
                    "#ifdef LF_HAS_BLOCKING_SELECT",
                    "    LFSelectSource select_source;",
                    "#endif",
                    "    LFCoroWaiter *coro_recv_head, *coro_recv_tail;",
                    "    LFCoroWaiter *coro_send_head, *coro_send_tail;",
                    f"}} LFChanImpl_{tag};",
                    f"typedef LFChanImpl_{tag} *{key};",
                    f"static inline {key} lf_chan_scoped_{tag}(int32_t cap) {{",
                    "    if (cap < 0) { fprintf(stderr, \"negative channel capacity\\n\"); exit(1); }",
                    "    size_t req = cap ? (size_t)cap : 1u;",
                    "    size_t rcap = 2u;",
                    "    while (rcap < req) { rcap <<= 1; }",
                    f"    {key} ch = ({key})calloc(1, sizeof(LFChanImpl_{tag}));",
                    f"    ch->slots = (LFChanSlot_{tag} *)calloc(rcap, sizeof(LFChanSlot_{tag}));",
                    "    for (size_t i = 0; i < rcap; i++) { atomic_init(&ch->slots[i].seq, i); }",
                    "    ch->ring_cap = rcap;",
                    "    ch->ring_mask = rcap - 1u;",
                    "    ch->max_cap = req;",
                    "    ch->strict_cap = (req != rcap) ? 1 : 0;",
                    "    ch->rendezvous = cap == 0;",
                    "    atomic_init(&ch->enq_pos, 0);",
                    "    atomic_init(&ch->deq_pos, 0);",
                    "    atomic_init(&ch->wait_send, 0);",
                    "    atomic_init(&ch->wait_recv, 0);",
                    "    atomic_init(&ch->closed, 0);",
                    "#ifdef LF_HAS_BLOCKING_SELECT",
                    "    atomic_init(&ch->select_source.count, 0);",
                    "#endif",
                    "    lf_mutex_base_init(&ch->mu);",
                    "    lf_cond_init(&ch->cv_recv);",
                    "    lf_cond_init(&ch->cv_send);",
                    "    return ch;",
                    "}",
                    f"static inline int _lf_chan_push_raw_{tag}({key} ch, {c_elem} v, int *out_closed) {{",
                    "    *out_closed = 0;",
                    f"    LFChanSlot_{tag} *slot;",
                    "    size_t pos = atomic_load_explicit(&ch->enq_pos, memory_order_relaxed);",
                    "    for (;;) {",
                    "        if (atomic_load_explicit(&ch->closed, memory_order_acquire)) { *out_closed = 1; return 0; }",
                    "        if (ch->strict_cap) {",
                    "            size_t d = atomic_load_explicit(&ch->deq_pos, memory_order_acquire);",
                    "            if ((intptr_t)(pos - d) >= (intptr_t)ch->max_cap) return 0;",
                    "        }",
                    "        slot = &ch->slots[pos & ch->ring_mask];",
                    "        size_t seq = atomic_load_explicit(&slot->seq, memory_order_acquire);",
                    "        intptr_t dif = (intptr_t)seq - (intptr_t)pos;",
                    "        if (dif == 0) {",
                    "            if (atomic_compare_exchange_weak_explicit(&ch->enq_pos, &pos, pos + 1u, memory_order_relaxed, memory_order_relaxed)) break;",
                    "        } else if (dif < 0) {",
                    "            return 0;",
                    "        } else {",
                    "            pos = atomic_load_explicit(&ch->enq_pos, memory_order_relaxed);",
                    "        }",
                    "    }",
                    *snapshot,
                    "    slot->val = v;",
                    "    LF_CHANNEL_TRACE(send);",
                    "    atomic_store_explicit(&slot->seq, pos + 1u, memory_order_release);",
                    "    atomic_thread_fence(memory_order_seq_cst);",
                    "#ifdef LF_HAS_BLOCKING_SELECT",
                    "    lf_select_notify(&ch->select_source);",
                    "#endif",
                    "    return 1;",
                    "}",
                    f"static inline int _lf_chan_pop_raw_{tag}({key} ch, {c_elem} *out{arena_param}) {{",
                    "    if (ch->rendezvous && atomic_load_explicit(&ch->closed, memory_order_acquire)) return 0;",
                    f"    LFChanSlot_{tag} *slot;",
                    "    size_t pos = atomic_load_explicit(&ch->deq_pos, memory_order_relaxed);",
                    "    for (;;) {",
                    "        slot = &ch->slots[pos & ch->ring_mask];",
                    "        size_t seq = atomic_load_explicit(&slot->seq, memory_order_acquire);",
                    "        intptr_t dif = (intptr_t)seq - (intptr_t)(pos + 1u);",
                    "        if (dif == 0) {",
                    "            if (atomic_compare_exchange_weak_explicit(&ch->deq_pos, &pos, pos + 1u, memory_order_relaxed, memory_order_relaxed)) break;",
                    "        } else if (dif < 0) {",
                    "            return 0;",
                    "        } else {",
                    "            pos = atomic_load_explicit(&ch->deq_pos, memory_order_relaxed);",
                    "        }",
                    "    }",
                    "    *out = slot->val;",
                    "    LF_CHANNEL_TRACE(recv);",
                    *(["    lf_message_take(arena, slot->payload); slot->payload = NULL;"] if buffered else []),
                    "    atomic_store_explicit(&slot->seq, pos + ch->ring_mask + 1u, memory_order_release);",
                    "    atomic_thread_fence(memory_order_seq_cst);",
                    "    return 1;",
                    "}",
                    f"static inline void _lf_chan_wake_recv_locked_{tag}({key} ch) {{",
                    "    if (ch->coro_recv_head) {",
                    "        LFCoroWaiter *w = ch->coro_recv_head;",
                    "        ch->coro_recv_head = w->next;",
                    "        if (!ch->coro_recv_head) ch->coro_recv_tail = NULL;",
                    "        w->next = NULL;",
                    "        atomic_fetch_sub_explicit(&ch->wait_recv, 1u, memory_order_seq_cst);",
                    "        _lf_rt_requeue_coro(w->poll, w->frame);",
                    "    }",
                    "    lf_cond_broadcast(&ch->cv_recv);",
                    "}",
                    f"static inline void _lf_chan_wake_send_locked_{tag}({key} ch) {{",
                    "    if (ch->coro_send_head) {",
                    "        LFCoroWaiter *w = ch->coro_send_head;",
                    "        ch->coro_send_head = w->next;",
                    "        if (!ch->coro_send_head) ch->coro_send_tail = NULL;",
                    "        w->next = NULL;",
                    "        atomic_fetch_sub_explicit(&ch->wait_send, 1u, memory_order_seq_cst);",
                    "        _lf_rt_requeue_coro(w->poll, w->frame);",
                    "    }",
                    "    lf_cond_broadcast(&ch->cv_send);",
                    "}",
                    # Serialize unbuffered offers with receive/close. A sender
                    # completes only when its own slot has been taken.
                    f"static inline void _lf_chan_offer_{tag}({key} ch, {c_elem} v) {{",
                    "    int closed = 0;",
                    "    lf_mutex_base_lock(&ch->mu);",
                    "    atomic_fetch_add_explicit(&ch->wait_send, 1u, memory_order_seq_cst);",
                    f"    while (!_lf_chan_push_raw_{tag}(ch, v, &closed) && !closed) {{",
                    "        _lf_rt_enter_block(); lf_cond_wait(&ch->cv_send, &ch->mu); _lf_rt_exit_block();",
                    "    }",
                    "    if (!closed) {",
                    "        size_t before = atomic_load_explicit(&ch->deq_pos, memory_order_acquire);",
                    f"        _lf_chan_wake_recv_locked_{tag}(ch);",
                    "        while (before == atomic_load_explicit(&ch->deq_pos, memory_order_acquire)) {",
                    "            if (atomic_load_explicit(&ch->closed, memory_order_acquire)) { closed = 1; break; }",
                    "            _lf_rt_enter_block(); lf_cond_wait(&ch->cv_send, &ch->mu); _lf_rt_exit_block();",
                    "        }",
                    "    }",
                    "    atomic_fetch_sub_explicit(&ch->wait_send, 1u, memory_order_seq_cst);",
                    "    lf_mutex_base_unlock(&ch->mu);",
                    "    if (closed) { fprintf(stderr, \"send on closed channel\\n\"); exit(1); }",
                    "}",
                    f"static inline int lf_chan_try_send_{tag}({key} ch, {c_elem} v) {{",
                    "    if (ch->rendezvous) return 0;",
                    "    int closed = 0;",
                    f"    if (_lf_chan_push_raw_{tag}(ch, v, &closed)) {{",
                    "        if (atomic_load_explicit(&ch->wait_recv, memory_order_seq_cst) > 0u) {",
                    "            lf_mutex_base_lock(&ch->mu);",
                    f"            _lf_chan_wake_recv_locked_{tag}(ch);",
                    "            lf_mutex_base_unlock(&ch->mu);",
                    "        }",
                    "        return 1;",
                    "    }",
                    "    if (closed) { fprintf(stderr, \"send on closed channel\\n\"); exit(1); }",
                    "    return 0;",
                    "}",
                    *([
                        "#if !defined(LF_DISABLE_STAGE_BATCH)",
                        f"static inline int lf_chan_try_recv_batch_{tag}({key} ch, int32_t *values, size_t count) {{",
                        "    if (ch->rendezvous) return 0;",
                        "    if (count > ch->max_cap) return 0;",
                        "    size_t pos = atomic_load_explicit(&ch->deq_pos, memory_order_relaxed);",
                        "    for (size_t i = 0; i < count; ++i) {",
                        f"        LFChanSlot_{tag} *slot = &ch->slots[(pos + i) & ch->ring_mask];",
                        "        if (atomic_load_explicit(&slot->seq, memory_order_acquire) != pos + i + 1u) return 0;",
                        "    }",
                        "    if (!atomic_compare_exchange_strong_explicit(&ch->deq_pos, &pos, pos + count,",
                        "                                                  memory_order_relaxed, memory_order_relaxed)) return 0;",
                        "    for (size_t i = 0; i < count; ++i) {",
                        f"        LFChanSlot_{tag} *slot = &ch->slots[(pos + i) & ch->ring_mask];",
                        "        values[i] = slot->val;",
                        "        LF_CHANNEL_TRACE(recv);",
                        "        atomic_store_explicit(&slot->seq, pos + i + ch->ring_mask + 1u, memory_order_release);",
                        "    }",
                        "    atomic_thread_fence(memory_order_seq_cst);",
                        "    if (atomic_load_explicit(&ch->wait_send, memory_order_seq_cst)) {",
                        "        lf_mutex_base_lock(&ch->mu);",
                        "        for (size_t i = 0; i < count; ++i) {",
                        f"            _lf_chan_wake_send_locked_{tag}(ch);",
                        "            if (!ch->coro_send_head) break;",
                        "        }",
                        "        lf_mutex_base_unlock(&ch->mu);",
                        "    }",
                        "    return 1;",
                        "}",
                        f"static inline int lf_chan_try_send_batch_{tag}({key} ch, const {c_elem} *values, size_t count) {{",
                        "    if (ch->rendezvous) return 0;",
                        "    size_t pos = atomic_load_explicit(&ch->enq_pos, memory_order_relaxed);",
                        "    if (atomic_load_explicit(&ch->closed, memory_order_acquire)) return 0;",
                        "    if (count > ch->ring_mask + 1u) return 0;",
                        "    if (ch->strict_cap) {",
                        "        size_t read = atomic_load_explicit(&ch->deq_pos, memory_order_acquire);",
                        "        if (count > ch->max_cap || pos - read > ch->max_cap - count) return 0;",
                        "    }",
                        "    for (size_t i = 0; i < count; ++i) {",
                        f"        LFChanSlot_{tag} *slot = &ch->slots[(pos + i) & ch->ring_mask];",
                        "        if (atomic_load_explicit(&slot->seq, memory_order_acquire) != pos + i) return 0;",
                        "    }",
                        "    if (!atomic_compare_exchange_strong_explicit(&ch->enq_pos, &pos, pos + count,",
                        "                                                  memory_order_relaxed, memory_order_relaxed)) return 0;",
                        "    for (size_t i = 0; i < count; ++i) {",
                        f"        LFChanSlot_{tag} *slot = &ch->slots[(pos + i) & ch->ring_mask];",
                        "        slot->val = values[i];",
                        "        LF_CHANNEL_TRACE(send);",
                        "        atomic_store_explicit(&slot->seq, pos + i + 1u, memory_order_release);",
                        "    }",
                        "    atomic_thread_fence(memory_order_seq_cst);",
                        "#ifdef LF_HAS_BLOCKING_SELECT",
                        "    lf_select_notify(&ch->select_source);",
                        "#endif",
                        "    if (atomic_load_explicit(&ch->wait_recv, memory_order_seq_cst)) {",
                        "        lf_mutex_base_lock(&ch->mu);",
                        "        for (size_t i = 0; i < count; ++i) {",
                        f"            _lf_chan_wake_recv_locked_{tag}(ch);",
                        "            if (!ch->coro_recv_head) break;",
                        "        }",
                        "        lf_mutex_base_unlock(&ch->mu);",
                        "    }",
                        "    return 1;",
                        "}",
                        "#endif",
                    ] if elem == INT else []),
                    f"static inline int lf_chan_park_send_{tag}({key} ch, LFCoroWaiter *w, LFCoroPollFn poll, void *frame, {c_elem} v, int retries) {{",
                    f"    if (ch->rendezvous) {{ _lf_chan_offer_{tag}(ch, v); return 0; }}",
                    "    for (int i = 0; i < retries; ++i) {",
                    "        lf_stage_pause();",
                    f"        if (lf_chan_try_send_{tag}(ch, v)) return 0;",
                    "    }",
                    "    int closed = 0;",
                    "    lf_mutex_base_lock(&ch->mu);",
                    "    atomic_fetch_add_explicit(&ch->wait_send, 1u, memory_order_seq_cst);",
                    f"    if (_lf_chan_push_raw_{tag}(ch, v, &closed)) {{",
                    f"        if (atomic_load_explicit(&ch->wait_recv, memory_order_seq_cst) > 0u) _lf_chan_wake_recv_locked_{tag}(ch);",
                    "        atomic_fetch_sub_explicit(&ch->wait_send, 1u, memory_order_seq_cst);",
                    "        lf_mutex_base_unlock(&ch->mu);",
                    "        return 0;",
                    "    }",
                    "    if (closed) {",
                    "        atomic_fetch_sub_explicit(&ch->wait_send, 1u, memory_order_seq_cst);",
                    "        lf_mutex_base_unlock(&ch->mu);",
                    "        fprintf(stderr, \"send on closed channel\\n\"); exit(1);",
                    "    }",
                    "    w->poll = poll; w->frame = frame; w->next = NULL;",
                    "    if (ch->coro_send_tail) ch->coro_send_tail->next = w;",
                    "    else ch->coro_send_head = w;",
                    "    ch->coro_send_tail = w;",
                    "    LF_CHANNEL_TRACE(park_send);",
                    "    lf_mutex_base_unlock(&ch->mu);",
                    "    return 1;",
                    "}",
                    f"static inline void lf_chan_send_{tag}({key} ch, {c_elem} v) {{",
                    f"    if (ch->rendezvous) {{ _lf_chan_offer_{tag}(ch, v); return; }}",
                    "    int closed = 0;",
                    f"    if (_lf_chan_push_raw_{tag}(ch, v, &closed)) {{",
                    "        if (atomic_load_explicit(&ch->wait_recv, memory_order_seq_cst) > 0u) {",
                    "            lf_mutex_base_lock(&ch->mu);",
                    f"            _lf_chan_wake_recv_locked_{tag}(ch);",
                    "            lf_mutex_base_unlock(&ch->mu);",
                    "        }",
                    "        return;",
                    "    }",
                    "    if (closed) { fprintf(stderr, \"send on closed channel\\n\"); exit(1); }",
                    "    lf_mutex_base_lock(&ch->mu);",
                    "    atomic_fetch_add_explicit(&ch->wait_send, 1u, memory_order_seq_cst);",
                    "    for (;;) {",
                    f"        if (_lf_chan_push_raw_{tag}(ch, v, &closed)) {{",
                    f"            if (atomic_load_explicit(&ch->wait_recv, memory_order_seq_cst) > 0u) _lf_chan_wake_recv_locked_{tag}(ch);",
                    "            break;",
                    "        }",
                    "        if (closed) {",
                    "            atomic_fetch_sub_explicit(&ch->wait_send, 1u, memory_order_seq_cst);",
                    "            lf_mutex_base_unlock(&ch->mu);",
                    "            fprintf(stderr, \"send on closed channel\\n\"); exit(1);",
                    "        }",
                    "        _lf_rt_enter_block();",
                    "        lf_cond_wait(&ch->cv_send, &ch->mu);",
                    "        _lf_rt_exit_block();",
                    "    }",
                    "    atomic_fetch_sub_explicit(&ch->wait_send, 1u, memory_order_seq_cst);",
                    "    lf_mutex_base_unlock(&ch->mu);",
                    "}",
                    f"static inline int lf_chan_try_recv_{tag}({key} ch, {c_elem} *out{arena_param}) {{",
                    "    if (ch->rendezvous) {",
                    "        lf_mutex_base_lock(&ch->mu);",
                    f"        int ok = _lf_chan_pop_raw_{tag}(ch, out{arena_arg});",
                    f"        if (ok) _lf_chan_wake_send_locked_{tag}(ch);",
                    "        lf_mutex_base_unlock(&ch->mu);",
                    "        return ok;",
                    "    }",
                    f"    if (_lf_chan_pop_raw_{tag}(ch, out{arena_arg})) {{",
                    "        if (atomic_load_explicit(&ch->wait_send, memory_order_seq_cst) > 0u) {",
                    "            lf_mutex_base_lock(&ch->mu);",
                    f"            _lf_chan_wake_send_locked_{tag}(ch);",
                    "            lf_mutex_base_unlock(&ch->mu);",
                    "        }",
                    "        return 1;",
                    "    }",
                    "    return 0;",
                    "}",
                    f"static inline int lf_chan_park_recv_{tag}({key} ch, LFCoroWaiter *w, LFCoroPollFn poll, void *frame, {c_elem} *out, int *got_ptr, int retries{arena_param}) {{",
                    "    for (int i = 0; i < retries; ++i) {",
                    "        lf_stage_pause();",
                    f"        if (lf_chan_try_recv_{tag}(ch, out{arena_arg})) {{",
                    "            *got_ptr = 1;",
                    "            return 0;",
                    "        }",
                    "        if (atomic_load_explicit(&ch->closed, memory_order_acquire)) break;",
                    "    }",
                    "    lf_mutex_base_lock(&ch->mu);",
                    "    atomic_fetch_add_explicit(&ch->wait_recv, 1u, memory_order_seq_cst);",
                    f"    if (_lf_chan_pop_raw_{tag}(ch, out{arena_arg})) {{",
                    f"        if (atomic_load_explicit(&ch->wait_send, memory_order_seq_cst) > 0u) _lf_chan_wake_send_locked_{tag}(ch);",
                    "        atomic_fetch_sub_explicit(&ch->wait_recv, 1u, memory_order_seq_cst);",
                    "        lf_mutex_base_unlock(&ch->mu);",
                    "        *got_ptr = 1; return 0;",
                    "    }",
                    "    if (atomic_load_explicit(&ch->closed, memory_order_acquire)) {",
                    f"        if (_lf_chan_pop_raw_{tag}(ch, out{arena_arg})) {{",
                    f"            if (atomic_load_explicit(&ch->wait_send, memory_order_seq_cst) > 0u) _lf_chan_wake_send_locked_{tag}(ch);",
                    "        } else {",
                    f"            *out = ({c_elem}){{0}};",
                    "        }",
                    "        atomic_fetch_sub_explicit(&ch->wait_recv, 1u, memory_order_seq_cst);",
                    "        lf_mutex_base_unlock(&ch->mu);",
                    "        *got_ptr = 1; return 0;",
                    "    }",
                    "    w->poll = poll; w->frame = frame; w->next = NULL;",
                    "    if (ch->coro_recv_tail) ch->coro_recv_tail->next = w;",
                    "    else ch->coro_recv_head = w;",
                    "    ch->coro_recv_tail = w;",
                    "    LF_CHANNEL_TRACE(park_recv);",
                    "    lf_mutex_base_unlock(&ch->mu);",
                    "    *got_ptr = 0; return 1;",
                    "}",
                    f"static inline {c_elem} lf_chan_recv_{tag}({key} ch{arena_param}) {{",
                    f"    {c_elem} out = {{0}};",
                    f"    if (lf_chan_try_recv_{tag}(ch, &out{arena_arg})) return out;",
                    "    lf_mutex_base_lock(&ch->mu);",
                    "    atomic_fetch_add_explicit(&ch->wait_recv, 1u, memory_order_seq_cst);",
                    "    for (;;) {",
                    f"        if (_lf_chan_pop_raw_{tag}(ch, &out{arena_arg})) {{",
                    f"            if (atomic_load_explicit(&ch->wait_send, memory_order_seq_cst) > 0u) _lf_chan_wake_send_locked_{tag}(ch);",
                    "            break;",
                    "        }",
                    "        if (atomic_load_explicit(&ch->closed, memory_order_acquire)) {",
                    f"            if (_lf_chan_pop_raw_{tag}(ch, &out{arena_arg})) {{",
                    f"                if (atomic_load_explicit(&ch->wait_send, memory_order_seq_cst) > 0u) _lf_chan_wake_send_locked_{tag}(ch);",
                    "                break;",
                    "            }",
                    f"            out = ({c_elem}){{0}};",
                    "            break;",
                    "        }",
                    "        _lf_rt_enter_block();",
                    "        lf_cond_wait(&ch->cv_recv, &ch->mu);",
                    "        _lf_rt_exit_block();",
                    "    }",
                    "    atomic_fetch_sub_explicit(&ch->wait_recv, 1u, memory_order_seq_cst);",
                    "    lf_mutex_base_unlock(&ch->mu);",
                    "    return out;",
                    "}",
                    f"static inline void lf_chan_close_{tag}({key} ch) {{",
                    "    lf_mutex_base_lock(&ch->mu);",
                    "    atomic_store_explicit(&ch->closed, 1, memory_order_release);",
                    "    while (ch->coro_recv_head) {",
                    "        LFCoroWaiter *w = ch->coro_recv_head; ch->coro_recv_head = w->next; w->next = NULL;",
                    "        atomic_fetch_sub_explicit(&ch->wait_recv, 1u, memory_order_seq_cst);",
                    "        _lf_rt_requeue_coro(w->poll, w->frame);",
                    "    }",
                    "    ch->coro_recv_tail = NULL;",
                    "    while (ch->coro_send_head) {",
                    "        LFCoroWaiter *w = ch->coro_send_head; ch->coro_send_head = w->next; w->next = NULL;",
                    "        atomic_fetch_sub_explicit(&ch->wait_send, 1u, memory_order_seq_cst);",
                    "        _lf_rt_requeue_coro(w->poll, w->frame);",
                    "    }",
                    "    ch->coro_send_tail = NULL;",
                    "    lf_cond_broadcast(&ch->cv_recv);",
                    "    lf_cond_broadcast(&ch->cv_send);",
                    "    lf_mutex_base_unlock(&ch->mu);",
                    "}",
                    f"static inline void lf_chan_destroy_{tag}({key} ch) {{",
                    "    if (!ch) return;",
                    "#ifdef _WIN32",
                    "    DeleteCriticalSection(&ch->mu);",
                    "#else",
                    "    pthread_mutex_destroy(&ch->mu);",
                    "    pthread_cond_destroy(&ch->cv_recv);",
                    "    pthread_cond_destroy(&ch->cv_send);",
                    "#endif",
                    *(["    for (size_t i = 0; i < ch->ring_cap; i++) free(ch->slots[i].payload);"] if buffered else []),
                    "    free(ch->slots);",
                    "    free(ch);",
                    "}",
                    f"static void lf_chan_drop_{tag}(void *p) {{ lf_chan_destroy_{tag}(({key})p); }}",
                    f"static inline {key} lf_chan_new_{tag}(int32_t cap) {{",
                    f"    {key} ch = lf_chan_scoped_{tag}(cap);",
                    f"    lf_register_resource(&ch->resource, lf_chan_drop_{tag}, ch);",
                    "    return ch;",
                    "}",
                    "",
                ])
            elif kind == "mutex":
                key, tag, elem = payload
                c_elem = self._field_ctype(elem)
                lines.extend([
                    f"typedef struct LFMutexImpl_{tag} {{ LFRecMutexBase lock; {c_elem} value; }} LFMutexImpl_{tag};",
                    f"typedef LFMutexImpl_{tag} *{key};",
                    f"static inline {key} lf_mutex_new_{tag}({c_elem} init) {{ {key} m = ({key})calloc(1, sizeof(LFMutexImpl_{tag})); lf_rec_mutex_init(&m->lock); m->value = init; return m; }}",
                    f"static inline void lf_mutex_lock_{tag}({key} m) {{ _lf_rt_enter_block(); lf_mutex_base_lock(&m->lock); _lf_rt_exit_block(); }}",
                    f"static inline void lf_mutex_unlock_{tag}({key} m) {{ lf_mutex_base_unlock(&m->lock); }}",
                    f"static inline {c_elem} lf_mutex_get_{tag}({key} m) {{ lf_mutex_base_lock(&m->lock); {c_elem} v = m->value; lf_mutex_base_unlock(&m->lock); return v; }}",
                    f"static inline void lf_mutex_set_{tag}({key} m, {c_elem} v) {{ lf_mutex_base_lock(&m->lock); m->value = v; lf_mutex_base_unlock(&m->lock); }}",
                    "",
                ])
            elif kind == "atomic":
                key, tag, elem = payload
                c_elem = self._field_ctype(elem)
                lines.extend([
                    f"typedef {c_elem} LFAtomVal_{tag};",
                    f"typedef struct LFAtomicImpl_{tag} {{ _Alignas(64) _Atomic(LFAtomVal_{tag}) val; }} LFAtomicImpl_{tag};",
                    f"typedef LFAtomicImpl_{tag} *{key};",
                    f"static inline {key} lf_atomic_new_{tag}({c_elem} init) {{ {key} a = ({key})calloc(1, sizeof(LFAtomicImpl_{tag})); atomic_init(&a->val, init); return a; }}",
                    f"static inline {c_elem} lf_atomic_load_{tag}({key} a) {{ return atomic_load_explicit(&a->val, memory_order_seq_cst); }}",
                    f"static inline void lf_atomic_store_{tag}({key} a, {c_elem} v) {{ atomic_store_explicit(&a->val, v, memory_order_seq_cst); }}",
                ])
                if self._resolve_type(elem).name in {"Int32", "UInt8", "UInt16", "UInt32", "UInt64", "Int8", "Int16", "Int64"}:
                    lines.append(
                        f"static inline {c_elem} lf_atomic_add_{tag}({key} a, {c_elem} delta) {{ return atomic_fetch_add_explicit(&a->val, delta, memory_order_seq_cst); }}"
                    )
                lines.append("")
            elif kind == "future":
                key, tag, elem = payload
                c_field = self._field_ctype(elem)
                lines.extend([
                    f"typedef struct LFFutureImpl_{tag} {{ LFMutexBase mu; LFCondVar cv; int done; {c_field} value; LFCoroWaiter *coro_waiters; }} LFFutureImpl_{tag};",
                    f"typedef LFFutureImpl_{tag} *{key};",
                    f"static inline {key} lf_future_new_{tag}(void) {{ {key} f = ({key})calloc(1, sizeof(LFFutureImpl_{tag})); lf_mutex_base_init(&f->mu); lf_cond_init(&f->cv); return f; }}",
                    f"static inline void lf_future_complete_{tag}({key} f, {c_field} v) {{",
                    "    lf_mutex_base_lock(&f->mu);",
                    "    LFCoroWaiter *cw = NULL;",
                    "    if (!f->done) { f->value = v; f->done = 1; cw = f->coro_waiters; f->coro_waiters = NULL; lf_cond_broadcast(&f->cv); }",
                    "    lf_mutex_base_unlock(&f->mu);",
                    "    while (cw) { LFCoroWaiter *nxt = cw->next; cw->next = NULL; _lf_rt_requeue_coro(cw->poll, cw->frame); cw = nxt; }",
                    "}",
                    f"static inline int lf_future_park_{tag}({key} f, LFCoroWaiter *w, LFCoroPollFn poll, void *frame, {c_field} *out) {{",
                    "    lf_mutex_base_lock(&f->mu);",
                    "    if (f->done) { *out = f->value; lf_mutex_base_unlock(&f->mu); return 0; }",
                    "    w->poll = poll; w->frame = frame; w->next = f->coro_waiters; f->coro_waiters = w;",
                    "    lf_mutex_base_unlock(&f->mu);",
                    "    return 1;",
                    "}",
                ])
                if self._resolve_type(elem) == UNIT:
                    lines.append(
                        f"static inline void lf_future_await_{tag}({key} f) {{ lf_mutex_base_lock(&f->mu); while (!f->done) {{ _lf_rt_enter_block(); lf_cond_wait(&f->cv, &f->mu); _lf_rt_exit_block(); }} lf_mutex_base_unlock(&f->mu); }}"
                    )
                else:
                    lines.append(
                        f"static inline {c_field} lf_future_await_{tag}({key} f) {{ lf_mutex_base_lock(&f->mu); while (!f->done) {{ _lf_rt_enter_block(); lf_cond_wait(&f->cv, &f->mu); _lf_rt_exit_block(); }} {c_field} v = f->value; lf_mutex_base_unlock(&f->mu); return v; }}"
                    )
                lines.append("")
            elif kind == "fn":
                key, tag, param_ts, ret_t = payload
                c_ret = self.ctype(ret_t)
                fn_params = ", ".join(["void *"] + [self.ctype(pt) for pt in param_ts])
                lines.extend([
                    f"typedef struct {key} {{ void *env; {c_ret} (*call)({fn_params}); }} {key};",
                    "",
                ])
        for tag, elem in self.channels.items():
            opt_t = f"LFOption_{tag}"
            arena_param = ", LFArena *arena" if self._message_fields(elem) else ""
            arena_arg = ", arena" if self._message_fields(elem) else ""
            c_elem = self._field_ctype(elem)
            lines.extend([
                f"static inline {opt_t} lf_chan_select_one_{tag}(LFChannel_{tag} ch{arena_param}) {{",
                f"    {c_elem} v = {{0}};",
                f"    if (lf_chan_try_recv_{tag}(ch, &v{arena_arg})) return lf_some_{tag}(v);",
                f"    return lf_none_{tag}();",
                "}",
                f"static inline void lf_chan_cancel_coro_{tag}(LFCancelCoroWaiter *w) {{",
                f"    LFChannel_{tag} ch = (LFChannel_{tag})w->channel;",
                "    lf_mutex_base_lock(&ch->mu);",
                "    LFCoroWaiter *previous = NULL;",
                "    LFCoroWaiter *entry = ch->coro_recv_head;",
                "    while (entry && entry != &w->recv_waiter) {",
                "        previous = entry;",
                "        entry = entry->next;",
                "    }",
                "    if (entry) {",
                "        if (previous) previous->next = entry->next;",
                "        else ch->coro_recv_head = entry->next;",
                "        if (entry == ch->coro_recv_tail) ch->coro_recv_tail = previous;",
                "        entry->next = NULL;",
                "        atomic_fetch_sub_explicit(&ch->wait_recv, 1u, memory_order_seq_cst);",
                "        _lf_rt_requeue_coro(entry->poll, entry->frame);",
                "    }",
                "    lf_mutex_base_unlock(&ch->mu);",
                "}",
                f"static inline int lf_chan_park_recv_cancel_{tag}(LFChannel_{tag} ch, LFCancelToken tok, LFCancelCoroWaiter *w, LFCoroPollFn poll, void *frame, {opt_t} *result{arena_param}) {{",
                "    lf_cancel_coro_unregister(w);",
                f"    {c_elem} out = {{0}};",
                f"    if (lf_chan_try_recv_{tag}(ch, &out{arena_arg})) {{",
                f"        *result = lf_some_{tag}(out);",
                "        return 0;",
                "    }",
                "    /* Register under token then channel lock. Channel wake only takes the channel lock. */",
                "    lf_mutex_base_lock(&tok->mu);",
                "    lf_mutex_base_lock(&ch->mu);",
                "    atomic_fetch_add_explicit(&ch->wait_recv, 1u, memory_order_seq_cst);",
                "    int cancelled = lf_is_cancelled(tok);",
                "    int closed = atomic_load_explicit(&ch->closed, memory_order_acquire);",
                f"    int got = _lf_chan_pop_raw_{tag}(ch, &out{arena_arg});",
                "    if (got || cancelled || closed) {",
                f"        if (got && atomic_load_explicit(&ch->wait_send, memory_order_seq_cst)) _lf_chan_wake_send_locked_{tag}(ch);",
                "        atomic_fetch_sub_explicit(&ch->wait_recv, 1u, memory_order_seq_cst);",
                "        lf_mutex_base_unlock(&ch->mu);",
                "        lf_mutex_base_unlock(&tok->mu);",
                f"        *result = got ? lf_some_{tag}(out) : lf_none_{tag}();",
                "        return 0;",
                "    }",
                "    w->recv_waiter = (LFCoroWaiter){poll, frame, NULL};",
                f"    w->wake = lf_chan_cancel_coro_{tag};",
                "    w->channel = ch;",
                "    w->token = tok;",
                "    w->next = tok->coro_waiters;",
                "    w->link = &tok->coro_waiters;",
                "    if (w->next) w->next->link = &w->next;",
                "    tok->coro_waiters = w;",
                "    if (ch->coro_recv_tail) ch->coro_recv_tail->next = &w->recv_waiter;",
                "    else ch->coro_recv_head = &w->recv_waiter;",
                "    ch->coro_recv_tail = &w->recv_waiter;",
                "    LF_CHANNEL_TRACE(park_recv);",
                "    lf_mutex_base_unlock(&ch->mu);",
                "    lf_mutex_base_unlock(&tok->mu);",
                "    return 1;",
                "}",
                f"static inline {opt_t} lf_chan_recv_cancel_{tag}(LFChannel_{tag} ch, LFCancelToken tok{arena_param}) {{",
                f"    {c_elem} out = {{0}};",
                f"    if (lf_chan_try_recv_{tag}(ch, &out{arena_arg})) return lf_some_{tag}(out);",
                f"    if (atomic_load_explicit(&tok->cancelled, memory_order_acquire) != 0) return lf_none_{tag}();",
                "    LFCancelWaiter w = { &ch->mu, &ch->cv_recv, NULL };",
                "    lf_mutex_base_lock(&tok->mu);",
                "    if (atomic_load_explicit(&tok->cancelled, memory_order_acquire) != 0) {",
                "        lf_mutex_base_unlock(&tok->mu);",
                f"        if (lf_chan_try_recv_{tag}(ch, &out{arena_arg})) return lf_some_{tag}(out);",
                f"        return lf_none_{tag}();",
                "    }",
                "    w.next = tok->waiters;",
                "    tok->waiters = &w;",
                "    lf_mutex_base_unlock(&tok->mu);",
                "    int got = 0;",
                "    lf_mutex_base_lock(&ch->mu);",
                "    atomic_fetch_add_explicit(&ch->wait_recv, 1u, memory_order_seq_cst);",
                "    for (;;) {",
                f"        if (_lf_chan_pop_raw_{tag}(ch, &out{arena_arg})) {{",
                f"            if (atomic_load_explicit(&ch->wait_send, memory_order_seq_cst) > 0u) _lf_chan_wake_send_locked_{tag}(ch);",
                "            got = 1;",
                "            break;",
                "        }",
                "        if (atomic_load_explicit(&tok->cancelled, memory_order_acquire) != 0) break;",
                "        if (atomic_load_explicit(&ch->closed, memory_order_acquire)) {",
                f"            if (_lf_chan_pop_raw_{tag}(ch, &out{arena_arg})) {{",
                f"                if (atomic_load_explicit(&ch->wait_send, memory_order_seq_cst) > 0u) _lf_chan_wake_send_locked_{tag}(ch);",
                "                got = 1;",
                "            }",
                "            break;",
                "        }",
                "        _lf_rt_enter_block();",
                "        lf_cond_wait(&ch->cv_recv, &ch->mu);",
                "        _lf_rt_exit_block();",
                "    }",
                "    atomic_fetch_sub_explicit(&ch->wait_recv, 1u, memory_order_seq_cst);",
                "    lf_mutex_base_unlock(&ch->mu);",
                "    lf_mutex_base_lock(&tok->mu);",
                "    LFCancelWaiter **pp = &tok->waiters;",
                "    while (*pp) {",
                "        if (*pp == &w) { *pp = w.next; break; }",
                "        pp = &(*pp)->next;",
                "    }",
                "    lf_mutex_base_unlock(&tok->mu);",
                f"    return got ? lf_some_{tag}(out) : lf_none_{tag}();",
                "}",
            ])
            arr_key = f"LFArray_Channel_{tag}"
            if arr_key in self.arrays:
                lines.extend([
                    f"static inline {opt_t} lf_chan_select_arr_{tag}({arr_key} arr{arena_param}) {{",
                    "    static atomic_size_t cursor = 0;",
                    "    if (arr.len <= 0) { fprintf(stderr, \"select expects non-empty Array<Channel<T>>\\n\"); exit(1); }",
                    "    size_t n = (size_t)arr.len;",
                    "    size_t start = atomic_fetch_add_explicit(&cursor, 1u, memory_order_relaxed) % n;",
                    f"    {self._field_ctype(elem)} v = {{0}};",
                    "    for (size_t i = 0; i < n; i++) {",
                    "        size_t idx = (start + i) % n;",
                    f"        if (lf_chan_try_recv_{tag}(arr.data[idx], &v{arena_arg})) return lf_some_{tag}(v);",
                    "    }",
                    f"    return lf_none_{tag}();",
                    "}",
                ])
            lines.append("")
        lines.extend(self._emit_cpython_boxers())
        if ((self.uses_stdlib_file and "LFResult_Text_Text" in self.results)
                or "text_from_utf8" in self.native_builtins
                or any(name.startswith("tcp_") for name in self.native_builtins)):
            lines.extend(UTF8_RUNTIME.splitlines())
        lines.extend(self._emit_stdlib_helpers())
        lines.extend(native_runtime(self.native_builtins, self.uses_concurrency, self.uses_reactor))
        return lines

    def _emit_stdlib_helpers(self) -> list[str]:
        lines: list[str] = []
        if self.uses_text_bytes:
            lines.extend([
                "static inline int32_t lf_text_len(const char *s) { return (int32_t)strlen(s ? s : \"\"); }",
                "static inline int32_t lf_text_byte_at(const char *s, int32_t idx) {",
                "    size_t n = strlen(s ? s : \"\");",
                "    return idx >= 0 && (size_t)idx < n ? (int32_t)(unsigned char)s[idx] : -1;",
                "}",
            ])
            if self.uses_text_slice:
                lines.extend([
                    "static inline const char *lf_text_slice(LFArena * restrict arena, const char *s, int32_t start, int32_t end) {",
                    "    const char *src = s ? s : \"\";",
                    "    size_t n = strlen(src);",
                    "    size_t lo = start < 0 ? 0u : ((size_t)start > n ? n : (size_t)start);",
                    "    size_t hi = end < 0 ? 0u : ((size_t)end > n ? n : (size_t)end);",
                    "    if (hi < lo) hi = lo;",
                    "    char *out = (char *)lf_arena_alloc(arena, hi - lo + 1u);",
                    "    if (hi > lo) memcpy(out, src + lo, hi - lo);",
                    "    out[hi - lo] = '\\0';",
                    "    return out;",
                    "}",
                ])
            lines.append("")
        if self.uses_program_args:
            lines.extend([
                "static int _lf_argc = 0;",
                "static char **_lf_argv = NULL;",
                "static inline LFArray_Text lf_program_args(LFArena * restrict arena) {",
                "    int32_t n = _lf_argc > 1 ? (int32_t)(_lf_argc - 1) : 0;",
                "    const char **buf = n > 0 ? (const char **)lf_arena_alloc(arena, (size_t)n * sizeof(const char *)) : NULL;",
                "    for (int32_t i = 0; i < n; i++) buf[i] = _lf_argv[i + 1];",
                "    return (LFArray_Text){ .len = n, .data = buf };",
                "}",
                "",
            ])
        if self.uses_stdlib_file:
            lines.extend([
                "static inline const char *_lf_dup_cstr(LFArena * restrict arena, const char *s, size_t len) {",
                "    char *buf = (char *)lf_arena_alloc(arena, len + 1u);",
                "    if (len && s) memcpy(buf, s, len);",
                "    buf[len] = '\\0';",
                "    return buf;",
                "}",
            ])
            if "LFResult_Text_Text" in self.results:
                lines.extend([
                    "static inline LFResult_Text_Text lf_read_file(int32_t _cap, const char *path, LFArena * restrict arena) {",
                    "    (void)_cap;",
                    "    FILE *f = fopen(path ? path : \"\", \"rb\");",
                    "    if (!f) {",
                    "        const char *msg = strerror(errno);",
                    "        return lf_err_Text_Text(_lf_dup_cstr(arena, msg, strlen(msg)));",
                    "    }",
                    "    if (fseek(f, 0, SEEK_END) != 0) { fclose(f); return lf_err_Text_Text(\"fseek failed\"); }",
                    "    long sz = ftell(f);",
                    "    if (sz < 0 || sz > INT32_MAX || fseek(f, 0, SEEK_SET)) { fclose(f); return lf_err_Text_Text(\"seek failed\"); }",
                    "    char *buf = (char *)lf_arena_alloc(arena, (size_t)sz + 1u);",
                    "    size_t n = sz > 0 ? fread(buf, 1u, (size_t)sz, f) : 0u;",
                    "    buf[n] = '\\0';",
                    "    int failed = ferror(f);",
                    "    if (fclose(f) || failed || n != (size_t)sz || !lf_text_utf8_valid((const unsigned char *)buf, n))",
                    "        return lf_err_Text_Text(\"read failed\");",
                    "    return lf_ok_Text_Text(buf);",
                    "}",
                ])
            if "LFResult_Unit_Text" in self.results:
                lines.extend([
                    "static inline LFResult_Unit_Text lf_write_file(int32_t _cap, const char *path, const char *content, LFArena * restrict arena) {",
                    "    (void)_cap;",
                    "    FILE *f = fopen(path ? path : \"\", \"wb\");",
                    "    if (!f) {",
                    "        const char *msg = strerror(errno);",
                    "        return lf_err_Unit_Text(_lf_dup_cstr(arena, msg, strlen(msg)));",
                    "    }",
                    "    const char *src = content ? content : \"\";",
                    "    size_t len = strlen(src);",
                    "    size_t written = len ? fwrite(src, 1u, len, f) : 0u;",
                    "    int close_rc = fclose(f);",
                    "    if (written != len || close_rc != 0) return lf_err_Unit_Text(\"write failed\");",
                    "    return lf_ok_Unit_Text(0);",
                    "}",
                ])
            lines.append("")
        if self.uses_stdlib_text:
            lines.extend([
                "static inline bool lf_text_contains(const char *s, const char *sub) {",
                "    return strstr(s ? s : \"\", sub ? sub : \"\") != NULL;",
                "}",
                "static inline const char *lf_int_to_text(LFArena * restrict arena, int32_t v) {",
                "    char *buf = (char *)lf_arena_alloc(arena, 24u);",
                "    snprintf(buf, 24u, \"%d\", (int)v);",
                "    return buf;",
                "}",
                "static inline const char *lf_text_replace(LFArena * restrict arena, const char *s, const char *old_s, const char *new_s) {",
                "    const char *src = s ? s : \"\";",
                "    const char *needle = old_s ? old_s : \"\";",
                "    const char *rep = new_s ? new_s : \"\";",
                "    size_t olen = strlen(needle);",
                "    size_t nlen = strlen(rep);",
                "    size_t slen = strlen(src);",
                "    if (olen == 0u) {",
                "        char *copy = (char *)lf_arena_alloc(arena, slen + 1u);",
                "        memcpy(copy, src, slen + 1u);",
                "        return copy;",
                "    }",
                "    size_t cnt = 0u;",
                "    const char *p = src;",
                "    while ((p = strstr(p, needle)) != NULL) { cnt++; p += olen; }",
                "    size_t out_len = slen + cnt * nlen - cnt * olen;",
                "    char *dst = (char *)lf_arena_alloc(arena, out_len + 1u);",
                "    char *w = dst;",
                "    p = src;",
                "    const char *hit;",
                "    while ((hit = strstr(p, needle)) != NULL) {",
                "        size_t chunk = (size_t)(hit - p);",
                "        if (chunk) memcpy(w, p, chunk);",
                "        w += chunk;",
                "        if (nlen) memcpy(w, rep, nlen);",
                "        w += nlen;",
                "        p = hit + olen;",
                "    }",
                "    size_t tail = strlen(p);",
                "    memcpy(w, p, tail + 1u);",
                "    return dst;",
                "}",
            ])
            if "LFArray_Text" in self.arrays:
                lines.extend([
                    "static inline LFArray_Text lf_text_split(LFArena * restrict arena, const char *s, const char *sep) {",
                    "    const char *src = s ? s : \"\";",
                    "    const char *sp = sep ? sep : \"\";",
                    "    size_t splen = strlen(sp);",
                    "    if (splen == 0u) {",
                    "        int32_t n = (int32_t)strlen(src);",
                    "        const char **data = n > 0 ? (const char **)lf_arena_alloc(arena, (size_t)n * sizeof(const char *)) : NULL;",
                    "        for (int32_t i = 0; i < n; i++) {",
                    "            char *ch = (char *)lf_arena_alloc(arena, 2u);",
                    "            ch[0] = src[i]; ch[1] = '\\0'; data[i] = ch;",
                    "        }",
                    "        return (LFArray_Text){ .len = n, .data = data };",
                    "    }",
                    "    int32_t cnt = 1;",
                    "    const char *p = src;",
                    "    while ((p = strstr(p, sp)) != NULL) { cnt++; p += splen; }",
                    "    const char **data = (const char **)lf_arena_alloc(arena, (size_t)cnt * sizeof(const char *));",
                    "    int32_t idx = 0;",
                    "    p = src;",
                    "    const char *hit;",
                    "    while ((hit = strstr(p, sp)) != NULL) {",
                    "        size_t seg = (size_t)(hit - p);",
                    "        char *copy = (char *)lf_arena_alloc(arena, seg + 1u);",
                    "        if (seg) memcpy(copy, p, seg);",
                    "        copy[seg] = '\\0'; data[idx++] = copy; p = hit + splen;",
                    "    }",
                    "    size_t tail = strlen(p);",
                    "    char *tcopy = (char *)lf_arena_alloc(arena, tail + 1u);",
                    "    memcpy(tcopy, p, tail + 1u); data[idx++] = tcopy;",
                    "    return (LFArray_Text){ .len = cnt, .data = data };",
                    "}",
                    "static inline const char *lf_text_join(LFArena * restrict arena, LFArray_Text parts, const char *sep) {",
                    "    const char *sp = sep ? sep : \"\";",
                    "    size_t splen = strlen(sp);",
                    "    size_t total = 1u;",
                    "    for (int32_t i = 0; i < parts.len; i++) {",
                    "        if (i > 0) total += splen;",
                    "        total += strlen(parts.data[i] ? parts.data[i] : \"\");",
                    "    }",
                    "    char *dst = (char *)lf_arena_alloc(arena, total);",
                    "    char *w = dst;",
                    "    for (int32_t i = 0; i < parts.len; i++) {",
                    "        if (i > 0 && splen) { memcpy(w, sp, splen); w += splen; }",
                    "        const char *seg = parts.data[i] ? parts.data[i] : \"\";",
                    "        size_t slen = strlen(seg);",
                    "        if (slen) { memcpy(w, seg, slen); w += slen; }",
                    "    }",
                    "    *w = '\\0';",
                    "    return dst;",
                    "}",
                ])
            lines.append("")
        return lines

    def _byte_extern(self, ext) -> list[str]:
        # Pass each LFBytes by value to keep inline storage alive through the
        # call. The result can alias a parameter or a reusable foreign buffer.
        params, raw, args = [], [], []
        for i, p in enumerate(ext.params):
            ty = self.ctype(p.type_name)
            params.append(f"{ty} a{i}")
            if self._resolve_type(p.type_name) == BYTES:
                raw.extend(["const uint8_t *", "int32_t"])
                args.extend([f"lf_bytes_data(&a{i})", f"a{i}.len"])
            else:
                raw.append(ty)
                args.append(f"a{i}")
        ret = self.ctype(ext.return_type)
        byte_result = self.byte_externs[ext.name]
        if byte_result:
            params.append("LFArena *arena")
            raw.append("int32_t *")
            args.append("&n")
        external = "const uint8_t *" if byte_result else ret
        call = f"{ext.name}({', '.join(args)})"
        lines = [
            f"extern {external} {ext.name}({', '.join(raw)});",
            f"static inline {ret} lf_cabi_{ext.name}({', '.join(params)}) {{",
        ]
        if not byte_result:
            return lines + [f"    {'' if ret == 'void' else 'return '}{call};", "}"]
        return lines + [
            "    int32_t n = -1;",
            f"    const uint8_t *src = {call};",
            '    if (n < 0 || (n && !src)) { fputs("invalid Bytes from C\\n", stderr); exit(70); }',
            "    if (n <= LF_BYTES_INLINE) return lf_bytes_view(src, n);",
            "    uint8_t *copy = lf_arena_alloc(arena, (size_t)n);",
            "    if (!copy) abort();",
            "    return lf_bytes_view(memcpy(copy, src, (size_t)n), n);",
            "}",
        ]

    def _collect_type_defs(self) -> tuple[dict[str, tuple[list[str], list[str]]], list[str], list[str]]:
        record_defs: dict[str, tuple[list[str], list[str]]] = {}
        for r in self.program.records:
            if r.type_params:
                continue
            rlines = [f"typedef struct {r.name} {{"]
            rlines.extend(f"    {self.ctype(f.type_name)} {f.name};" for f in r.fields)
            rlines.append(f"}} {r.name};")
            rlines.append("")
            deps = [d for f in r.fields for d in self._collect_deps(f.type_name)]
            record_defs[r.name] = (deps, rlines)
        enum_lines: list[str] = []
        for e in self.program.enums:
            if e.type_params:
                continue
            if not any(v.payload_types for v in e.variants):
                enum_lines.append("typedef enum {")
                enum_lines.extend(f"    {e.name}_{v.name}{',' if i < len(e.variants) - 1 else ''}" for i, v in enumerate(e.variants))
                enum_lines.extend([f"}} {e.name};", ""])
            else:
                elines: list[str] = []
                elines.append(f"typedef enum {{ {', '.join(f'{e.name}_TAG_{v.name}' for v in e.variants)} }} {e.name}_Tag;")
                elines.append(f"typedef struct {e.name} {{ {e.name}_Tag tag; union {{")
                for v in e.variants:
                    if v.payload_types:
                        fs = ' '.join(f'{self._field_ctype(self._resolve_type(t))} _{i};' for i, t in enumerate(v.payload_types))
                        elines.append(f"struct {{ {fs} }} {v.name};")
                elines.extend([f"}} as; }} {e.name};"])
                for v in e.variants:
                    params = ', '.join(f'{self._field_ctype(self._resolve_type(t))} a{i}' for i, t in enumerate(v.payload_types)) or 'void'
                    values = ', '.join(f'._{i} = a{i}' for i in range(len(v.payload_types)))
                    init = f"{{ .tag = {e.name}_TAG_{v.name}" + (f", .as.{v.name} = {{ {values} }}" if values else "") + " }"
                    elines.append(f"static inline {e.name} lf_enum_{e.name}_{v.name}({params}) {{ return ({e.name}){init}; }}")
                elines.append("")
                edeps = [d for v in e.variants for pt in v.payload_types for d in self._collect_deps(pt)]
                record_defs[e.name] = (edeps, elines)
        extern_lines: list[str] = []
        for ext in getattr(self.program, "externs", []):
            if ext.name in self.byte_externs:
                extern_lines.extend(self._byte_extern(ext))
                continue
            ext_params = ", ".join(f"{self.ctype(p.type_name)} {p.name}" for p in ext.params) or "void"
            ext_ret = self.ctype(ext.return_type)
            extern_lines.append(f"extern {ext_ret} {ext.name}({ext_params});")
        return record_defs, enum_lines, extern_lines

    def _assemble_c_unit(
        self,
        enum_lines: list[str],
        record_defs: dict[str, tuple[list[str], list[str]]],
        extern_lines: list[str],
        proto_lines: list[str],
        body_lines: list[str],
    ) -> str:
        header = ["#include <stdbool.h>", "#include <stdint.h>", "#include <stdio.h>", "#include <stdlib.h>", "#include <string.h>", ""]
        header.extend([
            "static inline int32_t lf_sat_i32(double x) {",
            "    if (x != x) return 0;",
            "    if (x >= 2147483647.0) return INT32_MAX;",
            "    if (x <= -2147483648.0) return INT32_MIN;",
            "    return (int32_t)x;",
            "}", "",
        ])
        if self.uses_stdlib_file:
            header = ["#include <errno.h>"] + header
        if self.uses_python:
            header = ["#define PY_SSIZE_T_CLEAN", "#include <Python.h>"] + header[:-1] + ["typedef PyObject * LF_PyValue;", ""]
        if self.uses_concurrency:
            conc_headers = [
                "#ifdef _WIN32",
                "#ifndef _WIN32_WINNT",
                "#define _WIN32_WINNT 0x0600",
                "#endif",
                "#ifndef WIN32_LEAN_AND_MEAN",
                "#define WIN32_LEAN_AND_MEAN",
                "#endif",
                "#include <windows.h>",
                "#include <process.h>",
                "#else",
                "#ifndef _POSIX_C_SOURCE",
                "#define _POSIX_C_SOURCE 200809L",
                "#endif",
                "#include <pthread.h>",
                "#include <sched.h>",
                "#include <time.h>",
                "#endif",
                "#include <stdatomic.h>",
            ]
            header = conc_headers + header
        header = native_headers(self.uses_net, self.uses_clock, self.uses_concurrency, "env_get" in self.native_builtins) + header
        helper_lines = self._emit_helpers(record_defs)
        if self.needs_unsigned_check:
            helper_lines.extend([
                "static inline uint64_t lf_checked_unsigned(int32_t x, uint64_t limit) {",
                '    if (x < 0 || (uint64_t)x > limit) { fputs("integer out of range\\n", stderr); exit(1); }',
                "    return (uint64_t)x;",
                "}",
            ])
        if self.needs_unsigned_divisor:
            helper_lines.extend([
                "static inline uint64_t lf_unsigned_divisor(uint64_t value) {",
                '    if (!value) { fputs("division by zero\\n", stderr); exit(1); }',
                "    return value;",
                "}",
            ])
        if self.uses_bytes or self.native_builtins & BYTES_BUILTINS:
            header.extend(BYTES_RUNTIME.splitlines())
        lines = (
            header
            + enum_lines
            + helper_lines
            + [proto + ";" for _, proto, _ in self.equality_helpers.values()]
            + [body for _, _, body in self.equality_helpers.values()]
            + extern_lines
            + ([""] if extern_lines else [])
            + proto_lines
            + ([""] if proto_lines else [])
            + self.task_protos
            + ([""] if self.task_protos else [])
            + body_lines
            + self.task_defs
        )
        # Shared helper families intentionally include optional operations.
        # Mark only inline helpers, leaving diagnostics on user functions intact.
        import re
        unit = "\n".join(lines).rstrip() + "\n"
        if "static inline " not in unit:
            return unit
        prefix = ("#if defined(__clang__) || defined(__GNUC__)\n"
                  "#define LF_INLINE static inline __attribute__((unused))\n"
                  "#else\n#define LF_INLINE static inline\n#endif\n")
        return prefix + re.sub(r"^static inline ", "LF_INLINE ", unit, flags=re.MULTILINE)

    def _emit_pipeline_functions(self, emit_stage=None) -> list[str]:
        out: list[str] = []
        for pipeline in self.program.pipelines:
            if pipeline.name not in self.used_pipelines:
                continue
            incoming: dict[str, list[tuple[str, str, bool]]] = {}
            outgoing: dict[str, list[tuple[str, str, bool]]] = {}
            order: list[str] = []
            for edge in pipeline.edges:
                source, target, _ = edge
                outgoing.setdefault(source, []).append(edge)
                incoming.setdefault(target, []).append(edge)
                if source not in order: order.append(source)
                if target not in order: order.append(target)
            external: list[tuple[str, Type]] = []
            for stage_name in order:
                stage = self.stages[stage_name]
                required = len(incoming.get(stage_name, ())) + len(outgoing.get(stage_name, ()))
                external.extend((f"_lf_ext_{len(external)}", self._resolve_type(p.type_name)) for p in stage.params[required:])
            proto = f"void {pipeline.name}({', '.join(self.ctype(t) + ' ' + n for n, t in external) or 'void'});"
            if proto not in self.task_protos:
                self.task_protos.append(proto)
            fn_lines = [f"void {pipeline.name}({', '.join(self.ctype(t) + ' ' + n for n, t in external) or 'void'}) {{"]
            fn_lines.append("    LFWaitGroup _lf_pipe_wg;")
            fn_lines.append("    lf_wait_group_init(&_lf_pipe_wg);")
            edge_vars: list[str] = []
            edge_tags: list[str] = []
            for index, (source, target, _) in enumerate(pipeline.edges):
                stage = self.stages[target]
                input_index = incoming[target].index((source, target, pipeline.edges[index][2]))
                elem = self._resolve_type(stage.params[input_index].type_name).args[0]
                tag = self._mangle(elem)
                self.ctype(Type("Channel", (elem,)))
                var = f"_lf_pipe_ch_{index}"
                edge_vars.append(var)
                edge_tags.append(tag)
                fn_lines.append(f"    LFChannel_{tag} {var} = lf_chan_scoped_{tag}({max(1, stage.capacity)});")
            ext_index = 0
            for stage_name in order:
                stage = self.stages[stage_name]
                ins = incoming.get(stage_name, [])
                outs = outgoing.get(stage_name, [])
                bound = []
                for edge in ins + outs:
                    bound.append(edge_vars[pipeline.edges.index(edge)])
                call_args = list(bound)
                count = len(stage.params) - len(bound)
                call_args.extend(f"_lf_ext_{i}" for i in range(ext_index, ext_index + count))
                ext_index += count
                if emit_stage is not None:
                    fn_lines.extend(emit_stage(pipeline.name, stage_name, call_args))
                    continue
                task = self._next_tmp("_lf_pipeline_stage_")
                struct = task + "_args"
                fields = [f"    {self._param_ctype(p.type_name)} {p.name};" for p in stage.params]
                fields.append("    LFWaitGroup *wg;")
                self.task_protos.extend([f"typedef struct {struct} {{", *fields, f"}} {struct};", f"static void {task}(void *raw);"])
                fn_lines.append(f"    {struct} *a_{task} = ({struct} *)calloc(1, sizeof({struct}));")
                fn_lines.append(f"    a_{task}->wg = &_lf_pipe_wg;")
                fn_lines.append("    lf_wait_group_add(&_lf_pipe_wg);")
                for param, value in zip(stage.params, call_args):
                    fn_lines.append(f"    a_{task}->{param.name} = {value};")
                fn_lines.append(f"    lf_runtime_spawn({task}, a_{task});")
                prev = (self.current_return, self.use_local_arena, self.arena_needed, self.in_main, self.stmt_py_tmps, self.block_py_locals_stack, self.loop_cleanup_stack, self.heap_var_names, self.stage_finish_lines)
                stage_can_arena = (
                    (not self._node_escapes_concurrency(stage.body))
                    and all(self._is_arena_safe_param_type(p.type_name) for p in stage.params)
                    and _node_matches(stage.body, self._may_allocate)
                )
                self.current_return = UNIT; self.use_local_arena = stage_can_arena; self.arena_needed = False; self.in_main = False
                self.stmt_py_tmps = []; self.block_py_locals_stack = []; self.loop_cleanup_stack = []; self.heap_var_names = set()
                output_params = stage.params[len(ins):len(ins) + len(outs)]
                finish = [f"lf_chan_close_{self._mangle(self._resolve_type(p.type_name).args[0])}({p.name});" for p in output_params]
                finish.append("lf_wait_group_done(_lf_stage_wg);")
                self.stage_finish_lines = finish
                body = self.block(stage.body.statements, 1)
                stage_arena_needed = bool(self.use_local_arena and self.arena_needed)
                if stage_arena_needed:
                    self.any_arena_used = True
                self.current_return, self.use_local_arena, self.arena_needed, self.in_main, self.stmt_py_tmps, self.block_py_locals_stack, self.loop_cleanup_stack, self.heap_var_names, self.stage_finish_lines = prev
                self.task_defs.extend([f"static void {task}(void *_lf_raw) {{", f"    {struct} *_lf_args = ({struct} *)_lf_raw;", "    LFWaitGroup *_lf_stage_wg = _lf_args->wg;"])
                if stage_arena_needed:
                    self.task_defs.append("    LFArena _arena = {0};")
                self.task_defs.extend(f"    {self._param_ctype(p.type_name)} {p.name} = _lf_args->{p.name};" for p in stage.params)
                self.task_defs.append("    free(_lf_args);")
                self.task_defs.extend(body)
                if stage_arena_needed:
                    self.task_defs.append("    lf_arena_free(&_arena);")
                self.task_defs.extend(f"    {line}" for line in finish)
                self.task_defs.extend(["}", ""])
            fn_lines.append("    lf_wait_group_wait(&_lf_pipe_wg);")
            for var, tag in zip(edge_vars, edge_tags):
                fn_lines.append(f"    lf_chan_destroy_{tag}({var});")
            fn_lines.append("    lf_wait_group_destroy(&_lf_pipe_wg);")
            fn_lines.extend(["}", ""])
            out.extend(fn_lines)
        return out

    def emit(self) -> str:
        record_defs, enum_lines, extern_lines = self._collect_type_defs()

        all_fns: list[tuple[str, FunctionDecl]] = []
        for impl in self.program.impls:
            for method in impl.methods:
                all_fns.append((f"{impl.target_type.name}_{method.name}", method))
        for fn in self.program.functions:
            all_fns.append((fn.name, fn))

        proto_lines: list[str] = []
        body_lines: list[str] = []
        for c_name, fn in all_fns:
            params = ", ".join(f"{self._param_ctype(p.type_name)} {p.name}" for p in fn.params) or "void"
            inner_ret = self._resolve_type(fn.return_type)
            outward_ret = Type("Future", (inner_ret,)) if getattr(fn, "is_async", False) else inner_ret
            ret_ctype = self.ctype(outward_ret)
            sig_params = "int _lf_main_argc, char **_lf_main_argv" if (c_name == "main" and self.uses_program_args and not fn.params) else params
            proto_lines.append(f"{ret_ctype} {c_name}({sig_params});")
            if getattr(fn, "is_async", False):
                self.uses_concurrency = True
                tag = self._mangle(inner_ret)
                prelude: list[str] = []
                spawn_expr = self._emit_task_helper(
                    "async_fn",
                    fn.body,
                    [(p.name, self._resolve_type(p.type_name)) for p in fn.params],
                    "_fut",
                    tag,
                    inner_ret,
                    prelude,
                )
                body_lines.append(f"{ret_ctype} {c_name}({sig_params}) {{")
                body_lines.append("    lf_runtime_init();")
                body_lines.append(f"    {ret_ctype} _fut = lf_future_new_{tag}();")
                body_lines.extend(f"    {line}" for line in prelude)
                body_lines.append(f"    {spawn_expr};")
                body_lines.append("    return _fut;")
                body_lines.append("}")
                body_lines.append("")
                continue
            self.current_return = inner_ret
            self.use_local_arena = self._fn_can_use_local_arena(fn)
            self.arena_needed = False
            self.in_main = (c_name == "main")
            self.stmt_py_tmps = []
            self.block_py_locals_stack = []
            self.loop_cleanup_stack = []
            self.heap_var_names = set()
            fn_body = self.block(fn.body.statements, 1)
            body_lines.append(f"{ret_ctype} {c_name}({sig_params}) {{")
            if c_name == "main" and self.uses_program_args and not fn.params:
                body_lines.append("    _lf_argc = _lf_main_argc; _lf_argv = _lf_main_argv;")
            if self.use_local_arena and self.arena_needed:
                self.any_arena_used = True
                body_lines.append("    LFArena _arena = {0};")
            if self.uses_python and c_name == "main":
                body_lines.append("    lf_py_init();")
            if self.uses_concurrency and c_name == "main":
                body_lines.append("    lf_runtime_init();")
            if "now_ms" in self.native_builtins and c_name == "main":
                body_lines.append("    lf_clock_start();")
            body_lines.extend(fn_body)
            if self.uses_concurrency and c_name == "main" and self.current_return == UNIT:
                body_lines.append("    lf_runtime_join_all();")
            if self.use_local_arena and self.arena_needed and self.current_return == UNIT:
                body_lines.append("    lf_arena_free(&_arena);")
            body_lines.append("}")
            body_lines.append("")
        self.in_main = False

        # Pipeline declarations are lowered to small runtime entry points.  The
        # stage bodies execute through the same task ABI used by spawn.
        pipeline_lines = self._emit_pipeline_functions()
        body_lines.extend(pipeline_lines)

        return self._assemble_c_unit(enum_lines, record_defs, extern_lines, proto_lines, body_lines)


def emit_c11(program: Program, *, debug_info: bool = False, source_name: str | None = None) -> str:
    from .native_try import lower_native_try
    monomorphized = lower_native_try(monomorphize_program(program))
    return _CEmitter(monomorphized, debug_info=debug_info, source_name=source_name).emit()

