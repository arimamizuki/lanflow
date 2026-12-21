from __future__ import annotations

from .numeric import UINT_BITS

import ast
from collections import Counter, deque

from .backend import _CEmitter, _sanitize_c_id
from .errors import LanFlowError
from .stage_fusion import DEFAULT_STAGE_FUSION, fuse_pipeline_stages
from .ir import IRBlock, IRFunction, IRInstruction, IRModule, _PURE_OPS, lower_to_ssa, natural_loops, optimize_ssa
from .monomorph import monomorphize_program
from .native_stdlib import NATIVE_BUILTINS, SUSPENDING_TCP
from .typesys import ANY, BOOL, BYTES, CANCEL_TOKEN, CHAR, FLOAT, INT, PY_VALUE, TEXT, UNIT, Type

REACTOR_TCP = SUSPENDING_TCP | {"tcp_connect"}


def _parse_type_str(spec: str) -> Type:
    """Parse a stringified LanFlow Type (possibly nested generics) back into a Type."""
    text = spec.strip()
    if "<" not in text:
        return Type(text)
    lt = text.index("<")
    if not text.endswith(">"):
        return Type(text)
    name = text[:lt].strip()
    inner = text[lt + 1 : -1]
    parts: list[str] = []
    depth = 0
    start = 0
    for idx, ch in enumerate(inner):
        if ch == "<":
            depth += 1
        elif ch == ">":
            depth -= 1
        elif ch == "," and depth == 0:
            parts.append(inner[start:idx].strip())
            start = idx + 1
    parts.append(inner[start:].strip())
    return Type(name, tuple(_parse_type_str(p) for p in parts if p))


def _escape_c_string(raw: str) -> str:
    escaped = raw.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t").replace("\r", "\\r")
    return f'"{escaped}"'


def _escape_c_char(code: int) -> str:
    ch = chr(code)
    if ch == "\\":
        return "'\\\\'"
    if ch == "'":
        return "'\\''"
    if ch == "\n":
        return "'\\n'"
    if ch == "\t":
        return "'\\t'"
    if ch == "\r":
        return "'\\r'"
    if ch == "\0":
        return "'\\0'"
    if 32 <= code < 127:
        return f"'{ch}'"
    return f"(char)({code})"


def _zero_init_for_ctype(c_type: str) -> str:
    ct = c_type.strip()
    if "*" in ct:
        return "NULL"
    if ct == "bool":
        return "false"
    if ct in {"int32_t", "double", "char", "uint8_t", "uint16_t", "uint32_t", "uint64_t"}:
        return "0"
    return "{0}"


def _is_ref_type(t: Type) -> bool:
    return t.name in {"Ref", "MutRef"} and len(t.args) == 1


class _SSAC11Emitter:
    """Lower optimized SSA IRModule CFG directly into zero-warning ISO C11."""

    def __init__(self, program, module: IRModule, *, debug_info: bool = False, source_name: str | None = None):
        self.program = program
        self.debug_info = debug_info
        self.dbg_file = (source_name or "main.lf").replace("\\", "/").replace('"', '\\"')
        self.module = module
        self.ce = _CEmitter(program)
        self.ce.used_pipelines.clear()
        if any(getattr(fn, "is_async", False) for fn in getattr(program, "functions", [])) or any(
            getattr(method, "is_async", False)
            for impl in getattr(program, "impls", [])
            for method in impl.methods
        ):
            self.ce.uses_concurrency = True
        self.fn_sigs: dict[str, tuple[list[Type], Type]] = {}
        self.task_map: dict[str, IRFunction] = {fn.name: fn for fn in module.functions if getattr(fn, "is_task", False)}
        self.extern_names: set[str] = {ext.name for ext in getattr(program, "externs", [])}
        self.tmp_counter = 0
        self.uses_check_idx = False
        self._reg_prefix = "_s_"
        self.stackless_tasks: set[str] = {
            name for name, tfn in self.task_map.items() if self._can_lower_stackless(tfn)
        }
        self.ce.uses_reactor = bool(self.stackless_tasks and self.ce.native_builtins & (REACTOR_TCP | {"sleep_ms"}))

    def _next_tmp(self, prefix: str = "_st_") -> str:
        self.tmp_counter += 1
        return f"{prefix}{self.tmp_counter}"

    def _reg_var(self, reg: str) -> str:
        return f"{self._reg_prefix}{_sanitize_c_id(reg.lstrip('%'))}"

    def _can_lower_stackless(self, fn: IRFunction) -> bool:
        if not getattr(fn, "is_task", False) or getattr(fn, "task_kind", "") not in {"spawn", "async", "stage"}:
            return False
        if getattr(fn, "stack_arrays", set()) or getattr(fn, "soa_arrays", {}):
            return False
        blocks = self._reachable_blocks(fn)
        reg_types = self._infer_fn_types(fn)
        if self._fn_uses_arena_ops(fn, blocks, reg_types):
            return False
        has_suspend = False
        for b in blocks:
            for ins in b.instructions:
                op = ins.op
                if op.startswith(("py.", "borrow.", "deref.")) or op == "field.set":
                    return False
                if op == "conc.select_pick" and ins.args[1] == "0":
                    has_suspend = True
                if op in {"call py_int", "call py_float", "call py_bool", "call py_text", "call py_len", "call py_from", "call lock"}:
                    return False
                if op.startswith("call ") and op[5:] in self.extern_names:
                    return False
                if op in {"call recv", "call recv_cancel", "call send", "conc.await", "call sleep_ms"} or (
                    op.startswith("call ") and op[5:] in REACTOR_TCP
                ):
                    has_suspend = True
        return has_suspend

    def _register_sigs(self) -> None:
        for ext in getattr(self.program, "externs", []):
            ps = [self.ce._resolve_type(p.type_name) for p in ext.params]
            rt = self.ce._resolve_type(ext.return_type)
            self.fn_sigs[ext.name] = (ps, rt)
        for impl in self.program.impls:
            for method in impl.methods:
                ps = [self.ce._resolve_type(p.type_name) for p in method.params]
                inner = self.ce._resolve_type(method.return_type)
                rt = Type("Future", (inner,)) if getattr(method, "is_async", False) else inner
                self.fn_sigs[f"{impl.target_type.name}_{method.name}"] = (ps, rt)
        for fn in self.program.functions:
            ps = [self.ce._resolve_type(p.type_name) for p in fn.params]
            inner = self.ce._resolve_type(fn.return_type)
            rt = Type("Future", (inner,)) if getattr(fn, "is_async", False) else inner
            self.fn_sigs[fn.name] = (ps, rt)

    def _resolve(self, t: Type) -> Type:
        return self.ce._resolve_type(t)

    def _arg_type(self, arg: str, reg_types: dict[str, Type]) -> Type:
        if arg.startswith("%"):
            return reg_types.get(arg, INT)
        if arg in {"true", "false"}:
            return BOOL
        if arg == "unit":
            return UNIT
        if "." in arg or "e" in arg or "E" in arg:
            try:
                float(arg)
                return FLOAT
            except ValueError:
                pass
        if arg.isdigit():
            val = int(arg)
            if val > 4294967295:
                return Type("UInt64")
            if val > 2147483647:
                return Type("UInt32")
        return INT

    def _fmt_arg(self, arg: str) -> str:
        if arg.startswith("%"):
            return self._reg_var(arg)
        if arg.isdigit():
            val = int(arg)
            if val > 4294967295:
                return f"{arg}ULL"
            if val > 2147483647:
                return f"{arg}u"
        return arg

    def _infer_fn_types(self, fn: IRFunction) -> dict[str, Type]:
        reg_types: dict[str, Type] = {}
        for pname, ptype in fn.params:
            t = self._resolve(_parse_type_str(ptype))
            reg_types[f"%{pname}"] = t
            self.ce.ctype(t)
        for reg, spec in fn.value_types.items():
            t = self._resolve(_parse_type_str(spec))
            reg_types[reg] = t
            self.ce.ctype(t)
        ret_t = self._resolve(_parse_type_str(fn.return_type))
        self.ce.ctype(ret_t)

        def record(reg: str | None, t: Type) -> bool:
            if not reg or reg in reg_types:
                return False
            resolved = self._resolve(t)
            reg_types[reg] = resolved
            self.ce.ctype(resolved)
            return True

        changed = True
        while changed:
            changed = False
            for block in fn.blocks:
                for ins in block.instructions:
                    op, res, args = ins.op, ins.result, ins.args
                    if op == "param" and args:
                        for pname, ptype in fn.params:
                            if pname == args[0]:
                                changed |= record(res, _parse_type_str(ptype))
                    elif op == "const.text":
                        changed |= record(res, TEXT)
                    elif op == "const.char":
                        changed |= record(res, CHAR)
                    elif op in {"enum.is_tag", "<", "<=", ">", ">=", "==", "!=", "&&", "||", "unary.!"}:
                        changed |= record(res, BOOL)
                    elif op == "cast" and args:
                        changed |= record(res, _parse_type_str(args[0]))
                    elif op == "array.make" and args:
                        elem = self._resolve(_parse_type_str(args[0]))
                        changed |= record(res, Type("Array", (elem,)))
                    elif op == "map.make" and len(args) >= 2:
                        kt = self._resolve(_parse_type_str(args[0]))
                        vt = self._resolve(_parse_type_str(args[1]))
                        changed |= record(res, Type("Map", (kt, vt)))
                    elif op == "tuple.make" and args:
                        arity = len(args) // 2
                        ts = tuple(self._resolve(_parse_type_str(a)) for a in args[:arity])
                        changed |= record(res, Type("Tuple", ts))
                    elif op in {"record.make", "enum.make"} and args:
                        changed |= record(res, _parse_type_str(args[0]))
                    elif op == "enum.field" and len(args) >= 4:
                        edecl = self.ce.enums.get(args[1])
                        if edecl:
                            var = next((v for v in edecl.variants if v.name == args[2]), None)
                            idx = int(args[3])
                            if var and idx < len(var.payload_types):
                                changed |= record(res, self._resolve(var.payload_types[idx]))
                    elif op == "field.get" and len(args) >= 2:
                        tt = self._arg_type(args[0], reg_types)
                        if _is_ref_type(tt):
                            tt = self._resolve(tt.args[0])
                        rdecl = self.ce.records.get(tt.name)
                        if rdecl:
                            fld = next((f for f in rdecl.fields if f.name == args[1]), None)
                            if fld:
                                changed |= record(res, self._resolve(fld.type_name))
                    elif op in {"index.get", "index.get_unchecked"} and args:
                        ct = self._resolve(self._arg_type(args[0], reg_types))
                        self.ce.ctype(ct)
                        if ct.name == "Array" and ct.args:
                            elem = INT if ct.args[0] == ANY else ct.args[0]
                            changed |= record(res, elem)
                        elif ct.name == "Map" and len(ct.args) == 2:
                            vt = INT if ct.args[1] == ANY else ct.args[1]
                            changed |= record(res, vt)
                        elif ct.name == "Tuple" and ct.args:
                            try:
                                idx_val = int(args[1])
                                if 0 <= idx_val < len(ct.args):
                                    changed |= record(res, ct.args[idx_val])
                            except ValueError:
                                pass
                    elif op in {"borrow.var", "borrow.val"} and len(args) >= 2:
                        inner = self._arg_type(args[0], reg_types)
                        wrap = "MutRef" if args[1] == "mut" else "Ref"
                        changed |= record(res, Type(wrap, (inner,)))
                    elif op == "borrow.field" and len(args) >= 3:
                        tt = self._resolve(self._arg_type(args[0], reg_types))
                        if _is_ref_type(tt):
                            tt = self._resolve(tt.args[0])
                        rdecl = self.ce.records.get(tt.name)
                        if rdecl:
                            fld = next((f for f in rdecl.fields if f.name == args[1]), None)
                            if fld:
                                wrap = "MutRef" if args[2] == "mut" else "Ref"
                                changed |= record(res, Type(wrap, (self._resolve(fld.type_name),)))
                    elif op == "borrow.index" and len(args) >= 3:
                        ct = self._resolve(self._arg_type(args[0], reg_types))
                        if _is_ref_type(ct):
                            ct = self._resolve(ct.args[0])
                        self.ce.ctype(ct)
                        if (ct.name == "Array" and ct.args) or (ct.name == "Map" and len(ct.args) == 2):
                            elem = INT if ct.args[-1] == ANY else ct.args[-1]
                            wrap = "MutRef" if args[2] == "mut" else "Ref"
                            changed |= record(res, Type(wrap, (elem,)))
                    elif op == "deref.get" and args:
                        pt = self._resolve(self._arg_type(args[0], reg_types))
                        if _is_ref_type(pt):
                            changed |= record(res, self._resolve(pt.args[0]))
                    elif op == "try.unwrap" and len(args) >= 3:
                        rt = self._resolve(self._arg_type(args[0], reg_types))
                        self.ce.ctype(rt)
                        if rt.name == "Result" and len(rt.args) == 2:
                            ok_t = INT if rt.args[0] == ANY else rt.args[0]
                            changed |= record(res, ok_t)
                        else:
                            changed |= record(res, _parse_type_str(args[1]))
                    elif op in {"py.import", "py.getattr", "py.getitem", "py.call", "py.call_method"}:
                        changed |= record(res, PY_VALUE)
                    elif op == "conc.async" and len(args) >= 2:
                        self.ce.uses_concurrency = True
                        elem_t = self._resolve(_parse_type_str(args[1]))
                        ft = Type("Future", (elem_t,))
                        self.ce.ctype(ft)
                        changed |= record(res, ft)
                    elif op == "conc.await" and args:
                        self.ce.uses_concurrency = True
                        ft = self._resolve(self._arg_type(args[0], reg_types))
                        elem_t = (UNIT if not ft.args else ft.args[0]) if ft.name == "Future" else self._resolve(_parse_type_str(args[1]))
                        self.ce.ctype(elem_t)
                        changed |= record(res, elem_t)
                    elif op == "conc.select_pick":
                        self.ce.uses_concurrency = True
                        changed |= record(res, INT)
                    elif op == "conc.select_take" and len(args) >= 3:
                        self.ce.uses_concurrency = True
                        et = self._resolve(_parse_type_str(args[2]))
                        self.ce.ctype(et)
                        changed |= record(res, et)
                    elif op == "closure.make" and len(args) >= 2:
                        ft = self._resolve(_parse_type_str(args[1]))
                        self.ce.ctype(ft)
                        changed |= record(res, ft)
                    elif op == "closure.call" and len(args) >= 2:
                        ft = self._resolve(_parse_type_str(args[1]))
                        self.ce.ctype(ft)
                        rt = UNIT if ft.args[-1] == ANY else ft.args[-1]
                        changed |= record(res, rt)
                    elif op.startswith("call "):
                        cname = op[5:]
                        if cname in {"bytes_from_text", "bytes_slice"}:
                            changed |= record(res, BYTES)
                        elif cname == "tcp_read_bytes":
                            changed |= record(res, Type("Result", (BYTES, TEXT)))
                        elif cname in {"now_ms", "tcp_listener_port", "bytes_len", "bytes_at"}:
                            changed |= record(res, INT)
                        elif cname == "env_get":
                            changed |= record(res, Type("Option", (TEXT,)))
                        elif cname in {"tcp_listen", "tcp_connect", "tcp_accept", "tcp_write", "tcp_write_bytes"}:
                            changed |= record(res, Type("Result", (INT, TEXT)))
                        elif cname in {"tcp_read", "text_from_utf8"}:
                            changed |= record(res, Type("Result", (TEXT, TEXT)))
                        elif cname in {"sleep_ms", "tcp_close"}:
                            changed |= record(res, UNIT)
                        elif cname in {"len", "py_int", "py_len", "atomic_add"}:
                            if cname == "atomic_add":
                                self.ce.uses_concurrency = True
                            changed |= record(res, INT)
                        elif cname == "py_float":
                            changed |= record(res, FLOAT)
                        elif cname in {"is_some", "is_ok", "map_contains", "py_bool", "is_cancelled"}:
                            if cname == "is_cancelled":
                                self.ce.uses_concurrency = True
                            changed |= record(res, BOOL)
                        elif cname == "cancel_token":
                            self.ce.uses_concurrency = True
                            changed |= record(res, CANCEL_TOKEN)
                        elif cname in {"send", "close", "lock", "unlock", "mutex_set", "atomic_store", "cancel"}:
                            self.ce.uses_concurrency = True
                            changed |= record(res, UNIT)
                        elif cname == "channel":
                            self.ce.uses_concurrency = True
                            if res in reg_types:
                                self.ce.ctype(self._resolve(reg_types[res]))
                            else:
                                ch_t = Type("Channel", (INT,))
                                self.ce.ctype(ch_t)
                                changed |= record(res, ch_t)
                        elif cname == "recv" and args:
                            self.ce.uses_concurrency = True
                            ct = self._resolve(self._arg_type(args[0], reg_types))
                            self.ce.ctype(ct)
                            elem = INT if not ct.args or ct.args[0] == ANY else ct.args[0]
                            changed |= record(res, elem)
                        elif cname == "recv_cancel" and args:
                            self.ce.uses_concurrency = True
                            ct = self._resolve(self._arg_type(args[0], reg_types))
                            self.ce.ctype(ct)
                            elem = INT if not ct.args or ct.args[0] == ANY else ct.args[0]
                            opt_t = Type("Option", (elem,))
                            self.ce.ctype(opt_t)
                            changed |= record(res, opt_t)
                        elif cname == "select" and args:
                            self.ce.uses_concurrency = True
                            at = self._resolve(self._arg_type(args[0], reg_types))
                            self.ce.ctype(at)
                            if at.name == "Array" and at.args and at.args[0].name == "Channel":
                                ch_t = at.args[0]
                                elem = INT if not ch_t.args or ch_t.args[0] == ANY else ch_t.args[0]
                            elif at.name == "Channel" and at.args:
                                elem = INT if at.args[0] == ANY else at.args[0]
                            else:
                                elem = INT
                            opt_t = Type("Option", (elem,))
                            self.ce.ctype(opt_t)
                            changed |= record(res, opt_t)
                        elif cname == "mutex" and args:
                            self.ce.uses_concurrency = True
                            mt = self._resolve(reg_types.get(res, Type("Mutex", (self._arg_type(args[0], reg_types),))))
                            self.ce.ctype(mt)
                            changed |= record(res, mt)
                        elif cname == "mutex_get" and args:
                            self.ce.uses_concurrency = True
                            mt = self._resolve(self._arg_type(args[0], reg_types))
                            self.ce.ctype(mt)
                            elem = INT if not mt.args or mt.args[0] == ANY else mt.args[0]
                            changed |= record(res, elem)
                        elif cname == "atomic" and args:
                            self.ce.uses_concurrency = True
                            at = self._resolve(reg_types.get(res, Type("Atomic", (self._arg_type(args[0], reg_types),))))
                            self.ce.ctype(at)
                            changed |= record(res, at)
                        elif cname == "atomic_load" and args:
                            self.ce.uses_concurrency = True
                            at = self._resolve(self._arg_type(args[0], reg_types))
                            self.ce.ctype(at)
                            elem = INT if not at.args or at.args[0] == ANY else at.args[0]
                            changed |= record(res, elem)
                        elif cname == "py_text":
                            self.ce.uses_python = True
                            changed |= record(res, TEXT)
                        elif cname == "py_from":
                            changed |= record(res, PY_VALUE)
                        elif cname == "print":
                            changed |= record(res, UNIT)
                        elif cname == "map_get" and args:
                            mt = self._resolve(self._arg_type(args[0], reg_types))
                            self.ce.ctype(mt)
                            if mt.name == "Map" and len(mt.args) == 2:
                                vt = INT if mt.args[1] == ANY else mt.args[1]
                                changed |= record(res, Type("Option", (vt,)))
                        elif cname == "some" and args:
                            at = self._arg_type(args[0], reg_types)
                            changed |= record(res, Type("Option", (at,)))
                        elif cname == "none":
                            changed |= record(res, Type("Option", (INT,)))
                        elif cname == "ok" and args:
                            at = self._arg_type(args[0], reg_types)
                            changed |= record(res, Type("Result", (at, TEXT)))
                        elif cname == "err" and args:
                            at = self._arg_type(args[0], reg_types)
                            changed |= record(res, Type("Result", (INT, at)))
                        elif cname == "$result_error":
                            changed |= record(res, TEXT)
                        elif cname == "unwrap" and args:
                            it = self._resolve(self._arg_type(args[0], reg_types))
                            self.ce.ctype(it)
                            if it.name == "Option" and it.args:
                                changed |= record(res, INT if it.args[0] == ANY else it.args[0])
                            elif it.name == "Result" and len(it.args) == 2:
                                changed |= record(res, INT if it.args[0] == ANY else it.args[0])
                        elif cname in self.fn_sigs:
                            changed |= record(res, self.fn_sigs[cname][1])
                    elif op in {"move", "unary.-", "unary.+"} and args:
                        changed |= record(res, self._arg_type(args[0], reg_types))
                    elif op in _PURE_OPS and len(args) == 2:
                        lt = self._arg_type(args[0], reg_types)
                        rt = self._arg_type(args[1], reg_types)
                        changed |= record(res, FLOAT if (lt == FLOAT or rt == FLOAT) else lt)
                    elif op == "phi":
                        for arg in args:
                            rhs = arg.split(":", 1)[1] if ":" in arg else arg
                            if rhs != "pending":
                                if rhs.startswith("%") and rhs in reg_types:
                                    changed |= record(res, reg_types[rhs])
                                    break
                                if not rhs.startswith("%") and rhs != "unit":
                                    changed |= record(res, self._arg_type(rhs, reg_types))
                                    break
        return reg_types

    @staticmethod
    def _reachable_blocks(fn: IRFunction) -> list[IRBlock]:
        if not fn.blocks:
            return []
        block_map = {b.name: b for b in fn.blocks}
        seen: set[str] = {fn.blocks[0].name}
        q: deque[str] = deque([fn.blocks[0].name])
        while q:
            cur = block_map.get(q.popleft())
            if not cur or not cur.instructions:
                continue
            term = cur.instructions[-1]
            targets = term.args[:1] if term.op == "jump" else term.args[1:3] if term.op == "br_if" else ()
            for t in targets:
                if t in block_map and t not in seen:
                    seen.add(t)
                    q.append(t)
        return [b for b in fn.blocks if b.name in seen]

    def _fn_uses_arena_ops(self, fn: IRFunction, blocks: list[IRBlock], reg_types: dict[str, Type]) -> bool:
        stack_arrays = getattr(fn, "stack_arrays", set())
        soa_arrays = getattr(fn, "soa_arrays", {})
        for b in blocks:
            for ins in b.instructions:
                if ins.op == "map.make":
                    return True
                if ins.op == "array.make":
                    if ins.result in stack_arrays:
                        continue
                    if ins.result in soa_arrays and soa_arrays[ins.result].get("stack_storage"):
                        continue
                    return True
                if ins.op in {"index.set", "index.set_unchecked"} and ins.args:
                    ct = self._resolve(self._arg_type(ins.args[0], reg_types))
                    if ct.name == "Map":
                        return True
                if ins.op in {
                    "call py_text", "call read_file", "call text_split",
                    "call text_replace", "call text_join", "call int_to_text", "call program_args",
                }:
                    return True
                if ins.op == "+" and len(ins.args) == 2:
                    lt = self._arg_type(ins.args[0], reg_types)
                    rt = self._arg_type(ins.args[1], reg_types)
                    if lt == TEXT or rt == TEXT:
                        return True
        return False

    def _buffer_alloc(self, ins: IRInstruction, types: dict[str, Type]) -> bool:
        if ins.op.startswith("call ") and self.ce.byte_externs.get(ins.op[5:]):
            return True
        if ins.op in {"call text_from_utf8", "call tcp_read_bytes", "call text_slice"}:
            return True
        if ins.op in {"call recv", "call recv_cancel", "call select", "conc.select_take"}:
            t = types.get(ins.result, UNIT)
            return bool(self.ce._message_fields(t))
        return False

    def _rewindable_loops(self, blocks: list[IRBlock], types: dict[str, Type]) -> dict[str, set[str]]:
        """Rewind on back edges only. An exit may still consume the last iteration."""
        plans = {}
        for header, _, members in natural_loops(blocks):
            instructions = [i for b in blocks if b.name in members for i in b.instructions]
            if not any(self._buffer_alloc(i, types) for i in instructions):
                continue
            # Reject loop-carried views, aliases, indirect stores and calls that
            # could retain a pointer. Scalar phis are copied before the rewind.
            if any(i.op == "phi" and (i.result not in types or types[i.result].name in {"Ref", "MutRef"}
                                       or not self.ce._is_heap_free_type(types[i.result]))
                   for i in header.instructions):
                continue
            if any(i.op.startswith(("borrow.", "deref.", "field.set", "index.set", "closure.", "py."))
                   or i.op in {"conc.spawn", "conc.async", "call mutex_set", "call atomic_store"}
                   or (i.op.startswith("call ") and i.op[5:] in self.fn_sigs)
                   for i in instructions):
                continue
            plans[header.name] = members
        return plans

    def _fn_escapes_concurrency(self, fn: IRFunction, blocks: list[IRBlock], reg_types: dict[str, Type]) -> bool:
        for b in blocks:
            for ins in b.instructions:
                if ins.op in {"conc.spawn", "conc.async"}:
                    return True
                if self.ce.uses_concurrency and ins.op == "closure.make" and len(ins.args) > 1:
                    return True
                if ins.op in {"call send", "call mutex_set", "call atomic_store"} and len(ins.args) >= 2:
                    vt = self._resolve(self._arg_type(ins.args[1], reg_types))
                    ch = self._resolve(self._arg_type(ins.args[0], reg_types))
                    if ins.op == "call send" and ch.args and self.ce._message_fields(ch.args[0]):
                        continue
                    if not self.ce._is_heap_free_type(vt):
                        return True
                if self.ce.uses_concurrency and ins.op.startswith("call ") and ins.op[5:] in self.fn_sigs:
                    if any(not self.ce._is_heap_free_type(self._arg_type(a, reg_types)) for a in ins.args):
                        return True
                if ins.op.startswith("call ") and ins.op[5:] in self.ce.pipelines:
                    return True
        return False

    def _emit_assign(self, dst: str, expr_s: str, ty: Type, owned_rhs: bool, ind: str) -> str:
        if self._resolve(ty) != PY_VALUE:
            return f"{ind}{dst} = {expr_s};"
        nxt = self._next_tmp("_pynxt_")
        if owned_rhs:
            return f"{ind}LF_PyValue {nxt} = {expr_s}; Py_XDECREF({dst}); {dst} = {nxt};"
        return f"{ind}LF_PyValue {nxt} = {expr_s}; Py_XINCREF({nxt}); Py_XDECREF({dst}); {dst} = {nxt};"

    def _emit_phi_edge_copies(
        self,
        pred_name: str,
        target_block: IRBlock,
        reg_types: dict[str, Type],
        active_regs: set[str],
        indent: str,
    ) -> list[str]:
        copies: list[tuple[str, str, str, bool]] = []
        for ins in target_block.instructions:
            if ins.op != "phi":
                break
            if not ins.result or ins.result not in active_regs:
                continue
            for arg in ins.args:
                if ":" not in arg:
                    continue
                bname, val = arg.split(":", 1)
                if bname == pred_name and val != "pending":
                    dst_t = reg_types.get(ins.result, INT)
                    if dst_t == UNIT:
                        continue
                    dst_c = self._reg_var(ins.result)
                    # A variable declared on only one CFG predecessor has no
                    # incoming value on the other edge. Its phi is dead unless
                    # later read; use a typed zero for valid C11 in either case.
                    src_c = f"({self.ce.ctype(dst_t)}){{0}}" if val == "None" else self._fmt_arg(val)
                    if dst_c != src_c:
                        copies.append((dst_c, src_c, self.ce.ctype(dst_t), self._resolve(dst_t) == PY_VALUE))
                    break
        if not copies:
            return []
        dst_set = {d for d, _, _, _ in copies}
        needs_staging = len(copies) > 1 and any(s in dst_set for _, s, _, _ in copies)
        if not needs_staging:
            out: list[str] = []
            for d, s, _, is_py in copies:
                if is_py:
                    nxt = self._next_tmp("_phi_")
                    out.append(f"{indent}LF_PyValue {nxt} = {s}; Py_XINCREF({nxt}); Py_XDECREF({d}); {d} = {nxt};")
                else:
                    out.append(f"{indent}{d} = {s};")
            return out
        out = []
        tmps: list[tuple[str, str, bool]] = []
        for d, s, cty, is_py in copies:
            tmp = self._next_tmp("_phi_")
            if is_py:
                out.append(f"{indent}{cty} {tmp} = {s}; Py_XINCREF({tmp});")
            else:
                out.append(f"{indent}{cty} {tmp} = {s};")
            tmps.append((d, tmp, is_py))
        for d, tmp, is_py in tmps:
            if is_py:
                out.append(f"{indent}Py_XDECREF({d}); {d} = {tmp};")
            else:
                out.append(f"{indent}{d} = {tmp};")
        return out

    def _channel_arena(self, elem: Type) -> str:
        return f", {self._bytes_arena}" if self.ce._message_fields(elem) else ""

    def _emit_call(
        self,
        ins: IRInstruction,
        reg_types: dict[str, Type],
        assign_to: str | None,
        ind: str,
    ) -> str:
        cname = ins.args[0] if False else ins.op[5:]
        args = ins.args
        fargs = [self._fmt_arg(a) for a in args]
        if cname == "print":
            if len(args) != 1:
                raise LanFlowError("C11 print expects one argument")
            at = self._resolve(self._arg_type(args[0], reg_types))
            ae = fargs[0]
            if at == PY_VALUE:
                self.ce.uses_python = True
                expr_s = f"lf_py_print({ae})"
            elif at == TEXT:
                expr_s = f'printf("%s\\n", {ae})'
            elif at == FLOAT:
                expr_s = f'printf("%g\\n", {ae})'
            elif at == CHAR:
                expr_s = f'printf("%c\\n", {ae})'
            elif at.name == "UInt64":
                expr_s = f'printf("%llu\\n", (unsigned long long)({ae}))'
            elif at.name in {"UInt8", "UInt16", "UInt32"}:
                expr_s = f'printf("%u\\n", (unsigned)({ae}))'
            else:
                expr_s = f'printf("%d\\n", (int)({ae}))'
        elif cname == "len":
            source_type = self._resolve(self._arg_type(args[0], reg_types))
            expr_s = f"({fargs[0]}).state->len" if source_type.name == "Map" else f"({fargs[0]}).len"
        elif cname == "is_some":
            expr_s = f"({fargs[0]}).is_some"
        elif cname == "$result_error":
            expr_s = f"({fargs[0]}).err"
        elif cname == "is_ok":
            expr_s = f"({fargs[0]}).is_ok"
        elif cname == "map_contains":
            mt = self._resolve(self._arg_type(args[0], reg_types))
            self.ce.ctype(mt)
            kt = TEXT if mt.args[0] == ANY else mt.args[0]
            vt = INT if mt.args[1] == ANY else mt.args[1]
            expr_s = f"lf_map_contains_{self.ce._mangle(kt)}_{self.ce._mangle(vt)}({fargs[0]}, {fargs[1]})"
        elif cname == "map_get":
            mt = self._resolve(self._arg_type(args[0], reg_types))
            self.ce.ctype(mt)
            kt = TEXT if mt.args[0] == ANY else mt.args[0]
            vt = INT if mt.args[1] == ANY else mt.args[1]
            self.ce.ctype(Type("Option", (vt,)))
            expr_s = f"lf_map_get_{self.ce._mangle(kt)}_{self.ce._mangle(vt)}({fargs[0]}, {fargs[1]})"
        elif cname == "some":
            opt_t = self._resolve(reg_types.get(ins.result or "", Type("Option", (self._arg_type(args[0], reg_types),))))
            self.ce.ctype(opt_t)
            inner = INT if opt_t.args[0] == ANY else opt_t.args[0]
            expr_s = f"lf_some_{self.ce._mangle(inner)}({fargs[0]})"
        elif cname == "none":
            opt_t = self._resolve(reg_types.get(ins.result or "", Type("Option", (INT,))))
            self.ce.ctype(opt_t)
            inner = INT if opt_t.args[0] == ANY else opt_t.args[0]
            expr_s = f"lf_none_{self.ce._mangle(inner)}()"
        elif cname == "ok":
            res_t = self._resolve(reg_types.get(ins.result or "", Type("Result", (INT, TEXT))))
            self.ce.ctype(res_t)
            ok_t = INT if res_t.args[0] == ANY else res_t.args[0]
            err_t = TEXT if res_t.args[1] == ANY else res_t.args[1]
            val_e = "0" if ok_t == UNIT else fargs[0]
            expr_s = f"lf_ok_{self.ce._mangle(ok_t)}_{self.ce._mangle(err_t)}({val_e})"
        elif cname == "err":
            res_t = self._resolve(reg_types.get(ins.result or "", Type("Result", (INT, TEXT))))
            self.ce.ctype(res_t)
            ok_t = INT if res_t.args[0] == ANY else res_t.args[0]
            err_t = TEXT if res_t.args[1] == ANY else res_t.args[1]
            expr_s = f"lf_err_{self.ce._mangle(ok_t)}_{self.ce._mangle(err_t)}({fargs[0]})"
        elif cname == "unwrap":
            it = self._resolve(self._arg_type(args[0], reg_types))
            self.ce.ctype(it)
            if it.name == "Option":
                inner = INT if it.args[0] == ANY else it.args[0]
                expr_s = f"lf_unwrap_opt_{self.ce._mangle(inner)}({fargs[0]})"
            elif it.name == "Result":
                ok_t = INT if it.args[0] == ANY else it.args[0]
                err_t = TEXT if it.args[1] == ANY else it.args[1]
                expr_s = f"lf_unwrap_res_{self.ce._mangle(ok_t)}_{self.ce._mangle(err_t)}({fargs[0]})"
            else:
                raise LanFlowError(f"C11 unwrap expects Option or Result, got {it}")
        elif cname == "py_int":
            self.ce.uses_python = True
            expr_s = f"lf_py_as_int({fargs[0]})"
        elif cname == "py_float":
            self.ce.uses_python = True
            expr_s = f"lf_py_as_float({fargs[0]})"
        elif cname == "py_bool":
            self.ce.uses_python = True
            expr_s = f"lf_py_as_bool({fargs[0]})"
        elif cname == "py_text":
            self.ce.uses_python = True
            expr_s = f"lf_py_as_text({self.ce._arena_arg()}, {fargs[0]})"
        elif cname == "py_len":
            self.ce.uses_python = True
            expr_s = f"lf_py_len({fargs[0]})"
        elif cname == "py_from":
            expr_s = self.ce._py_box_expr(self._arg_type(args[0], reg_types), fargs[0])
        elif cname == "channel":
            self.ce.uses_concurrency = True
            ch_t = self._resolve(reg_types.get(ins.result or "", Type("Channel", (INT,))))
            elem = INT if not ch_t.args or ch_t.args[0] == ANY else ch_t.args[0]
            self.ce.ctype(Type("Channel", (elem,)))
            expr_s = f"lf_chan_new_{self.ce._mangle(elem)}({fargs[0]})"
        elif cname == "send":
            self.ce.uses_concurrency = True
            ch_t = self._resolve(self._arg_type(args[0], reg_types))
            elem = INT if not ch_t.args or ch_t.args[0] == ANY else ch_t.args[0]
            self.ce.ctype(Type("Channel", (elem,)))
            expr_s = f"lf_chan_send_{self.ce._mangle(elem)}({fargs[0]}, {fargs[1]})"
        elif cname == "recv":
            self.ce.uses_concurrency = True
            ch_t = self._resolve(self._arg_type(args[0], reg_types))
            elem = INT if not ch_t.args or ch_t.args[0] == ANY else ch_t.args[0]
            self.ce.ctype(Type("Channel", (elem,)))
            expr_s = f"lf_chan_recv_{self.ce._mangle(elem)}({fargs[0]}{self._channel_arena(elem)})"
        elif cname == "recv_cancel":
            self.ce.uses_concurrency = True
            ch_t = self._resolve(self._arg_type(args[0], reg_types))
            elem = INT if not ch_t.args or ch_t.args[0] == ANY else ch_t.args[0]
            self.ce.ctype(Type("Channel", (elem,)))
            expr_s = f"lf_chan_recv_cancel_{self.ce._mangle(elem)}({fargs[0]}, {fargs[1]}{self._channel_arena(elem)})"
        elif cname == "close":
            self.ce.uses_concurrency = True
            ch_t = self._resolve(self._arg_type(args[0], reg_types))
            elem = INT if not ch_t.args or ch_t.args[0] == ANY else ch_t.args[0]
            self.ce.ctype(Type("Channel", (elem,)))
            expr_s = f"lf_chan_close_{self.ce._mangle(elem)}({fargs[0]})"
        elif cname == "select":
            self.ce.uses_concurrency = True
            arg_t = self._resolve(self._arg_type(args[0], reg_types))
            self.ce.ctype(arg_t)
            if arg_t.name == "Array" and arg_t.args and arg_t.args[0].name == "Channel":
                ch_t = arg_t.args[0]
                elem = INT if not ch_t.args or ch_t.args[0] == ANY else ch_t.args[0]
                expr_s = f"lf_chan_select_arr_{self.ce._mangle(elem)}({fargs[0]}{self._channel_arena(elem)})"
            else:
                elem = INT if not arg_t.args or arg_t.args[0] == ANY else arg_t.args[0]
                self.ce.ctype(Type("Channel", (elem,)))
                expr_s = f"lf_chan_select_one_{self.ce._mangle(elem)}({fargs[0]}{self._channel_arena(elem)})"
        elif cname == "mutex":
            self.ce.uses_concurrency = True
            m_t = self._resolve(reg_types.get(ins.result or "", Type("Mutex", (self._arg_type(args[0], reg_types),))))
            elem = INT if not m_t.args or m_t.args[0] == ANY else m_t.args[0]
            self.ce.ctype(Type("Mutex", (elem,)))
            expr_s = f"lf_mutex_new_{self.ce._mangle(elem)}({fargs[0]})"
        elif cname == "lock":
            self.ce.uses_concurrency = True
            m_t = self._resolve(self._arg_type(args[0], reg_types))
            elem = INT if not m_t.args or m_t.args[0] == ANY else m_t.args[0]
            self.ce.ctype(Type("Mutex", (elem,)))
            expr_s = f"lf_mutex_lock_{self.ce._mangle(elem)}({fargs[0]})"
        elif cname == "unlock":
            self.ce.uses_concurrency = True
            m_t = self._resolve(self._arg_type(args[0], reg_types))
            elem = INT if not m_t.args or m_t.args[0] == ANY else m_t.args[0]
            self.ce.ctype(Type("Mutex", (elem,)))
            expr_s = f"lf_mutex_unlock_{self.ce._mangle(elem)}({fargs[0]})"
        elif cname == "mutex_get":
            self.ce.uses_concurrency = True
            m_t = self._resolve(self._arg_type(args[0], reg_types))
            elem = INT if not m_t.args or m_t.args[0] == ANY else m_t.args[0]
            self.ce.ctype(Type("Mutex", (elem,)))
            expr_s = f"lf_mutex_get_{self.ce._mangle(elem)}({fargs[0]})"
        elif cname == "mutex_set":
            self.ce.uses_concurrency = True
            m_t = self._resolve(self._arg_type(args[0], reg_types))
            elem = INT if not m_t.args or m_t.args[0] == ANY else m_t.args[0]
            self.ce.ctype(Type("Mutex", (elem,)))
            expr_s = f"lf_mutex_set_{self.ce._mangle(elem)}({fargs[0]}, {fargs[1]})"
        elif cname == "atomic":
            self.ce.uses_concurrency = True
            a_t = self._resolve(reg_types.get(ins.result or "", Type("Atomic", (self._arg_type(args[0], reg_types),))))
            elem = INT if not a_t.args or a_t.args[0] == ANY else a_t.args[0]
            self.ce.ctype(Type("Atomic", (elem,)))
            expr_s = f"lf_atomic_new_{self.ce._mangle(elem)}({fargs[0]})"
        elif cname == "atomic_load":
            self.ce.uses_concurrency = True
            a_t = self._resolve(self._arg_type(args[0], reg_types))
            elem = INT if not a_t.args or a_t.args[0] == ANY else a_t.args[0]
            self.ce.ctype(Type("Atomic", (elem,)))
            expr_s = f"lf_atomic_load_{self.ce._mangle(elem)}({fargs[0]})"
        elif cname == "atomic_store":
            self.ce.uses_concurrency = True
            a_t = self._resolve(self._arg_type(args[0], reg_types))
            elem = INT if not a_t.args or a_t.args[0] == ANY else a_t.args[0]
            self.ce.ctype(Type("Atomic", (elem,)))
            expr_s = f"lf_atomic_store_{self.ce._mangle(elem)}({fargs[0]}, {fargs[1]})"
        elif cname == "atomic_add":
            self.ce.uses_concurrency = True
            a_t = self._resolve(self._arg_type(args[0], reg_types))
            elem = INT if not a_t.args or a_t.args[0] == ANY else a_t.args[0]
            self.ce.ctype(Type("Atomic", (elem,)))
            expr_s = f"lf_atomic_add_{self.ce._mangle(elem)}({fargs[0]}, {fargs[1]})"
        elif cname == "cancel_token":
            self.ce.uses_concurrency = True
            expr_s = "lf_cancel_token_new()"
        elif cname == "cancel":
            self.ce.uses_concurrency = True
            expr_s = f"lf_cancel({fargs[0]})"
        elif cname == "is_cancelled":
            self.ce.uses_concurrency = True
            expr_s = f"lf_is_cancelled({fargs[0]})"
        elif cname == "file_cap":
            expr_s = "0"
        elif cname == "read_file":
            self.ce.uses_stdlib_file = True
            self.ce.ctype(Type("Result", (TEXT, TEXT)))
            expr_s = f"lf_read_file({fargs[0]}, {fargs[1]}, {self.ce._arena_arg()})"
        elif cname == "write_file":
            self.ce.uses_stdlib_file = True
            self.ce.ctype(Type("Result", (UNIT, TEXT)))
            expr_s = f"lf_write_file({fargs[0]}, {fargs[1]}, {fargs[2]}, {self.ce._arena_arg()})"
        elif cname == "text_contains":
            self.ce.uses_stdlib_text = True
            expr_s = f"lf_text_contains({fargs[0]}, {fargs[1]})"
        elif cname == "text_len":
            self.ce.uses_text_bytes = True
            expr_s = f"lf_text_len({fargs[0]})"
        elif cname == "text_byte_at":
            self.ce.uses_text_bytes = True
            expr_s = f"lf_text_byte_at({fargs[0]}, {fargs[1]})"
        elif cname == "text_slice":
            self.ce.uses_text_bytes = True
            self.ce.uses_text_slice = True
            expr_s = f"lf_text_slice({self._bytes_arena}, {fargs[0]}, {fargs[1]}, {fargs[2]})"
        elif cname == "text_split":
            self.ce.uses_stdlib_text = True
            self.ce.ctype(Type("Array", (TEXT,)))
            expr_s = f"lf_text_split({self.ce._arena_arg()}, {fargs[0]}, {fargs[1]})"
        elif cname == "text_replace":
            self.ce.uses_stdlib_text = True
            expr_s = f"lf_text_replace({self.ce._arena_arg()}, {fargs[0]}, {fargs[1]}, {fargs[2]})"
        elif cname == "text_join":
            self.ce.uses_stdlib_text = True
            self.ce.ctype(Type("Array", (TEXT,)))
            expr_s = f"lf_text_join({self.ce._arena_arg()}, {fargs[0]}, {fargs[1]})"
        elif cname == "int_to_text":
            self.ce.uses_stdlib_text = True
            expr_s = f"lf_int_to_text({self.ce._arena_arg()}, {fargs[0]})"
        elif cname == "program_args":
            self.ce.uses_program_args = True
            self.ce.ctype(Type("Array", (TEXT,)))
            expr_s = f"lf_program_args({self.ce._arena_arg()})"
        elif cname == "text_from_utf8":
            expr_s = f"lf_text_from_utf8({self._bytes_arena}, {fargs[0]})"
        elif cname == "tcp_read_bytes":
            expr_s = f"lf_tcp_read_bytes({fargs[0]}, {fargs[1]}, {self._bytes_arena}, 0, NULL)"
        elif cname in NATIVE_BUILTINS:
            extra = ", 0, NULL" if cname in SUSPENDING_TCP else ""
            expr_s = f"lf_{cname}({', '.join(fargs)}{extra})"
        else:
            if cname in self.ce.pipelines:
                self.ce.uses_concurrency = True
                self.ce.used_pipelines.add(cname)
            if cname in {"spawn", "await"}:
                raise LanFlowError(f"C11 backend does not support {cname}")
            if cname in self.ce.byte_externs:
                if self.ce.byte_externs[cname]:
                    fargs.append(self._bytes_arena)
                expr_s = f"lf_cabi_{cname}({', '.join(fargs)})"
            else:
                expr_s = f"{cname}({', '.join(fargs)})"
        returns_owned_py = (cname == "py_from") or (cname in self.fn_sigs and self._resolve(self.fn_sigs[cname][1]) == PY_VALUE)
        if assign_to is not None:
            if returns_owned_py:
                nxt = self._next_tmp("_pynxt_")
                return f"{ind}LF_PyValue {nxt} = {expr_s}; Py_XDECREF({assign_to}); {assign_to} = {nxt};"
            return f"{ind}{assign_to} = {expr_s};"
        if returns_owned_py:
            return f"{ind}Py_XDECREF({expr_s});"
        return f"{ind}{expr_s};"

    @staticmethod
    def _array_period(values):
        """Bound emitted C size for repeated, already evaluated SSA operands."""
        n = len(values)
        if n > 256:
            for width in range(1, min(64, n // 2) + 1):
                if n % width == 0 and values[width] == values[0] and values[:width] * (n // width) == values:
                    return width
        return n

    def _stage_batch(self, instructions, start, reg_types, active_regs, uses, ind):
        """Return the exclusive end, success label and C fast path for adjacent channel calls."""
        first = instructions[start]
        if first.op not in {"call send", "call recv"}:
            return None
        channel = first.args[0]
        if self._resolve(self._arg_type(channel, reg_types)) != Type("Channel", (INT,)):
            return None
        ch = self._fmt_arg(channel)
        if first.op == "call send":
            values = []
            for candidate in instructions[start:start + 16]:
                if candidate.op != first.op or candidate.args[0] != channel:
                    break
                values.append(self._fmt_arg(candidate.args[1]))
            if len(values) < 2:
                return None
            label = self._next_tmp("_lf_batch_sent_")
            array = "(const int32_t[]){" + ", ".join(values) + "}"
            call = f"lf_chan_try_send_batch_Int32({ch}, {array}, {len(values)})"
            return start + len(values), label, [f"{ind}if ({call}) goto {label};"]

        # A let binding can add one move between receives. Replay only direct
        # copies of the preceding result, preserving the scalar resumption path.
        cursor = start
        destinations = []
        while cursor < len(instructions) and len(destinations) < 16:
            call = instructions[cursor]
            if call.op != first.op or call.args != first.args:
                break
            targets = [call.result]
            cursor += 1
            if cursor < len(instructions):
                move = instructions[cursor]
                if move.op == "move" and move.args == (call.result,) and move.result != channel:
                    # The fast path inlines the copy. Other readers, including
                    # phi nodes, still need the original frame slot.
                    if uses[call.result] == 1:
                        targets.clear()
                    targets.append(move.result)
                    cursor += 1
            destinations.append([reg for reg in targets if reg in active_regs])
        count = len(destinations)
        if count < 2:
            return None
        label = self._next_tmp("_lf_batch_received_")
        lines = [f"{ind}{{", f"{ind}    int32_t values[{count}];",
                 f"{ind}    if (lf_chan_try_recv_batch_Int32({ch}, values, {count})) {{"]
        for offset, targets in enumerate(destinations):
            for reg in targets:
                lines.append(f"{ind}        {self._reg_var(reg)} = values[{offset}];")
        lines.extend([f"{ind}        goto {label};", f"{ind}    }}", f"{ind}}}"])
        return cursor, label, lines

    def _emit_function(self, fn: IRFunction) -> tuple[str | None, list[str]]:
        reg_types = self._infer_fn_types(fn)
        is_task = bool(getattr(fn, "is_task", False))
        task_kind = getattr(fn, "task_kind", "")
        is_conc_task = is_task and task_kind in {"spawn", "async", "stage"}
        is_stackless = is_conc_task and (fn.name in self.stackless_tasks)
        is_closure = is_task and task_kind == "closure"
        is_stage = is_task and task_kind == "stage"
        # Only stages retry briefly. A blocked consumer may share its worker with the producer.
        channel_retries = "LF_STAGE_RETRIES" if is_stage else "0"
        ret_t = self._resolve(_parse_type_str(fn.return_type))
        ret_ctype = self.ce.ctype(ret_t)
        fut_elem_t = self._resolve(_parse_type_str(getattr(fn, "fut_elem_type", "Unit"))) if (is_task and task_kind == "async") else UNIT
        fut_tag = self.ce._mangle(fut_elem_t) if (is_task and task_kind == "async") else ""
        if is_task and task_kind == "async":
            self.ce.ctype(Type("Future", (fut_elem_t,)))
        param_strs = []
        param_type_objs = []
        for pname, ptype in fn.params:
            pt = self._resolve(_parse_type_str(ptype))
            param_type_objs.append(pt)
            param_strs.append(f"{self.ce._param_ctype(pt)} {pname}")
        task_storage = "static inline" if is_stage else "static"
        if is_closure:
            sig_params = ", ".join(["void *_raw"] + param_strs)
            proto = f"static {ret_ctype} {fn.name}({sig_params});"
        else:
            if not is_task and fn.name == "main" and self.ce.uses_program_args and not param_strs:
                sig_params = "int _lf_main_argc, char **_lf_main_argv"
            else:
                sig_params = ", ".join(param_strs) or "void"
            if is_stackless:
                proto = f"{task_storage} int {fn.name}(void *_raw);"
            else:
                proto = f"{task_storage} void {fn.name}(void *_raw);" if is_task else f"{ret_ctype} {fn.name}({sig_params});"

        stage_finish = []
        if is_stage:
            frame = "_f->" if is_stackless else ""
            for (param, _), pt in zip(fn.params, param_type_objs):
                if param in fn.stage_outputs:
                    stage_finish.append(f"lf_chan_close_{self.ce._mangle(pt.args[0])}({frame}{param});")
            stage_finish.append(f"lf_wait_group_done({frame}_lf_pipeline_group);")
        blocks = self._reachable_blocks(fn)
        block_map = {b.name: b for b in blocks}

        soa_plans = getattr(fn, "soa_arrays", {})
        stack_arrays = getattr(fn, "stack_arrays", set())
        soa_meta: dict[int, dict] = {}
        soa_alias_to_plan: dict[str, int] = {}
        soa_elem_info: dict[str, tuple[int, str]] = {}
        elided_rec_plan: dict[str, int] = {}
        field_read_regs = {ins.args[0] for b in blocks for ins in b.instructions if ins.op == "field.get" and ins.args}
        for idx_s, (root_reg, plan) in enumerate(soa_plans.items(), 1):
            soa_meta[idx_s] = plan
            for alias in plan["aliases"]:
                soa_alias_to_plan[alias] = idx_s
            for copy, root in plan["element_copies"].items():
                if copy in field_read_regs:
                    field_read_regs.add(root)
            for ereg in plan["elem_loads"]:
                soa_elem_info[ereg] = (idx_s, self._next_tmp("_soa_idx_") if ereg in field_read_regs else "")
            for copy, root in plan["element_copies"].items():
                soa_elem_info[copy] = soa_elem_info[root]
            for rreg in plan["elide_records"]:
                elided_rec_plan[rreg] = idx_s

        pinned: set[str] = set()
        read_regs: set[str] = set()
        jump_targets: set[str] = set()
        for b in blocks:
            for ins in b.instructions:
                if ins.op in {"borrow.var", "borrow.field", "borrow.index", "field.set", "index.set", "index.set_unchecked"} and ins.args:
                    if ins.args[0].startswith("%"):
                        pinned.add(ins.args[0])
                if ins.op == "jump" and ins.args:
                    jump_targets.add(ins.args[0])
                elif ins.op == "br_if":
                    for tgt in ins.args[1:3]:
                        jump_targets.add(tgt)
                if ins.op == "record.make" and ins.result in elided_rec_plan:
                    used = set(soa_meta[elided_rec_plan[ins.result]]["used_fields"])
                    for i in range(1, len(ins.args), 2):
                        if ins.args[i] in used and ins.args[i + 1].startswith("%"):
                            read_regs.add(ins.args[i + 1])
                    continue
                if ins.op == "move" and (ins.result in soa_alias_to_plan or ins.result in soa_elem_info):
                    continue
                if ins.op == "array.make" and ins.result in soa_plans:
                    for v_arg in ins.args[1:]:
                        if v_arg.startswith("%") and v_arg not in elided_rec_plan:
                            read_regs.add(v_arg)
                    continue
                if ins.op == "call len" and ins.args and ins.args[0] in soa_alias_to_plan:
                    continue
                if ins.op in {"index.get", "index.get_unchecked"} and ins.result in soa_elem_info:
                    if len(ins.args) >= 2 and ins.args[1].startswith("%"):
                        read_regs.add(ins.args[1])
                    continue
                if ins.op == "field.get" and ins.args and ins.args[0] in soa_elem_info:
                    continue
                if ins.op == "phi":
                    continue
                for a in ins.args:
                    val = a
                    if val.startswith("%"):
                        read_regs.add(val)
        # Phi chains created for branch-local variables can be entirely dead.
        # Trace them only from real consumers so C11 does not declare and set
        # unused temporaries (and so dead incoming edges stay dead).
        changed = True
        while changed:
            changed = False
            for b in blocks:
                for ins in b.instructions:
                    if ins.op != "phi" or ins.result not in read_regs | pinned:
                        continue
                    for arg in ins.args:
                        val = arg.split(":", 1)[1] if ":" in arg else arg
                        if val.startswith("%") and val not in read_regs:
                            read_regs.add(val)
                            changed = True
        active_regs = read_regs | pinned

        self.ce.current_return = ret_t
        cap_params = [self._resolve(_parse_type_str(ct)) for _, ct in getattr(fn, "capture_params", [])]
        # Buffer operations may allocate, but can suspend safely
        # when the arena lives in the coroutine frame instead of the C stack.
        allocates_bytes = any(
            self._buffer_alloc(ins, reg_types) for b in blocks for ins in b.instructions
        )
        arena_safe = (
            not is_closure
            and not self._fn_escapes_concurrency(fn, blocks, reg_types)
            and self.ce._is_heap_free_type(ret_t)
            and self.ce._is_heap_free_type(fut_elem_t)
            and all(self.ce._is_arena_safe_param_type(pt) for pt in param_type_objs)
            and all(self.ce._is_arena_safe_param_type(ct) for ct in cap_params)
        )
        frame_arena = arena_safe and is_stackless and allocates_bytes
        self.ce.use_local_arena = arena_safe and not is_stackless and (
            allocates_bytes or self._fn_uses_arena_ops(fn, blocks, reg_types)
        )
        # Column storage is private even if the enclosing function returns
        # heap data. Do not put unrelated escaping allocations in this arena.
        heap_columns = any(not p["stack_storage"] and p["used_fields"] for p in soa_plans.values())
        has_local_arena = self.ce.use_local_arena or heap_columns
        self.ce.arena_needed = heap_columns
        self._bytes_arena = "NULL"
        if frame_arena:
            self.ce.any_arena_used = True
            self._bytes_arena = "&_f->_bytes_arena"
        elif allocates_bytes:
            self._bytes_arena = self.ce._arena_arg()

        prev_reg_prefix = self._reg_prefix
        self._reg_prefix = "_f->_s_" if is_stackless else "_s_"
        coro_states: list[tuple[int, str]] = []
        select_link_count = 0
        defined_vars: dict[str, Type] = {}
        py_reg_set: set[str] = set()
        for b in blocks:
            for ins in b.instructions:
                if ins.result and ins.result in active_regs and self._resolve(reg_types.get(ins.result, INT)) == PY_VALUE:
                    if not (ins.op == "move" and ins.result in soa_alias_to_plan):
                        py_reg_set.add(ins.result)
        py_cleanup_vars = [self._reg_var(r) for r in sorted(py_reg_set)]
        extra_decls: list[str] = []
        elided_rec_fields: dict[str, dict[str, str]] = {}
        body_lines: list[str] = []
        ind = "    "
        for sid, plan in soa_meta.items():
            rdecl = self.ce.records[plan["record"]]
            f_ctypes = {f.name: self.ce.ctype(self.ce._resolve_type(f.type_name)) for f in rdecl.fields}
            for fld in plan["used_fields"]:
                cty = f_ctypes[fld]
                if plan["stack_storage"]:
                    extra_decls.append(f"{ind}{cty} _soa_{sid}_{fld}[{plan['length']}] = {{0}};")
                else:
                    extra_decls.append(f"{ind}{cty} * restrict _soa_{sid}_{fld} = NULL;")
        for _, idx_cvar in dict.fromkeys(soa_elem_info.values()):
            if idx_cvar:
                extra_decls.append(f"{ind}int32_t {idx_cvar} = 0;")

        rewinds = self._rewindable_loops(blocks, reg_types) if self._bytes_arena != "NULL" else {}
        mark_prefix = "_f->" if frame_arena else ""
        if not frame_arena:
            for header in rewinds:
                extra_decls.append(f"{ind}LFArenaMark _mark_{header};")

        def emit_edge(pred, target, indent):
            body_lines.extend(self._emit_phi_edge_copies(pred, block_map[target], reg_types, active_regs, indent))
            if target in rewinds and pred in rewinds[target]:
                body_lines.append(f"{indent}lf_arena_rewind({self._bytes_arena}, {mark_prefix}_mark_{target});")
            body_lines.append(f"{indent}goto _bb_{target};")

        batch_enabled = is_stackless and is_stage and not self.debug_info
        if batch_enabled:
            uses = Counter(
                arg.split(":", 1)[-1] if ins.op == "phi" else arg
                for block in blocks for ins in block.instructions for arg in ins.args
            )

        last_dbg_line = None
        for b in blocks:
            if b.name in jump_targets:
                body_lines.append(f"_bb_{b.name}:;")
            if b.name in rewinds:
                body_lines.append(f"{ind}{mark_prefix}_mark_{b.name} = lf_arena_mark({self._bytes_arena});")
            # A successful batch skips the existing scalar suspension points.
            batch_end = -1
            batch_label = None
            batch_guard = "#ifndef LF_DISABLE_STAGE_BATCH"
            for index, ins in enumerate(b.instructions):
                if index == batch_end:
                    body_lines.extend([batch_guard, f"{batch_label}:;", "#endif"])
                if batch_enabled and index >= batch_end:
                    batch = self._stage_batch(b.instructions, index, reg_types, active_regs, uses, ind)
                    if batch:
                        batch_end, batch_label, fast_path = batch
                        batch_guard = "#ifndef LF_DISABLE_STAGE_BATCH"
                        if ins.op == "call recv":
                            batch_guard = ("#if !defined(LF_DISABLE_STAGE_BATCH) && "
                                           "(defined(_WIN32) || defined(LF_ENABLE_STAGE_RECV_BATCH))")
                        body_lines.extend([batch_guard, *fast_path, "#endif"])
                if self.debug_info and getattr(ins, "span", None) is not None and ins.span.line != last_dbg_line:
                    body_lines.append(f'#line {ins.span.line} "{self.dbg_file}"')
                    last_dbg_line = ins.span.line
                op, res, args = ins.op, ins.result, ins.args
                if op == "phi":
                    if res and res in active_regs and reg_types.get(res, INT) != UNIT:
                        defined_vars[res] = reg_types.get(res, INT)
                    continue
                if op == "param":
                    if res and res in active_regs and reg_types.get(res, INT) != UNIT:
                        defined_vars[res] = reg_types[res]
                        rvar = self._reg_var(res)
                        src_param = f"_f->{args[0]}" if is_stackless else args[0]
                        body_lines.append(f"{ind}{rvar} = {src_param};")
                        if self._resolve(reg_types[res]) == PY_VALUE:
                            body_lines.append(f"{ind}Py_XINCREF({rvar});")
                    continue
                if op == "jump":
                    tgt = args[0]
                    emit_edge(b.name, tgt, ind)
                    continue
                if op == "br_if":
                    cond = self._fmt_arg(args[0])
                    then_b, else_b = args[1], args[2]
                    body_lines.append(f"{ind}if ({cond}) {{")
                    emit_edge(b.name, then_b, ind + "    ")
                    body_lines.append(f"{ind}}} else {{")
                    emit_edge(b.name, else_b, ind + "    ")
                    body_lines.append(f"{ind}}}")
                    continue
                if op == "ret":
                    val = args[0] if args else "unit"
                    if is_conc_task:
                        fut_ref = "_f->_fut" if is_stackless else "_fut"
                        if task_kind == "async":
                            if fut_elem_t == UNIT or val == "unit":
                                for pv in reversed(py_cleanup_vars):
                                    body_lines.append(f"{ind}Py_XDECREF({pv});")
                                body_lines.append(f"{ind}lf_future_complete_{fut_tag}({fut_ref}, 0);")
                            else:
                                fval = self._fmt_arg(val)
                                if fut_elem_t == PY_VALUE:
                                    ftmp = self._next_tmp("_fret_")
                                    body_lines.append(f"{ind}LF_PyValue {ftmp} = {fval}; Py_XINCREF({ftmp});")
                                    fval = ftmp
                                elif py_cleanup_vars:
                                    ftmp = self._next_tmp("_fret_")
                                    body_lines.append(f"{ind}{self.ce._field_ctype(fut_elem_t)} {ftmp} = {fval};")
                                    fval = ftmp
                                for pv in reversed(py_cleanup_vars):
                                    body_lines.append(f"{ind}Py_XDECREF({pv});")
                                body_lines.append(f"{ind}lf_future_complete_{fut_tag}({fut_ref}, {fval});")
                        else:
                            for pv in reversed(py_cleanup_vars):
                                body_lines.append(f"{ind}Py_XDECREF({pv});")
                        if has_local_arena and self.ce.arena_needed:
                            body_lines.append(f"{ind}lf_arena_free(&_arena);")
                        if frame_arena:
                            body_lines.append(f"{ind}lf_arena_free(&_f->_bytes_arena);")
                        body_lines.extend(f"{ind}{line}" for line in stage_finish)
                        body_lines.append(f"{ind}return 0;" if is_stackless else f"{ind}return;")
                    elif ret_t == UNIT or val == "unit":
                        for pv in reversed(py_cleanup_vars):
                            body_lines.append(f"{ind}Py_XDECREF({pv});")
                        if not is_task and fn.name == "main" and self.ce.uses_concurrency:
                            body_lines.append(f"{ind}lf_runtime_join_all();")
                        if has_local_arena and self.ce.arena_needed:
                            body_lines.append(f"{ind}lf_arena_free(&_arena);")
                        body_lines.append(f"{ind}return;")
                    else:
                        fval = self._fmt_arg(val)
                        is_py_ret = self._resolve(ret_t) == PY_VALUE
                        needs_tmp = (
                            is_py_ret
                            or bool(py_cleanup_vars)
                            or (has_local_arena and self.ce.arena_needed)
                            or (not is_task and fn.name == "main" and self.ce.uses_concurrency)
                        )
                        if needs_tmp:
                            rtmp = self._next_tmp("_ret_")
                            body_lines.append(f"{ind}{ret_ctype} {rtmp} = {fval};")
                            if is_py_ret:
                                body_lines.append(f"{ind}Py_XINCREF({rtmp});")
                            for pv in reversed(py_cleanup_vars):
                                body_lines.append(f"{ind}Py_XDECREF({pv});")
                            if not is_task and fn.name == "main" and self.ce.uses_concurrency:
                                body_lines.append(f"{ind}lf_runtime_join_all();")
                            if has_local_arena and self.ce.arena_needed:
                                body_lines.append(f"{ind}lf_arena_free(&_arena);")
                            body_lines.append(f"{ind}return {rtmp};")
                        else:
                            body_lines.append(f"{ind}return {fval};")
                    continue
                if op == "field.set":
                    tt = self._resolve(self._arg_type(args[0], reg_types))
                    sep = "->" if _is_ref_type(tt) else "."
                    body_lines.append(f"{ind}{self._fmt_arg(args[0])}{sep}{args[1]} = {self._fmt_arg(args[2])};")
                    continue
                if op in {"index.set", "index.set_unchecked"}:
                    ct = self._resolve(self._arg_type(args[0], reg_types))
                    self.ce.ctype(ct)
                    ce_s, ie_s, ve_s = self._fmt_arg(args[0]), self._fmt_arg(args[1]), self._fmt_arg(args[2])
                    if ct.name == "Array" and ct.args:
                        elem = INT if ct.args[0] == ANY else ct.args[0]
                        if op == "index.set_unchecked":
                            body_lines.append(f"{ind}({ce_s}).data[{ie_s}] = {ve_s};")
                        else:
                            body_lines.append(f"{ind}lf_arr_set_{self.ce._mangle(elem)}({ce_s}, {ie_s}, {ve_s});")
                    elif ct.name == "Map" and len(ct.args) == 2:
                        kt = TEXT if ct.args[0] == ANY else ct.args[0]
                        vt = INT if ct.args[1] == ANY else ct.args[1]
                        arena = self.ce._arena_arg()
                        body_lines.append(f"{ind}lf_map_set_{self.ce._mangle(kt)}_{self.ce._mangle(vt)}({arena}, {ce_s}, {ie_s}, {ve_s});")
                    else:
                        raise LanFlowError(f"C11 index assignment only supports Array<T> or Map<K,V>, got {ct}")
                    continue
                if op == "deref.set":
                    body_lines.append(f"{ind}*({self._fmt_arg(args[0])}) = {self._fmt_arg(args[1])};")
                    continue
                if op == "py.setitem":
                    kt = self._arg_type(args[1], reg_types)
                    vt = self._arg_type(args[2], reg_types)
                    body_lines.append(
                        f"{ind}lf_py_setitem({self._fmt_arg(args[0])}, {self.ce._py_box_expr(kt, self._fmt_arg(args[1]))}, {self.ce._py_box_expr(vt, self._fmt_arg(args[2]))});"
                    )
                    continue

                if op == "record.make" and res in elided_rec_plan:
                    elided_rec_fields[res] = {args[i]: args[i + 1] for i in range(1, len(args), 2)}
                    continue
                if op == "move" and (res in soa_alias_to_plan or res in soa_elem_info):
                    continue
                if op == "array.make" and res in soa_plans:
                    sid = soa_alias_to_plan[res]
                    plan = soa_meta[sid]
                    n_elems = plan["length"]
                    fields = plan["used_fields"]
                    if not fields:
                        continue
                    if not plan["stack_storage"]:
                        # A single allocation. C lays out each column with its
                        # natural alignment, including padding after odd lengths.
                        rdecl = self.ce.records[plan["record"]]
                        types = {f.name: self.ce.ctype(self.ce._resolve_type(f.type_name)) for f in rdecl.fields}
                        arena = "&_arena"
                        slab = f"_soa_block_{sid}"
                        # Reuse private storage across loop iterations unless
                        # an arena rewind can invalidate it.
                        guard = "" if rewinds else f"if (!_soa_{sid}_{fields[0]}) "
                        body_lines.append(f"{ind}{guard}{{ struct {{")
                        for fld in fields:
                            body_lines.append(f"{ind}    {types[fld]} col_{fld}[{n_elems}];")
                        body_lines.append(f"{ind}}} *{slab} = lf_arena_alloc({arena}, sizeof(*{slab}));")
                        for fld in fields:
                            body_lines.append(f"{ind}_soa_{sid}_{fld} = {slab}->col_{fld};")
                        body_lines.append(f"{ind}}}")
                    period = self._array_period(args[1:])
                    if period < n_elems:
                        body_lines.append(f"{ind}for (int32_t _base = 0; _base < {n_elems}; _base += {period}) {{")
                    for k, v_arg in enumerate(args[1:1 + period]):
                        pos = f"_base + {k}" if period < n_elems else str(k)
                        for fld in fields:
                            if v_arg in elided_rec_fields:
                                value = self._fmt_arg(elided_rec_fields[v_arg][fld])
                            else:
                                value = f"({self._fmt_arg(v_arg)}).{fld}"
                            body_lines.append(f"{ind}_soa_{sid}_{fld}[{pos}] = {value};")
                    if period < n_elems:
                        body_lines.append(f"{ind}}}")
                    continue
                if op in {"index.get", "index.get_unchecked"} and res in soa_elem_info:
                    sid, idx_cvar = soa_elem_info[res]
                    n_elems = soa_meta[sid]["length"]
                    if op == "index.get_unchecked":
                        if idx_cvar:
                            body_lines.append(f"{ind}{idx_cvar} = {self._fmt_arg(args[1])};")
                    else:
                        self.uses_check_idx = True
                        if idx_cvar:
                            body_lines.append(f"{ind}{idx_cvar} = lf_check_idx({self._fmt_arg(args[1])}, {n_elems});")
                        else:
                            body_lines.append(f"{ind}(void)lf_check_idx({self._fmt_arg(args[1])}, {n_elems});")
                    continue

                res_t = reg_types.get(res or "", INT)
                keep_res = bool(res and res in active_regs and res_t != UNIT)
                dst = self._reg_var(res) if keep_res else None
                if keep_res and res:
                    defined_vars[res] = res_t

                if op == "call len" and args and args[0] in soa_alias_to_plan:
                    if dst:
                        n_elems = soa_meta[soa_alias_to_plan[args[0]]]["length"]
                        body_lines.append(f"{ind}{dst} = {n_elems};")
                    continue
                if op == "field.get" and args and args[0] in soa_elem_info:
                    if dst:
                        sid, idx_cvar = soa_elem_info[args[0]]
                        body_lines.append(f"{ind}{dst} = _soa_{sid}_{args[1]}[{idx_cvar}];")
                    continue

                if op.startswith("call "):
                    cname = op[5:]
                    if is_stackless and cname == "recv_cancel":
                        self.ce.uses_concurrency = True
                        channel_type = self._resolve(self._arg_type(args[0], reg_types))
                        elem = INT if not channel_type.args or channel_type.args[0] == ANY else channel_type.args[0]
                        self.ce.ctype(Type("Channel", (elem,)))
                        option_type = self.ce.ctype(Type("Option", (elem,)))
                        tag = self.ce._mangle(elem)
                        st_id = len(coro_states) + 1
                        label = f"_coro_resume_{st_id}"
                        coro_states.append((st_id, label))
                        ch, tok = (self._fmt_arg(arg) for arg in args)
                        body_lines.extend([f"{ind}_f->_state = {st_id};", f"{label}:; {{"])
                        out = dst
                        if not out:
                            out = f"_ignored_cancel_{st_id}"
                            body_lines.append(f"{ind}    {option_type} {out};")
                        body_lines.append(
                            f"{ind}    if (lf_chan_park_recv_cancel_{tag}({ch}, {tok}, &_f->_cancel_waiter, "
                            f"{fn.name}, _f, &{out}{self._channel_arena(elem)})) return 1;"
                        )
                        body_lines.append(f"{ind}}}")
                        continue
                    if is_stackless and cname == "recv":
                        self.ce.uses_concurrency = True
                        ch_t = self._resolve(self._arg_type(args[0], reg_types))
                        elem = INT if not ch_t.args or ch_t.args[0] == ANY else ch_t.args[0]
                        self.ce.ctype(Type("Channel", (elem,)))
                        ctag = self.ce._mangle(elem)
                        ch_s = self._fmt_arg(args[0])
                        st_id = len(coro_states) + 1
                        r_lbl = f"_coro_resume_{st_id}"
                        coro_states.append((st_id, r_lbl))
                        if dst:
                            body_lines.append(f"{ind}_f->_state = {st_id};")
                            body_lines.append(f"{r_lbl}:;")
                            body_lines.append(f"{ind}if (!lf_chan_try_recv_{ctag}({ch_s}, &{dst}{self._channel_arena(elem)})) {{")
                            body_lines.append(f"{ind}    int _got_{st_id} = 0;")
                            body_lines.append(f"{ind}    if (lf_chan_park_recv_{ctag}({ch_s}, &_f->_waiter, {fn.name}, _f, &{dst}, &_got_{st_id}, {channel_retries}{self._channel_arena(elem)})) return 1;")
                            body_lines.append(f"{ind}    if (!_got_{st_id}) goto {r_lbl};")
                            body_lines.append(f"{ind}}}")
                        else:
                            c_elem = self.ce._field_ctype(elem)
                            body_lines.append(f"{ind}_f->_state = {st_id};")
                            body_lines.append(f"{r_lbl}:; {{")
                            body_lines.append(f"{ind}    {c_elem} _ign_{st_id} = {{0}};")
                            body_lines.append(f"{ind}    if (!lf_chan_try_recv_{ctag}({ch_s}, &_ign_{st_id}{self._channel_arena(elem)})) {{")
                            body_lines.append(f"{ind}        int _got_{st_id} = 0;")
                            body_lines.append(f"{ind}        if (lf_chan_park_recv_{ctag}({ch_s}, &_f->_waiter, {fn.name}, _f, &_ign_{st_id}, &_got_{st_id}, {channel_retries}{self._channel_arena(elem)})) return 1;")
                            body_lines.append(f"{ind}        if (!_got_{st_id}) goto {r_lbl};")
                            body_lines.append(f"{ind}    }}")
                            body_lines.append(f"{ind}}}")
                        continue
                    if is_stackless and cname == "send":
                        self.ce.uses_concurrency = True
                        ch_t = self._resolve(self._arg_type(args[0], reg_types))
                        elem = INT if not ch_t.args or ch_t.args[0] == ANY else ch_t.args[0]
                        self.ce.ctype(Type("Channel", (elem,)))
                        ctag = self.ce._mangle(elem)
                        ch_s = self._fmt_arg(args[0])
                        val_s = self._fmt_arg(args[1])
                        st_id = len(coro_states) + 1
                        r_lbl = f"_coro_resume_{st_id}"
                        coro_states.append((st_id, r_lbl))
                        body_lines.append(f"{ind}_f->_state = {st_id};")
                        body_lines.append(f"{r_lbl}:;")
                        body_lines.append(f"{ind}if (!lf_chan_try_send_{ctag}({ch_s}, {val_s})) {{")
                        body_lines.append(f"{ind}    if (lf_chan_park_send_{ctag}({ch_s}, &_f->_waiter, {fn.name}, _f, {val_s}, {channel_retries})) return 1;")
                        body_lines.append(f"{ind}}}")
                        continue
                    if is_stackless and cname == "sleep_ms":
                        st_id = len(coro_states) + 1
                        resume_label = f"_coro_resume_{st_id}"
                        coro_states.append((st_id, resume_label))
                        body_lines.append(f"{ind}_f->_state = {st_id};")
                        body_lines.append(f"{ind}if (lf_sleep_ms_park({self._fmt_arg(args[0])}, &_f->_waiter, {fn.name}, _f)) return 1;")
                        body_lines.append(f"{resume_label}:;")
                        continue
                    if is_stackless and cname in REACTOR_TCP:
                        st_id = len(coro_states) + 1
                        resume_label = f"_coro_resume_{st_id}"
                        coro_states.append((st_id, resume_label))
                        body_lines.append(f"{ind}_f->_state = {st_id};")
                        body_lines.append(f"{resume_label}:; {{")
                        body_lines.append(f"{ind}    int _wouldblock_{st_id} = 0;")
                        call_args = ", ".join(self._fmt_arg(arg) for arg in args)
                        if cname == "tcp_read_bytes":
                            call_args += f", {self._bytes_arena}"
                        if cname == "tcp_connect":
                            call = f"lf_tcp_connect_poll(&_f->_connect, {call_args}, &_wouldblock_{st_id})"
                        else:
                            call = f"lf_{cname}({call_args}, 1, &_wouldblock_{st_id})"
                        assign = f"{dst} = " if dst else "(void)"
                        body_lines.append(f"{ind}    {assign}{call};")
                        body_lines.append(f"{ind}    if (_wouldblock_{st_id}) {{")
                        if cname == "tcp_connect":
                            body_lines.append(f"{ind}        lf_reactor_register(0, 0, _f->_connect.fd, LF_WRITE_EVENT, &_f->_waiter, {fn.name}, _f);")
                            body_lines.append(f"{ind}        return 1;")
                        else:
                            park = "lf_net_park_write" if cname in {"tcp_write", "tcp_write_bytes"} else "lf_net_park_read"
                            body_lines.append(f"{ind}        if ({park}({self._fmt_arg(args[0])}, &_f->_waiter, {fn.name}, _f)) return 1;")
                            body_lines.append(f"{ind}        goto {resume_label};")
                        body_lines.append(f"{ind}    }}")
                        body_lines.append(f"{ind}}}")
                        continue
                    body_lines.append(self._emit_call(ins, reg_types, dst, ind))
                    continue

                if op == "parallel.release":
                    # LLVM heap ownership does not apply to the C runtime.
                    continue
                if op == "conc.spawn":
                    self.ce.uses_concurrency = True
                    tname = args[0]
                    cap_args = args[1:]
                    t_fn = self.task_map.get(tname)
                    t_params = t_fn.params if t_fn is not None else []
                    if tname in self.stackless_tasks:
                        targ = self._next_tmp("_cframe_")
                        tstruct = f"_LFCoro_{tname}"
                        body_lines.append(f"{ind}{tstruct} *{targ} = ({tstruct} *)calloc(1, sizeof({tstruct}));")
                        for (pname, _), carg in zip(t_params, cap_args):
                            body_lines.append(f"{ind}{targ}->{pname} = {self._fmt_arg(carg)};")
                        body_lines.append(f"{ind}lf_runtime_spawn_coro({tname}, {targ});")
                    elif not t_params:
                        body_lines.append(f"{ind}lf_runtime_spawn({tname}, NULL);")
                    else:
                        targ = self._next_tmp("_starg_")
                        tstruct = f"_LFTArgs_{tname}"
                        body_lines.append(f"{ind}{tstruct} *{targ} = ({tstruct} *)calloc(1, sizeof({tstruct}));")
                        for (pname, _), carg in zip(t_params, cap_args):
                            body_lines.append(f"{ind}{targ}->{pname} = {self._fmt_arg(carg)};")
                        body_lines.append(f"{ind}lf_runtime_spawn({tname}, {targ});")
                    continue

                if op == "conc.async":
                    self.ce.uses_concurrency = True
                    tname = args[0]
                    et = self._resolve(_parse_type_str(args[1]))
                    tag = self.ce._mangle(et)
                    self.ce.ctype(Type("Future", (et,)))
                    fut_cvar = dst if dst else self._next_tmp("_fut_ign_")
                    if dst is None:
                        body_lines.append(f"{ind}LFFuture_{tag} {fut_cvar} = lf_future_new_{tag}();")
                    else:
                        body_lines.append(f"{ind}{fut_cvar} = lf_future_new_{tag}();")
                    t_fn = self.task_map.get(tname)
                    t_params = t_fn.params if t_fn is not None else []
                    cap_args = args[2:]
                    targ = self._next_tmp("_starg_")
                    tstruct = f"_LFCoro_{tname}" if tname in self.stackless_tasks else f"_LFTArgs_{tname}"
                    body_lines.append(f"{ind}{tstruct} *{targ} = ({tstruct} *)calloc(1, sizeof({tstruct}));")
                    body_lines.append(f"{ind}{targ}->_fut = {fut_cvar};")
                    for (pname, _), carg in zip(t_params, cap_args):
                        body_lines.append(f"{ind}{targ}->{pname} = {self._fmt_arg(carg)};")
                    spawn_fn = "lf_runtime_spawn_coro" if tname in self.stackless_tasks else "lf_runtime_spawn"
                    body_lines.append(f"{ind}{spawn_fn}({tname}, {targ});")
                    continue

                if op == "conc.await":
                    self.ce.uses_concurrency = True
                    ft = self._resolve(self._arg_type(args[0], reg_types))
                    et = (UNIT if not ft.args else ft.args[0]) if ft.name == "Future" else self._resolve(_parse_type_str(args[1]))
                    self.ce.ctype(Type("Future", (et,)))
                    tag = self.ce._mangle(et)
                    fut_s = self._fmt_arg(args[0])
                    if is_stackless:
                        st_id = len(coro_states) + 1
                        r_lbl = f"_coro_resume_{st_id}"
                        coro_states.append((st_id, r_lbl))
                        body_lines.append(f"{ind}_f->_state = {st_id};")
                        body_lines.append(f"{r_lbl}:; {{")
                        if dst and et != UNIT:
                            body_lines.append(f"{ind}    if (lf_future_park_{tag}({fut_s}, &_f->_waiter, {fn.name}, _f, &{dst})) return 1;")
                        else:
                            c_field = self.ce._field_ctype(et)
                            body_lines.append(f"{ind}    {c_field} _aw_tmp_{st_id} = {{0}};")
                            body_lines.append(f"{ind}    if (lf_future_park_{tag}({fut_s}, &_f->_waiter, {fn.name}, _f, &_aw_tmp_{st_id})) return 1;")
                        body_lines.append(f"{ind}}}")
                    else:
                        call_s = f"lf_future_await_{tag}({fut_s})"
                        if dst:
                            body_lines.append(f"{ind}{dst} = {call_s};")
                        else:
                            body_lines.append(f"{ind}{call_s};")
                    continue

                if op == "conc.select_pick":
                    self.ce.uses_concurrency = True
                    sel_id, has_def = args[0], (args[1] == "1")
                    pairs = [(args[i], args[i + 1]) for i in range(2, len(args), 2)]
                    n_cases = len(pairs)
                    if is_stackless and not has_def:
                        state = len(coro_states) + 1
                        resume = f"_coro_resume_{state}"
                        coro_states.append((state, resume))
                        body_lines.extend([f"{ind}_f->_state = {state};", f"{resume}:;"])
                    picked_var = dst if dst else self._next_tmp("_spick_")
                    if dst is None:
                        extra_decls.append(f"{ind}int32_t {picked_var};")
                    body_lines.append(f"{ind}{picked_var} = -1;")
                    case_meta = []
                    for cidx, (ch_arg, et_s) in enumerate(pairs):
                        et = self._resolve(_parse_type_str(et_s))
                        self.ce.ctype(Type("Channel", (et,)))
                        tag = self.ce._mangle(et)
                        c_elem = self.ce._field_ctype(et)
                        val_var = f"_sel_val_{sel_id}_{cidx}"
                        extra_decls.append(f"{ind}{c_elem} {val_var};")
                        body_lines.append(f"{ind}{val_var} = ({c_elem}){_zero_init_for_ctype(c_elem)};")
                        ch_var = self._next_tmp(f"_sch_{sel_id}_{cidx}_")
                        body_lines.append(f"{ind}LFChannel_{tag} {ch_var} = {self._fmt_arg(ch_arg)};")
                        case_meta.append((cidx, tag, val_var, ch_var, et))
                    cur_var = f"_sel_cur_{sel_id}"
                    body_lines.append(f"{ind}static atomic_size_t {cur_var} = 0;")
                    if not has_def:
                        sources = ", ".join(f"&{case[3]}->select_source" for case in case_meta)
                        sources_name = f"_sel_sources_{sel_id}"
                        body_lines.append(f"{ind}LFSelectSource *{sources_name}[] = {{{sources}}};")
                        if is_stackless:
                            select_link_count = max(select_link_count, n_cases)
                            wait, links = "_f->_select_wait", "_f->_select_links"
                        else:
                            wait, links = f"_sel_wait_{sel_id}", f"_sel_links_{sel_id}"
                            body_lines.extend([f"{ind}LFSelectWait {wait};", f"{ind}LFSelectLink {links}[{n_cases}];"])
                        body_lines.append(f"{ind}for (;;) {{")
                        inner = ind + "    "
                        body_lines.append(f"{inner}lf_select_begin(&{wait}, {links}, {sources_name}, {n_cases});")
                    else:
                        inner = ind
                    base_var = self._next_tmp("_sbase_")
                    off_var = self._next_tmp("_soff_")
                    idx_var = self._next_tmp("_sidx_")
                    body_lines.append(f"{inner}size_t {base_var} = atomic_fetch_add_explicit(&{cur_var}, 1u, memory_order_relaxed) % (size_t){n_cases};")
                    body_lines.append(f"{inner}for (size_t {off_var} = 0; {off_var} < (size_t){n_cases}; {off_var}++) {{")
                    body_lines.append(f"{inner}    size_t {idx_var} = ({base_var} + {off_var}) % (size_t){n_cases};")
                    for cidx, tag, val_var, ch_var, et in case_meta:
                        body_lines.append(f"{inner}    if ({idx_var} == (size_t){cidx} && lf_chan_try_recv_{tag}({ch_var}, &{val_var}{self._channel_arena(et)})) {{ {picked_var} = {cidx}; break; }}")
                    body_lines.append(f"{inner}}}")
                    if not has_def:
                        body_lines.append(f"{inner}if ({picked_var} >= 0) {{ lf_select_end(&{wait}); break; }}")
                        if is_stackless:
                            body_lines.append(f"{inner}if (lf_select_park(&{wait}, {fn.name}, _f)) return 1;")
                        else:
                            body_lines.append(f"{inner}lf_select_wait(&{wait});")
                        body_lines.append(f"{ind}}}")
                    continue

                if op == "conc.select_take":
                    if dst:
                        sel_id, cidx = args[0], args[1]
                        body_lines.append(f"{ind}{dst} = _sel_val_{sel_id}_{cidx};")
                    continue

                if op in {"py.call", "py.call_method"}:
                    if op == "py.call":
                        typed_args = [(self._arg_type(a, reg_types), self._fmt_arg(a)) for a in args[1:]]
                        call_s = self.ce._format_py_call(self._fmt_arg(args[0]), typed_args)
                    else:
                        typed_args = [(self._arg_type(a, reg_types), self._fmt_arg(a)) for a in args[2:]]
                        call_s = self.ce._format_py_call_method(self._fmt_arg(args[0]), args[1], typed_args)
                    if dst:
                        body_lines.append(self._emit_assign(dst, call_s, PY_VALUE, True, ind))
                    else:
                        body_lines.append(f"{ind}Py_DECREF({call_s});")
                    continue

                if op == "closure.call":
                    ft = self._resolve(_parse_type_str(args[1]))
                    c_fn = self.ce.ctype(ft)
                    ret_lam = UNIT if ft.args[-1] == ANY else ft.args[-1]
                    fn_tmp = self._next_tmp("_fn_")
                    body_lines.append(f"{ind}{c_fn} {fn_tmp} = {self._fmt_arg(args[0])};")
                    call_s = f"{fn_tmp}.call({', '.join([f'{fn_tmp}.env'] + [self._fmt_arg(a) for a in args[2:]])})"
                    if dst:
                        body_lines.append(self._emit_assign(dst, call_s, ret_lam, ret_lam == PY_VALUE, ind))
                    elif ret_lam == PY_VALUE:
                        body_lines.append(f"{ind}Py_XDECREF({call_s});")
                    else:
                        body_lines.append(f"{ind}{call_s};")
                    continue

                if op == "try.unwrap":
                    res_type = self._resolve(self._arg_type(args[0], reg_types))
                    c_res = self.ce.ctype(res_type)
                    if ret_t.name != "Result" or len(ret_t.args) != 2:
                        raise LanFlowError("? requires function returning Result<T, E>")
                    self.ce.ctype(ret_t)
                    ret_ok = INT if ret_t.args[0] == ANY else ret_t.args[0]
                    ret_err = TEXT if ret_t.args[1] == ANY else ret_t.args[1]
                    ttmp = self._next_tmp("_try_")
                    body_lines.append(f"{ind}{c_res} {ttmp} = {self._fmt_arg(args[0])};")
                    err_ret = f"lf_err_{self.ce._mangle(ret_ok)}_{self.ce._mangle(ret_err)}({ttmp}.err)"
                    join_s = "lf_runtime_join_all(); " if (not is_task and fn.name == "main" and self.ce.uses_concurrency) else ""
                    py_err_s = " ".join(f"Py_XDECREF({pv});" for pv in reversed(py_cleanup_vars))
                    if py_err_s:
                        py_err_s += " "
                    if is_conc_task and task_kind == "async":
                        fut_ref = "_f->_fut" if is_stackless else "_fut"
                        body_lines.append(f"{ind}if (!{ttmp}.is_ok) {{")
                        body_lines.append(f"{ind}    {self.ce.ctype(ret_t)} _ret_err = {err_ret};")
                        body_lines.append(f"{ind}    {py_err_s}lf_future_complete_{fut_tag}({fut_ref}, _ret_err);")
                        if has_local_arena and self.ce.arena_needed:
                            body_lines.append(f"{ind}    lf_arena_free(&_arena);")
                        if frame_arena:
                            body_lines.append(f"{ind}    lf_arena_free(&_f->_bytes_arena);")
                        body_lines.extend(f"{ind}    {line}" for line in stage_finish)
                        body_lines.append(f"{ind}    return 0;" if is_stackless else f"{ind}    return;")
                        body_lines.append(f"{ind}}}")
                    elif has_local_arena and self.ce.arena_needed:
                        body_lines.append(f"{ind}if (!{ttmp}.is_ok) {{ {ret_ctype} _ret_err = {err_ret}; {py_err_s}{join_s}lf_arena_free(&_arena); return _ret_err; }}")
                    elif join_s or py_err_s:
                        body_lines.append(f"{ind}if (!{ttmp}.is_ok) {{ {ret_ctype} _ret_err = {err_ret}; {py_err_s}{join_s}return _ret_err; }}")
                    else:
                        body_lines.append(f"{ind}if (!{ttmp}.is_ok) {{ return {err_ret}; }}")
                    if dst:
                        body_lines.append(self._emit_assign(dst, f"{ttmp}.ok", res_t, False, ind))
                    continue

                if not dst:
                    continue

                if op == "move":
                    rhs = self._fmt_arg(args[0])
                elif op == "const.text":
                    rhs = _escape_c_string(str(ast.literal_eval(args[0])))
                elif op == "const.char":
                    rhs = _escape_c_char(int(args[0]))
                elif op.startswith("unary."):
                    rhs = f"({op[6:]}({self._fmt_arg(args[0])}))"
                elif op in _PURE_OPS:
                    lt = self._arg_type(args[0], reg_types)
                    rt = self._arg_type(args[1], reg_types)
                    le, re = self._fmt_arg(args[0]), self._fmt_arg(args[1])
                    comparison = self.ce.aggregate_comparison(op, lt, le, re)
                    if comparison is not None:
                        rhs = comparison
                    elif lt.name in UINT_BITS or rt.name in UINT_BITS:
                        rhs = self.ce.unsigned_binary(op, le, re, UINT_BITS[(lt if lt.name in UINT_BITS else rt).name])
                    elif op == "+" and (lt == TEXT or rt == TEXT):
                        self.ce.uses_text_concat = True
                        arena = self.ce._arena_arg()
                        if lt == TEXT and rt == CHAR:
                            rhs = f"lf_text_concat_char({arena}, {le}, {re})"
                        elif lt == CHAR and rt == TEXT:
                            rhs = f"lf_char_concat_text({arena}, {le}, {re})"
                        else:
                            rhs = f"lf_text_concat({arena}, {le}, {re})"
                    elif lt == BYTES and rt == BYTES:
                        rhs = f"(lf_bytes_cmp({le}, {re}) {op} 0)"
                    elif op in {"==", "!="} and (lt == TEXT or rt == TEXT):
                        rhs = f"(strcmp({le}, {re}) {op} 0)"
                    else:
                        rhs = f"({le} {op} {re})"
                elif op == "cast" and args[2:] == ("checked",):
                    rhs = self.ce.checked_unsigned(self._fmt_arg(args[1]), args[0])
                elif op == "cast" and args[0] == "Int32" and self._arg_type(args[1], reg_types) == FLOAT:
                    rhs = f"lf_sat_i32({self._fmt_arg(args[1])})"
                elif op == "cast":
                    rhs = f"(({self.ce.ctype(self._resolve(_parse_type_str(args[0])))})({self._fmt_arg(args[1])}))"
                elif op == "array.make":
                    elem = self._resolve(_parse_type_str(args[0]))
                    arr_t = Type("Array", (elem,))
                    self.ce.ctype(arr_t)
                    vals = [self._fmt_arg(v) for v in args[1:]]
                    if res in stack_arrays and vals:
                        stk = self._next_tmp("_stk_")
                        c_elem = self.ce.ctype(elem)
                        extra_decls.append(f"{ind}{c_elem} {stk}[{len(vals)}] = {{0}};")
                        for k, ve in enumerate(vals):
                            body_lines.append(f"{ind}{stk}[{k}] = {ve};")
                        rhs = f"(LFArray_{self.ce._mangle(elem)}){{ .len = {len(vals)}, .data = {stk} }}"
                    elif len(vals) > 256:
                        # Initialize the final buffer directly, never materialize
                        # a second large array on the native call stack.
                        arena = self.ce._arena_arg()
                        body_lines.append(f"{ind}{dst} = lf_arr_alloc_{self.ce._mangle(elem)}({arena}, {len(vals)}, NULL);")
                        period = self._array_period(args[1:])
                        if period < len(vals):
                            body_lines.append(f"{ind}for (int32_t _base = 0; _base < {len(vals)}; _base += {period}) {{")
                        for k, val in enumerate(vals[:period]):
                            pos = f"_base + {k}" if period < len(vals) else str(k)
                            body_lines.append(f"{ind}{dst}.data[{pos}] = {val};")
                        if period < len(vals):
                            body_lines.append(f"{ind}}}")
                        continue
                    elif vals:
                        arena = self.ce._arena_arg()
                        atmp = self._next_tmp("_arr_")
                        body_lines.append(f"{ind}{self.ce.ctype(elem)} {atmp}[] = {{{', '.join(vals)}}};")
                        rhs = f"lf_arr_alloc_{self.ce._mangle(elem)}({arena}, {len(vals)}, {atmp})"
                    else:
                        arena = self.ce._arena_arg()
                        rhs = f"lf_arr_alloc_{self.ce._mangle(elem)}({arena}, 0, NULL)"
                elif op == "map.make":
                    kt = self._resolve(_parse_type_str(args[0]))
                    vt = self._resolve(_parse_type_str(args[1]))
                    self.ce.ctype(Type("Map", (kt, vt)))
                    arena = self.ce._arena_arg()
                    km, vm = self.ce._mangle(kt), self.ce._mangle(vt)
                    n_entries = (len(args) - 2) // 2
                    if n_entries > 0:
                        ck, cv = self.ce._field_ctype(kt), self.ce._field_ctype(vt)
                        ks = ", ".join(self._fmt_arg(args[i]) for i in range(2, len(args), 2))
                        vs = ", ".join(self._fmt_arg(args[i + 1]) for i in range(2, len(args), 2))
                        ktmp, vtmp = self._next_tmp("_mk_"), self._next_tmp("_mv_")
                        body_lines.append(f"{ind}{ck} {ktmp}[] = {{{ks}}};")
                        body_lines.append(f"{ind}{cv} {vtmp}[] = {{{vs}}};")
                        rhs = f"lf_map_alloc_{km}_{vm}({arena}, {n_entries}, {ktmp}, {vtmp})"
                    else:
                        rhs = f"lf_map_alloc_{km}_{vm}({arena}, 0, NULL, NULL)"
                elif op == "tuple.make":
                    arity = len(args) // 2
                    ts = tuple(self._resolve(_parse_type_str(a)) for a in args[:arity])
                    c_tuple = self.ce.ctype(Type("Tuple", ts))
                    flds = ", ".join(f"._{i} = {self._fmt_arg(args[arity + i])}" for i in range(arity))
                    rhs = f"({c_tuple}){{{flds}}}"
                elif op == "record.make":
                    rname = args[0]
                    flds = ", ".join(f".{args[i]} = {self._fmt_arg(args[i + 1])}" for i in range(1, len(args), 2))
                    rhs = f"({rname}){{{flds}}}"
                elif op == "field.get":
                    tt = self._resolve(self._arg_type(args[0], reg_types))
                    sep = "->" if _is_ref_type(tt) else "."
                    rhs = f"({self._fmt_arg(args[0])}){sep}{args[1]}"
                elif op in {"index.get", "index.get_unchecked"}:
                    ct = self._resolve(self._arg_type(args[0], reg_types))
                    self.ce.ctype(ct)
                    ce_s, ie_s = self._fmt_arg(args[0]), self._fmt_arg(args[1])
                    if ct.name == "Array" and ct.args:
                        elem = INT if ct.args[0] == ANY else ct.args[0]
                        if op == "index.get_unchecked":
                            rhs = f"({ce_s}).data[{ie_s}]"
                        else:
                            rhs = f"lf_arr_get_{self.ce._mangle(elem)}({ce_s}, {ie_s})"
                    elif ct.name == "Map" and len(ct.args) == 2:
                        kt = TEXT if ct.args[0] == ANY else ct.args[0]
                        vt = INT if ct.args[1] == ANY else ct.args[1]
                        rhs = f"lf_map_get_or_die_{self.ce._mangle(kt)}_{self.ce._mangle(vt)}({ce_s}, {ie_s})"
                    elif ct.name == "Tuple":
                        rhs = f"({ce_s})._{ie_s}"
                    else:
                        raise LanFlowError(f"C11 index requires Array<T>, Map<K,V>, or Tuple, got {ct}")
                elif op == "borrow.var":
                    rhs = f"&({self._fmt_arg(args[0])})"
                elif op == "borrow.field":
                    tt = self._resolve(self._arg_type(args[0], reg_types))
                    sep = "->" if _is_ref_type(tt) else "."
                    rhs = f"&(({self._fmt_arg(args[0])}){sep}{args[1]})"
                elif op == "borrow.index":
                    ct = self._resolve(self._arg_type(args[0], reg_types))
                    collection = self._fmt_arg(args[0])
                    if _is_ref_type(ct):
                        ct = self._resolve(ct.args[0])
                        collection = f"*({collection})"
                    self.ce.ctype(ct)
                    if ct.name == "Array" and ct.args:
                        elem = INT if ct.args[0] == ANY else ct.args[0]
                        rhs = f"lf_arr_at_{self.ce._mangle(elem)}({collection}, {self._fmt_arg(args[1])})"
                    elif ct.name == "Map" and len(ct.args) == 2:
                        kt = TEXT if ct.args[0] == ANY else ct.args[0]
                        vt = INT if ct.args[1] == ANY else ct.args[1]
                        rhs = f"lf_map_at_{self.ce._mangle(kt)}_{self.ce._mangle(vt)}({collection}, {self._fmt_arg(args[1])})"
                    else:
                        raise LanFlowError(f"C11 index borrow requires Array<T> or Map<K,V>, got {ct}")
                elif op == "borrow.val":
                    it = self._arg_type(args[0], reg_types)
                    btmp = self._next_tmp("_bval_")
                    body_lines.append(f"{ind}{self.ce.ctype(it)} {btmp} = {self._fmt_arg(args[0])};")
                    rhs = f"&{btmp}"
                elif op == "deref.get":
                    rhs = f"*({self._fmt_arg(args[0])})"
                elif op == "enum.make":
                    ename, vname = args[0], args[1]
                    edecl = self.ce.enums.get(ename)
                    if edecl and not any(v.payload_types for v in edecl.variants):
                        rhs = f"{ename}_{vname}"
                    else:
                        payloads = ", ".join(self._fmt_arg(a) for a in args[2:])
                        rhs = f"lf_enum_{ename}_{vname}({payloads})"
                elif op == "enum.is_tag":
                    subj, ename, vname = self._fmt_arg(args[0]), args[1], args[2]
                    edecl = self.ce.enums.get(ename)
                    if edecl and not any(v.payload_types for v in edecl.variants):
                        rhs = f"({subj} == {ename}_{vname})"
                    else:
                        rhs = f"({subj}.tag == {ename}_TAG_{vname})"
                elif op == "enum.field":
                    subj, _, vname, idx_str = self._fmt_arg(args[0]), args[1], args[2], args[3]
                    rhs = f"({subj}).as.{vname}._{idx_str}"
                elif op == "py.import":
                    self.ce.uses_python = True
                    rhs = f"lf_py_mod_{_sanitize_c_id(args[0])}()"
                elif op == "py.getattr":
                    self.ce.uses_python = True
                    rhs = f'lf_py_getattr({self._fmt_arg(args[0])}, "{args[1]}")'
                elif op == "py.getitem":
                    kt = self._arg_type(args[1], reg_types)
                    rhs = f"lf_py_getitem({self._fmt_arg(args[0])}, {self.ce._py_box_expr(kt, self._fmt_arg(args[1]))})"
                elif op == "closure.make":
                    tname, ft_str, cap_args = args[0], args[1], args[2:]
                    ft = self._resolve(_parse_type_str(ft_str))
                    c_fn = self.ce.ctype(ft)
                    if not cap_args:
                        rhs = f"({c_fn}){{ .env = NULL, .call = {tname} }}"
                    else:
                        args_struct = f"_LFLamEnv_{tname}"
                        evar = self._next_tmp("_cenv_")
                        c_fn_obj = self.task_map.get(tname)
                        cap_names = [cn for cn, _ in (getattr(c_fn_obj, "capture_params", []) if c_fn_obj else [])]
                        if self.ce.use_local_arena:
                            self.ce.arena_needed = True
                            alloc_s = f"({args_struct} *)lf_arena_alloc(&_arena, sizeof({args_struct}))"
                        else:
                            alloc_s = f"({args_struct} *)calloc(1, sizeof({args_struct}))"
                        body_lines.append(f"{ind}{args_struct} *{evar} = {alloc_s};")
                        for cname, carg in zip(cap_names, cap_args):
                            body_lines.append(f"{ind}{evar}->{cname} = {self._fmt_arg(carg)};")
                        rhs = f"({c_fn}){{ .env = {evar}, .call = {tname} }}"
                else:
                    raise LanFlowError(f"SSA C11 backend does not support op {op}")

                owned_rhs = op in {"py.getattr", "py.getitem"}
                body_lines.append(self._emit_assign(dst, rhs, res_t, owned_rhs, ind))

            if batch_end == len(b.instructions):
                body_lines.extend([batch_guard, f"{batch_label}:;", "#endif"])

        falls_through = not (blocks and blocks[-1].instructions and blocks[-1].instructions[-1].op in {"ret", "jump", "br_if"})
        if falls_through:
            for pv in reversed(py_cleanup_vars):
                body_lines.append(f"{ind}Py_XDECREF({pv});")
            if not is_task and fn.name == "main" and ret_t == UNIT and self.ce.uses_concurrency:
                body_lines.append(f"{ind}lf_runtime_join_all();")
            if ret_t == UNIT and has_local_arena and self.ce.arena_needed:
                body_lines.append(f"{ind}lf_arena_free(&_arena);")
            if is_task and task_kind == "async":
                fut_ref = "_f->_fut" if is_stackless else "_fut"
                if fut_elem_t == UNIT:
                    body_lines.append(f"{ind}lf_future_complete_{fut_tag}({fut_ref}, 0);")
                else:
                    body_lines.append(f"{ind}lf_future_complete_{fut_tag}({fut_ref}, ({self.ce._field_ctype(fut_elem_t)}){{0}});")
            if is_conc_task and ret_t != UNIT and has_local_arena and self.ce.arena_needed:
                body_lines.append(f"{ind}lf_arena_free(&_arena);")
        if frame_arena and falls_through:
            body_lines.append(f"{ind}lf_arena_free(&_f->_bytes_arena);")
        if falls_through:
            body_lines.extend(f"{ind}{line}" for line in stage_finish)
        if is_stackless:
            body_lines.append(f"{ind}return 0;")

        decls: list[str] = []
        if is_stackless:
            cstruct = f"_LFCoro_{fn.name}"
            self.ce.task_protos.append(f"typedef struct {cstruct} {{")
            self.ce.task_protos.append("    int _state;")
            if any(ins.op == "call tcp_connect" for block in blocks for ins in block.instructions):
                self.ce.task_protos.append("    LFConnect _connect;")
            if frame_arena:
                self.ce.task_protos.append("    LFArena _bytes_arena;")
                for header in rewinds:
                    self.ce.task_protos.append(f"    LFArenaMark _mark_{header};")
            self.ce.task_protos.append("    LFCoroWaiter _waiter;")
            if select_link_count:
                self.ce.task_protos.append("    LFSelectWait _select_wait;")
                self.ce.task_protos.append(f"    LFSelectLink _select_links[{select_link_count}];")
            if any(ins.op == "call recv_cancel" for block in blocks for ins in block.instructions):
                self.ce.task_protos.append("    LFCancelCoroWaiter _cancel_waiter;")
            if task_kind == "async":
                self.ce.task_protos.append(f"    LFFuture_{fut_tag} _fut;")
            if is_stage:
                self.ce.task_protos.append("    LFWaitGroup *_lf_pipeline_group;")
            emitted_flds: set[str] = {"_state", "_waiter", "_fut"}
            for pname, pt in zip((p[0] for p in fn.params), param_type_objs):
                if pname not in emitted_flds:
                    self.ce.task_protos.append(f"    {self.ce.ctype(pt)} {pname};")
                    emitted_flds.add(pname)
            for reg in sorted(defined_vars):
                fname = f"_s_{_sanitize_c_id(reg.lstrip('%'))}"
                if fname not in emitted_flds:
                    cty = self.ce.ctype(defined_vars[reg])
                    self.ce.task_protos.append(f"    {cty} {fname};")
                    emitted_flds.add(fname)
            self.ce.task_protos.append(f"}} {cstruct};")
            self.ce.task_protos.append(proto)
            decls.append(f"{ind}{cstruct} *_f = ({cstruct} *)_raw;")
            decls.append(f"{ind}switch (_f->_state) {{")
            decls.append(f"{ind}    case 0: goto _coro_start_{fn.name};")
            for st_id, r_lbl in coro_states:
                decls.append(f"{ind}    case {st_id}: goto {r_lbl};")
            decls.append(f"{ind}}}")
            decls.append(f"_coro_start_{fn.name}:;")
        elif is_closure:
            args_struct = f"_LFLamEnv_{fn.name}"
            cap_params = getattr(fn, "capture_params", [])
            if cap_params:
                self.ce.task_protos.append(f"typedef struct {args_struct} {{")
                for cname, cty in cap_params:
                    ct_obj = self._resolve(_parse_type_str(cty))
                    self.ce.task_protos.append(f"    {self.ce.ctype(ct_obj)} {cname};")
                self.ce.task_protos.append(f"}} {args_struct};")
                decls.append(f"{ind}{args_struct} *_env = ({args_struct} *)_raw;")
                for cname, cty in cap_params:
                    ct_obj = self._resolve(_parse_type_str(cty))
                    decls.append(f"{ind}{self.ce.ctype(ct_obj)} {cname} = _env->{cname};")
                for cname, _ in cap_params:
                    if f"%{cname}" not in active_regs:
                        decls.append(f"{ind}(void){cname};")
            else:
                decls.append(f"{ind}(void)_raw;")
            for pname, _ in fn.params:
                if f"%{pname}" not in active_regs:
                    decls.append(f"{ind}(void){pname};")
            self.ce.task_protos.append(proto)
        elif is_task:
            args_struct = f"_LFTArgs_{fn.name}"
            has_args = bool(fn.params) or task_kind == "async" or is_stage
            if has_args:
                self.ce.task_protos.append(f"typedef struct {args_struct} {{")
                if task_kind == "async":
                    self.ce.task_protos.append(f"    LFFuture_{fut_tag} _fut;")
                if is_stage:
                    self.ce.task_protos.append("    LFWaitGroup *_lf_pipeline_group;")
                for pname, pt in zip((p[0] for p in fn.params), param_type_objs):
                    self.ce.task_protos.append(f"    {self.ce.ctype(pt)} {pname};")
                self.ce.task_protos.append(f"}} {args_struct};")
                decls.append(f"{ind}{args_struct} *_args = ({args_struct} *)_raw;")
                if task_kind == "async":
                    decls.append(f"{ind}LFFuture_{fut_tag} _fut = _args->_fut;")
                if is_stage:
                    decls.append(f"{ind}LFWaitGroup *_lf_pipeline_group = _args->_lf_pipeline_group;")
                for pname, pt in zip((p[0] for p in fn.params), param_type_objs):
                    decls.append(f"{ind}{self.ce.ctype(pt)} {pname} = _args->{pname};")
                decls.append(f"{ind}free(_args);")
                for pname in (p[0] for p in fn.params):
                    if f"%{pname}" not in active_regs:
                        decls.append(f"{ind}(void){pname};")
            else:
                decls.append(f"{ind}(void)_raw;")
            self.ce.task_protos.append(proto)
        if has_local_arena and self.ce.arena_needed:
            self.ce.any_arena_used = True
            decls.append(f"{ind}LFArena _arena = {{0}};")
        decls.extend(extra_decls)
        if not is_stackless:
            for reg in sorted(defined_vars):
                cty = self.ce.ctype(defined_vars[reg])
                decls.append(f"{ind}{cty} {self._reg_var(reg)} = {_zero_init_for_ctype(cty)};")
        self._reg_prefix = prev_reg_prefix
        if not is_task and fn.name == "main" and self.ce.uses_program_args and not param_strs:
            decls.append(f"{ind}_lf_argc = _lf_main_argc; _lf_argv = _lf_main_argv;")
        if self.ce.uses_python and not is_task and fn.name == "main":
            decls.append(f"{ind}lf_py_init();")
        if self.ce.uses_concurrency and not is_task and fn.name == "main":
            decls.append(f"{ind}lf_runtime_init();")
        if "now_ms" in self.ce.native_builtins and not is_task and fn.name == "main":
            decls.append(f"{ind}lf_clock_start();")

        if is_stackless:
            self.ce.task_defs.extend([f"{task_storage} int {fn.name}(void *_raw) {{"] + decls + body_lines + ["}", ""])
            return None, []
        if is_closure:
            self.ce.task_defs.extend([f"static {ret_ctype} {fn.name}({sig_params}) {{"] + decls + body_lines + ["}", ""])
            return None, []
        if is_task:
            self.ce.task_defs.extend([f"{task_storage} void {fn.name}(void *_raw) {{"] + decls + body_lines + ["}", ""])
            return None, []

        fn_lines = [f"{ret_ctype} {fn.name}({sig_params}) {{"] + decls + body_lines + ["}", ""]
        return proto, fn_lines

    def _emit_pipeline_stage(self, pipeline: str, stage: str, args: list[str]) -> list[str]:
        task = self.module.stage_tasks[pipeline, stage]
        stackless = task in self.stackless_tasks
        frame_type = f"_LFCoro_{task}" if stackless else f"_LFTArgs_{task}"
        spawn = "lf_runtime_spawn_coro" if stackless else "lf_runtime_spawn"
        frame = self._next_tmp("_lf_stage_frame_")
        lines = [
            f"    {frame_type} *{frame} = ({frame_type} *)calloc(1, sizeof({frame_type}));",
            f"    if (!{frame}) abort();",
            f"    {frame}->_lf_pipeline_group = &_lf_pipe_wg;",
        ]
        lines.extend(f"    {frame}->{param} = {arg};" for (param, _), arg in zip(self.task_map[task].params, args))
        lines.extend(["    lf_wait_group_add(&_lf_pipe_wg);", f"    {spawn}({task}, {frame});"])
        return lines

    def emit(self) -> str:
        record_defs, enum_lines, extern_lines = self.ce._collect_type_defs()
        self._register_sigs()
        proto_lines: list[str] = []
        body_lines: list[str] = []
        for fn in self.module.functions:
            proto, fn_lines = self._emit_function(fn)
            if proto is not None:
                proto_lines.append(proto)
            if fn_lines:
                body_lines.extend(fn_lines)
        if self.uses_check_idx:
            helper = [
                "static inline int32_t lf_check_idx(int32_t idx, int32_t len) {",
                '    if (idx < 0 || idx >= len) { fprintf(stderr, "index out of bounds: %d\\n", (int)idx); exit(1); }',
                "    return idx;",
                "}",
                "",
            ]
            proto_lines = helper + proto_lines
        pipeline_lines = self.ce._emit_pipeline_functions(self._emit_pipeline_stage)
        if pipeline_lines:
            body_lines.extend(pipeline_lines)
        return self.ce._assemble_c_unit(enum_lines, record_defs, extern_lines, proto_lines, body_lines)


def emit_c11_from_ssa(program, optimize: int = 2, *, debug_info: bool = False, source_name: str | None = None, fuse_stages: bool = DEFAULT_STAGE_FUSION, auto_soa: bool = True) -> str:
    """Monomorphize, lower to SSA, optimize CFG, and emit ISO C11 directly from IRModule."""
    original = monomorphize_program(program)
    monomorphized = original
    if original.pipelines and fuse_stages and optimize >= 2 and not debug_info:
        monomorphized = fuse_pipeline_stages(original)
    try:
        module = optimize_ssa(lower_to_ssa(monomorphized, include_stages=True), optimize)
    except LanFlowError as error:
        # Preserve the earlier AST C11 path if the SSA lowerer lacks a construct.
        if not (monomorphized.stages or monomorphized.pipelines) or not error.message.startswith("SSA lowering"):
            raise
        from .backend import emit_c11
        return emit_c11(original, debug_info=debug_info, source_name=source_name)
    if not auto_soa:
        for function in module.functions:
            function.soa_arrays.clear()
    return _SSAC11Emitter(monomorphized, module, debug_info=debug_info, source_name=source_name).emit()
