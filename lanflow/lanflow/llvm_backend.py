from __future__ import annotations

import ast
from collections import Counter
from dataclasses import dataclass

from .ast import Program
from .c_abi import integer_record
from .monomorph import monomorphize_program
from .errors import LanFlowError
from .numeric import UINT_BITS
from .llvm_io import IO_DECLS, emit_io
from .ir import IRInstruction, IRFunction, IRModule, lower_to_ssa, optimize_ssa

_LLVM_TYPES = {
    "Int32": "i32",
    "UInt8": "i8",
    "UInt16": "i16",
    "UInt32": "i32",
    "UInt64": "i64",
    "Float64": "double",
    "Bool": "i1",
    "Char": "i8",
    "Text": "ptr",
    "Bytes": "%lf.bytes",
    "FileCap": "i32",
    "Unit": "void",
}

_INT_ARITH = {"+": "add", "-": "sub", "*": "mul", "/": "sdiv", "%": "srem", "&": "and", "|": "or", "^": "xor", "<<": "shl", ">>": "ashr", "&&": "and", "||": "or"}
_FLOAT_ARITH = {"+": "fadd", "-": "fsub", "*": "fmul", "/": "fdiv", "%": "frem"}
_INT_CMP = {"<": "slt", "<=": "sle", ">": "sgt", ">=": "sge", "==": "eq", "!=": "ne"}
_UINT_CMP = {"<": "ult", "<=": "ule", ">": "ugt", ">=": "uge", "==": "eq", "!=": "ne"}
_FLOAT_CMP = {"<": "olt", "<=": "ole", ">": "ogt", ">=": "oge", "==": "oeq", "!=": "one"}


# Immutable, allocation-free views into Text. Keep these helpers freestanding
# so the same IR works on wasm32 without libc or the native concurrency ABI.
_BYTES_HELPERS = {
    "bytes_from_text": """
define internal %lf.bytes @lf.bytes_from_text(ptr %s) {
entry:
  br label %scan
scan:
  %n = phi i32 [0, %entry], [%next, %scan]
  %p = getelementptr i8, ptr %s, i32 %n
  %c = load i8, ptr %p
  %end = icmp eq i8 %c, 0
  %next = add i32 %n, 1
  br i1 %end, label %done, label %scan
done:
  %a = insertvalue %lf.bytes zeroinitializer, i32 %n, 0
  %b = insertvalue %lf.bytes %a, ptr %s, 1
  ret %lf.bytes %b
}
""",
    "bytes_at": """
define internal i32 @lf.bytes_at(%lf.bytes %b, i32 %i) {
  %n = extractvalue %lf.bytes %b, 0
  %ok = icmp ult i32 %i, %n
  br i1 %ok, label %valid, label %bad
bad:
  ret i32 -1
valid:
  %data = extractvalue %lf.bytes %b, 1
  %p = getelementptr i8, ptr %data, i32 %i
  %c = load i8, ptr %p
  %v = zext i8 %c to i32
  ret i32 %v
}
""",
    "bytes_slice": """
declare i32 @llvm.smax.i32(i32, i32)
declare i32 @llvm.smin.i32(i32, i32)
define internal %lf.bytes @lf.bytes_slice(%lf.bytes %b, i32 %start, i32 %end) {
  %n = extractvalue %lf.bytes %b, 0
  %s = extractvalue %lf.bytes %b, 1
  %positive = call i32 @llvm.smax.i32(i32 %start, i32 0)
  %lo = call i32 @llvm.smin.i32(i32 %positive, i32 %n)
  %bound = call i32 @llvm.smin.i32(i32 %end, i32 %n)
  %hi = call i32 @llvm.smax.i32(i32 %bound, i32 %lo)
  %len = sub i32 %hi, %lo
  %p = getelementptr i8, ptr %s, i32 %lo
  %a = insertvalue %lf.bytes zeroinitializer, i32 %len, 0
  %result = insertvalue %lf.bytes %a, ptr %p, 1
  ret %lf.bytes %result
}
""",
    "bytes_cmp": """
define internal i32 @lf.bytes_cmp(%lf.bytes %a, %lf.bytes %b) {
entry:
  %na = extractvalue %lf.bytes %a, 0
  %nb = extractvalue %lf.bytes %b, 0
  %pa = extractvalue %lf.bytes %a, 1
  %pb = extractvalue %lf.bytes %b, 1
  %short = icmp ult i32 %na, %nb
  %n = select i1 %short, i32 %na, i32 %nb
  br label %scan
scan:
  %i = phi i32 [0, %entry], [%next, %compare]
  %end = icmp eq i32 %i, %n
  br i1 %end, label %prefix, label %compare
compare:
  %x = getelementptr i8, ptr %pa, i32 %i
  %y = getelementptr i8, ptr %pb, i32 %i
  %cx = load i8, ptr %x
  %cy = load i8, ptr %y
  %eq = icmp eq i8 %cx, %cy
  %next = add i32 %i, 1
  br i1 %eq, label %scan, label %different
different:
  %vx = zext i8 %cx to i32
  %vy = zext i8 %cy to i32
  %diff = sub i32 %vx, %vy
  ret i32 %diff
prefix:
  %delta = sub i32 %na, %nb
  ret i32 %delta
}
""",
}


def _split_top_args(inner: str) -> list[str]:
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
    tail = inner[start:].strip()
    if tail:
        parts.append(tail)
    return parts


def _unwrap_ref_raw(spec: str) -> str:
    clean = spec.strip()
    if clean.startswith("MutRef<") and clean.endswith(">"):
        return clean[7:-1].strip()
    if clean.startswith("Ref<") and clean.endswith(">"):
        return clean[4:-1].strip()
    return clean


def _raw_tn(tn) -> str:
    args = getattr(tn, "args", None)
    if not args:
        return tn.name
    return f"{tn.name}<{', '.join(_raw_tn(a) for a in args)}>"


def _llvm_ty(name: str, record_names: set[str] | None = None, payload_enums: set[str] | None = None) -> str:
    clean = name.strip()
    if clean in _LLVM_TYPES:
        return _LLVM_TYPES[clean]
    if clean.startswith("Array<"):
        return "{ i32, ptr }"
    if clean.startswith(("Map<", "Channel<", "Future<", "Atomic<", "Mutex<")):
        return "ptr"
    if clean == "CancelToken":
        return "ptr"
    if clean.startswith("Result<") and clean.endswith(">"):
        fields = [_llvm_ty(t, record_names, payload_enums) for t in _split_top_args(clean[7:-1])]
        return "{ i1, " + ", ".join("i8" if t == "void" else t for t in fields) + " }"
    if clean.startswith("Option<") and clean.endswith(">"):
        elem = _llvm_ty(clean[7:-1], record_names, payload_enums)
        return f"{{ i1, {elem if elem != 'void' else 'i8'} }}"
    if clean.startswith("Tuple<") and clean.endswith(">"):
        elems = [_llvm_ty(p, record_names, payload_enums) for p in _split_top_args(clean[6:-1])]
        return "{ " + ", ".join(elems) + " }"
    if clean.startswith(("Ref<", "MutRef<")):
        return "ptr"
    if clean.startswith("Fn<") and clean.endswith(">"):
        return "{ ptr, ptr }"
    if record_names and clean in record_names:
        return f"%rec.{clean}"
    if payload_enums and clean in payload_enums:
        return f"%enum.{clean}"
    return "i32"


@dataclass
class LLVMModule:
    target_triple: str
    ir: str
    functions: list[str]

    def render(self) -> str:
        return self.ir


def _reference_attributes(fn: IRFunction) -> dict[str, str]:
    """Only annotate checked, direct references. A borrow alone does not
    establish disjointness of two incoming pointers or of their backing data.
    """
    if not fn.borrow_checked or fn.is_task or fn.capture_params:
        return {}
    scalars = {"Bool", "Char", "Int32", "UInt32", "Float64"}
    refs = {name: ty for name, ty in fn.params if ty.startswith(("Ref<", "MutRef<"))}
    if not refs:
        return {}
    # For noalias require exactly one pointer source and no calls that
    # could introduce another path to the same storage.
    unique = sum(ty not in scalars for _, ty in fn.params) == 1
    direct = {"%" + name: name for name in refs}
    for block in fn.blocks:
        for ins in block.instructions:
            if ins.op.startswith(("call ", "closure.", "conc.", "py.")) and ins.op != "call len":
                unique = False
            for pos, arg in enumerate(ins.args):
                reg = arg.split(":", 1)[-1] if ins.op == "phi" else arg
                if reg not in direct:
                    continue
                if pos == 0 and (ins.op == "deref.get" or
                                 (ins.op == "deref.set" and refs[direct[reg]].startswith("MutRef<"))):
                    continue
                del direct[reg]
    result = {}
    for name in direct.values():
        ty = refs[name]
        inner = ty[ty.index("<") + 1:-1]
        if inner not in scalars and inner not in {f"Array<{t}>" for t in scalars}:
            continue
        if ty.startswith("Ref<"):
            result[name] = " readonly"
        elif unique:
            result[name] = " noalias"
    return result


def _local_releases(fn):
    """Plan cleanup for private handles. A move aliases the same allocation."""
    kinds = {"map.make": "map", "conc.async": "future", "call atomic": "atomic",
             "call channel": "channel", "call mutex": "mutex", "call cancel_token": "cancel_token"}
    allowed = {
        "map": {"index.get", "index.set", "call map_get", "call map_contains", "call len"},
        "future": {"conc.await"},
        "atomic": {"call atomic_add", "call atomic_load", "call atomic_store"},
        "channel": {"call send", "call recv", "call recv_cancel", "call close"},
        "cancel_token": {"call cancel", "call is_cancelled", "call recv_cancel"},
        "mutex": {"call mutex_get", "call mutex_set"},
    }
    roots = []
    uses = {}
    counts = Counter()
    for block in fn.blocks:
        for pos, ins in enumerate(block.instructions):
            if ins.result:
                counts[ins.result] += 1
                if ins.op in kinds:
                    roots.append((block, pos, ins))
            for index, arg in enumerate(ins.args):
                value = arg.partition(":")[2] if ins.op == "phi" and ":" in arg else arg
                if value.startswith("%"):
                    uses.setdefault(value, []).append((block, pos, index, ins))

    after, at_return = {}, []
    for owner, last, root in roots:
        kind = kinds[root.op]
        pending = [root.result]
        visited = set()
        local = True
        crosses = False
        awaited = False
        while pending and local:
            value = pending.pop()
            if value in visited:
                continue
            visited.add(value)
            if counts[value] != 1:
                local = False
                break
            for block, pos, index, use in uses.get(value, ()):
                if block is not owner:
                    crosses = True
                else:
                    last = max(last, pos)
                if use.op == "move" and use.result:
                    pending.append(use.result)
                elif kind == "cancel_token" and use.op == "call recv_cancel" and index == 1:
                    continue
                elif index or use.op not in allowed[kind]:
                    # Includes captures, return, phi, borrow, explicit release,
                    # unknown calls and storing a handle inside another object.
                    local = False
                    break
                elif use.op == "conc.await" and block is owner:
                    awaited = True
        if not local or (kind == "future" and not awaited):
            continue
        item = (kind + "_free", root.result)
        if not crosses:
            after.setdefault(id(owner.instructions[last]), []).append(item)
        elif owner is fn.blocks[0]:
            # Entry dominates all returns and runs once. A loop allocation
            # used in another block needs a separate lifetime proof.
            at_return.append(item)
    return after, at_return


def _text_fusions(fn, raw_types):
    """Fold adjacent, single-use concatenations without moving any effects."""
    if not any(i.op == "+" and raw_types.get(i.result) == "Text"
               for block in fn.blocks for i in block.instructions):
        return {}
    uses = Counter(
        arg.split(":", 1)[-1] if i.op == "phi" else arg
        for block in fn.blocks for i in block.instructions for arg in i.args
    )
    replacements = {}
    for block in fn.blocks:
        for left, right in zip(block.instructions, block.instructions[1:]):
            reg = left.result
            if (left.op != "+" or raw_types.get(reg) != "Text" or uses[reg] != 1
                    or reg not in right.args or not right.result):
                continue
            if right.op == "call text_len":
                op, args = "text.join_len", left.args
            elif right.op in ("==", "!="):
                other = right.args[1] if right.args[0] == reg else right.args[0]
                op, args = "text.join_eq", (*left.args, other, right.op)
            else:
                continue
            replacements[id(left)] = None
            replacements[id(right)] = IRInstruction(op, right.result, args)
    return replacements


def _short_native_tasks(module: IRModule) -> bool:
    """Restrict the small pool hint to bounded, direct scalar work.

    The whitelist excludes user calls, external code, arbitrary waits, loops,
    allocation and nested spawning. Channel waits have runtime compensation.
    """
    tasks = [f for f in module.functions if f.task_kind in {"spawn", "async"}]
    if not tasks or module.externs:
        return False
    allowed = {"move", "ret", "+", "-", "*", "&", "|", "^", "==", "!=",
               "call send", "call recv"}
    for fn in tasks:
        if len(fn.blocks) != 1:
            return False
        body = [i for i in fn.blocks[0].instructions if i.op != "param"]
        if len(body) > 12 or any(i.op not in allowed for i in body):
            return False
        # Do not mistake string concatenation or aggregate copies for scalar ops.
        if any(t not in {"Int32", "UInt32", "Bool", "Float64", "Char", "Unit",
                         "Channel<Int32>", "Channel<UInt32>", "Channel<Bool>",
                         "Channel<Float64>", "Channel<Char>"}
               for t in fn.value_types.values()):
            return False
    return True


class _LLVMEmitter:
    def __init__(self, module: IRModule, target: str):
        self.module = module
        self.target = target
        self.records = {r.name: r for r in getattr(module, "records", []) if not getattr(r, "type_params", [])}
        self.record_names = set(self.records)
        self.enums = {e.name: e for e in getattr(module, "enums", []) if not getattr(e, "type_params", [])}
        self.payload_enums: set[str] = {
            ename for ename, edecl in self.enums.items() if any(v.payload_types for v in edecl.variants)
        }
        self.enum_layouts: dict[str, tuple[str, dict[str, int], dict[tuple[str, int], int]]] = {}
        self.enum_unit_tags: dict[str, dict[str, int]] = {}
        for ename, edecl in self.enums.items():
            tag_map = {v.name: idx for idx, v in enumerate(edecl.variants)}
            if ename in self.payload_enums:
                ftys = ["i32"]
                slot_map: dict[tuple[str, int], int] = {}
                for v in edecl.variants:
                    for pidx, pt in enumerate(v.payload_types):
                        slot_map[(v.name, pidx)] = len(ftys)
                        ftys.append(_llvm_ty(_raw_tn(pt), self.record_names, self.payload_enums))
                self.enum_layouts[ename] = ("{ " + ", ".join(ftys) + " }", tag_map, slot_map)
            else:
                self.enum_unit_tags[ename] = tag_map
        self.str_globals: list[tuple[str, str, int]] = []
        self.str_index: dict[str, tuple[str, int]] = {}
        self.needs_printf = False
        self.bytes_helpers: set[str] = set()
        self.equality_helpers: dict[str, tuple[str, str]] = {}
        self.needs_malloc = False
        self.size_ty = "i32" if target.startswith("wasm32") else "i64"
        self.needs_abort = False
        self.needs_index_check = False
        self.needs_integer_guard = False
        self.loop_metadata: list[str] = []
        self.rt_symbols: set[str] = set()
        self.has_concurrency = any(
            getattr(fn, "task_kind", "") in {"spawn", "async"}
            or any(ins.op.startswith("conc.") or ins.op in {
                "call channel", "call send", "call recv", "call close", "call select",
                "call atomic", "call atomic_load", "call atomic_store", "call atomic_add",
                "call mutex", "call lock", "call unlock", "call mutex_get", "call mutex_set",
            } for block in fn.blocks for ins in block.instructions)
            for fn in module.functions
        )
        self.needs_wasm_alloc = False
        self.env_structs: list[tuple[str, str]] = []
        self.task_structs: list[tuple[str, str]] = []
        self.tmp_idx = 0
        self.fn_sigs: dict[str, tuple[str, list[str]]] = {}
        self.foreign_wrappers = {}
        for ext in module.externs:
            self.fn_sigs[ext["name"]] = (
                _llvm_ty(ext.get("return_type", "Int32"), self.record_names, self.payload_enums),
                [_llvm_ty(t, self.record_names, self.payload_enums) for _, t in ext.get("params", [])],
            )
            ret, args = self.fn_sigs[ext["name"]]
            if any(ty.startswith("%rec.") or ty == "%lf.bytes" for ty in [ret, *args]):
                self.foreign_wrappers[ext["name"]] = self._foreign_wrapper(ext["name"], ret, args)
        for fn in module.functions:
            self.fn_sigs[fn.name] = (
                _llvm_ty(fn.return_type, self.record_names, self.payload_enums),
                [_llvm_ty(t, self.record_names, self.payload_enums) for _, t in fn.params],
            )

    def _foreign_wrapper(self, name, result, params):
        """Keep LanFlow aggregates private and zero outbound record padding."""
        if any(ty.startswith("%rec.") for ty in [result, *params]) and not self.target.startswith("x86_64"):
            raise LanFlowError("C record layout requires x86-64")
        body = []
        def reg(operation):
            var = f"%v{len(body)}"
            body.append(f"  {var} = {operation}")
            return var

        def convert(ty, value, incoming):
            layout = integer_record(self.records[ty[5:]])
            if not layout:
                raise LanFlowError(f"unsupported C record layout {ty}")
            whole = f"i{layout.bits}"
            out = "zeroinitializer" if incoming else "0"
            for index, (offset, width) in enumerate(layout.fields):
                word = f"i{width}"
                if incoming:
                    part = reg(f"lshr {whole} {value}, {offset}") if offset else value
                    if word != whole:
                        part = reg(f"trunc {whole} {part} to {word}")
                    out = reg(f"insertvalue {ty} {out}, {word} {part}, {index}")
                else:
                    part = reg(f"extractvalue {ty} {value}, {index}")
                    if word != whole:
                        part = reg(f"zext {word} {part} to {whole}")
                    if offset:
                        part = reg(f"shl {whole} {part}, {offset}")
                    out = reg(f"or {whole} {out}, {part}")
            return whole, out

        formals, foreign, operands = [], [], []
        for i, ty in enumerate(params):
            value = f"%a{i}"
            formals.append(f"{ty} {value}")
            if ty == "%lf.bytes":
                data = reg(f"extractvalue {ty} {value}, 1")
                length = reg(f"extractvalue {ty} {value}, 0")
                foreign.extend(["ptr", "i32"])
                operands.extend([f"ptr {data}", f"i32 {length}"])
                continue
            if ty.startswith("%rec."):
                ty, value = convert(ty, value, False)
            elif ty in {"i1", "i8", "i16"}:
                ty += " zeroext"
            foreign.append(ty)
            operands.append(f"{ty} {value}")
        ret = result
        if result == "%lf.bytes":
            slot = reg("alloca i32")
            body.append(f"  store i32 -1, ptr {slot}")
            ret = "ptr"
            foreign.append("ptr")
            operands.append(f"ptr {slot}")
        elif result.startswith("%rec."):
            ret = f"i{integer_record(self.records[result[5:]]).bits}"
        elif result in {"i1", "i8", "i16"}:
            ret = "zeroext " + result
        call = f"call {ret} @{name}({', '.join(operands)})"
        if ret == "void":
            body.extend(["  " + call, "  ret void"])
        else:
            raw = reg(call)
            if result == "%lf.bytes":
                self.rt_symbols.add("external_bytes")
                length = reg(f"load i32, ptr {slot}")
                data = reg(f"call ptr @lf_llvm_external_bytes(ptr {raw}, i32 {length})")
                head = reg(f"insertvalue {result} zeroinitializer, i32 {length}, 0")
                raw = reg(f"insertvalue {result} {head}, ptr {data}, 1")
            elif result.startswith("%rec."):
                _, raw = convert(result, raw, True)
            body.append(f"  ret {result} {raw}")
        return [f"declare {ret} @{name}({', '.join(foreign)})",
                f"define internal {result} @lf.c.{name}({', '.join(formals)}) {{",
                "entry:", *body, "}"]

    def _equality_helper(self, raw: str) -> str:
        """Build one typed comparison per reachable payload, including nested arrays."""
        if raw in self.equality_helpers:
            return self.equality_helpers[raw][0]
        name = f"@lf.equal.{len(self.equality_helpers)}"
        self.equality_helpers[raw] = (name, "")
        ty = _llvm_ty(raw, self.record_names, self.payload_enums)
        lines = [f"define internal i1 {name}({ty} %a, {ty} %b) {{", "entry:"]

        def value(expr):
            tmp = self._next_tmp()
            lines.append(f"  {tmp} = {expr}")
            return tmp

        def fields(slots):
            result = "true"
            for i, field in slots:
                fty = _llvm_ty(field, self.record_names, self.payload_enums)
                a = value(f"extractvalue {ty} %a, {i}")
                b = value(f"extractvalue {ty} %b, {i}")
                helper = self._equality_helper(field)
                same = value(f"call i1 {helper}({fty} {a}, {fty} {b})")
                result = value(f"and i1 {result}, {same}")
            lines.append(f"  ret i1 {result}")

        if raw in self.payload_enums:
            _, tags, slots = self.enum_layouts[raw]
            lines.extend([f"  %left = extractvalue {ty} %a, 0",
                          f"  %right = extractvalue {ty} %b, 0",
                          "  %same = icmp eq i32 %left, %right",
                          "  br i1 %same, label %active, label %different",
                          "different:", "  ret i1 false", "active:",
                          "  switch i32 %left, label %different ["])
            lines.extend(f"    i32 {i}, label %case{i}" for i in tags.values())
            lines.append("  ]")
            for v in self.enums[raw].variants:
                lines.append(f"case{tags[v.name]}:")
                fields((slots[v.name, i], _raw_tn(t)) for i, t in enumerate(v.payload_types))
        elif raw in self.records:
            fields((i, _raw_tn(f.type_name)) for i, f in enumerate(self.records[raw].fields))
        elif raw.startswith("Tuple<"):
            fields(enumerate(_split_top_args(raw[6:-1])))
        elif raw.startswith("Array<"):
            elem = raw[6:-1].strip()
            ety = _llvm_ty(elem, self.record_names, self.payload_enums)
            compare = self._equality_helper(elem)
            lines.extend([
                f"  %n = extractvalue {ty} %a, 0", f"  %m = extractvalue {ty} %b, 0",
                f"  %p = extractvalue {ty} %a, 1", f"  %q = extractvalue {ty} %b, 1",
                "  %same = icmp eq i32 %n, %m", "  br i1 %same, label %loop, label %different",
                "loop:", "  %i = phi i32 [ 0, %entry ], [ %next, %element ]",
                "  %done = icmp eq i32 %i, %n", "  br i1 %done, label %equal, label %element",
                "element:", f"  %pa = getelementptr inbounds {ety}, ptr %p, i32 %i",
                f"  %pb = getelementptr inbounds {ety}, ptr %q, i32 %i",
                f"  %x = load {ety}, ptr %pa", f"  %y = load {ety}, ptr %pb",
                f"  %ok = call i1 {compare}({ety} %x, {ety} %y)",
                "  %next = add i32 %i, 1", "  br i1 %ok, label %loop, label %different",
                "equal:", "  ret i1 true", "different:", "  ret i1 false",
            ])
        elif raw in {"Text", "Bytes"}:
            if raw == "Text":
                self.rt_symbols.add("text_cmp")
                cmp = value("call i32 @lf_llvm_text_cmp(ptr %a, ptr %b)")
            else:
                self.bytes_helpers.add("bytes_cmp")
                cmp = value("call i32 @lf.bytes_cmp(%lf.bytes %a, %lf.bytes %b)")
            lines.extend([f"  %ok = icmp eq i32 {cmp}, 0", "  ret i1 %ok"])
        elif ty == "double" or ty.startswith("i") and "<" not in raw:
            op = "fcmp oeq" if ty == "double" else "icmp eq"
            lines.extend([f"  %ok = {op} {ty} %a, %b", "  ret i1 %ok"])
        else:
            raise LanFlowError(f"LLVM equality not implemented for {raw}")
        self.equality_helpers[raw] = (name, "\n".join([*lines, "}", ""]))
        return name

    def _intern_str(self, raw_text: str) -> tuple[str, int]:
        if raw_text in self.str_index:
            return self.str_index[raw_text]
        sym = f"@.str.{len(self.str_globals)}"
        encoded = raw_text.encode("utf-8")
        escaped = "".join(f"\\{b:02X}" if b < 32 or b >= 127 or b in (34, 92) else chr(b) for b in encoded)
        length = len(encoded) + 1
        self.str_globals.append((sym, f'c"{escaped}\\00"', length))
        self.str_index[raw_text] = (sym, length)
        return sym, length

    def _next_tmp(self) -> str:
        self.tmp_idx += 1
        return f"%_ll{self.tmp_idx}"

    def _size_of(self, ty: str, lines: list[str]) -> str:
        ptr = self._next_tmp()
        size = self._next_tmp()
        lines.append(f"  {ptr} = getelementptr {ty}, ptr null, i32 1")
        lines.append(f"  {size} = ptrtoint ptr {ptr} to i32")
        return size

    def _op_arg(self, arg: str, val_types: dict[str, str]) -> tuple[str, str]:
        if arg in val_types:
            return val_types[arg], arg
        if arg in {"true", "false"}:
            return "i1", arg
        if arg == "unit":
            return "void", "void"
        try:
            if "." in arg or "e" in arg.lower():
                float(arg)
                # SSA can spell 1.0e20 as 1e+20. LLVM decimal FP literals
                # require the decimal point, including in exponent notation.
                if "e" in arg.lower():
                    mantissa, exponent = arg.lower().split("e")
                    if "." not in mantissa:
                        arg = f"{mantissa}.0e{exponent}"
                return "double", arg
            int(arg)
            return "i32", arg
        except ValueError:
            return "i32", arg

    def _emit_fn(self, fn: IRFunction, *, is_closure: bool = False) -> list[str]:
        ret_ty = _llvm_ty(fn.return_type, self.record_names, self.payload_enums)
        is_task = getattr(fn, "task_kind", "") in {"spawn", "async"}
        is_async_task = is_task and fn.task_kind == "async"
        is_main = fn.name == "main" and not getattr(fn, "is_task", False) and self.has_concurrency
        if is_task:
            fields = (["ptr"] if is_async_task else []) + [
                _llvm_ty(pt, self.record_names, self.payload_enums) for _, pt in fn.params
            ]
            self.task_structs.append((fn.name, "{ " + ", ".join(fields or ["i8"]) + " }"))
        cap_params = list(getattr(fn, "capture_params", []) or []) if is_closure else []
        if is_closure and cap_params:
            env_fields = ", ".join(_llvm_ty(ct, self.record_names, self.payload_enums) for _, ct in cap_params)
            self.env_structs.append((fn.name, f"{{ {env_fields} }}"))
        attrs = {} if is_closure else _reference_attributes(fn)
        param_strs = (["ptr %_env"] if is_closure else []) + [
            f"{_llvm_ty(pt, self.record_names, self.payload_enums)}{attrs.get(pn, '')} %{pn}" for pn, pt in fn.params
        ]
        val_types: dict[str, str] = {
            f"%{cn}": _llvm_ty(ct, self.record_names, self.payload_enums) for cn, ct in cap_params
        }
        val_types.update({f"%{pn}": _llvm_ty(pt, self.record_names, self.payload_enums) for pn, pt in fn.params})
        raw_types: dict[str, str] = {f"%{cn}": ct for cn, ct in cap_params}
        raw_types.update({f"%{pn}": pt for pn, pt in fn.params})
        for reg, rspec in getattr(fn, "value_types", {}).items():
            raw_types[reg] = rspec
            val_types[reg] = _llvm_ty(rspec, self.record_names, self.payload_enums)
        if is_task:
            lines = [f"define internal void @{fn.name}(ptr %_raw) {{"]
        elif is_closure:
            lines = [f"define internal {ret_ty} @{fn.name}({', '.join(param_strs)}) {{"]
        else:
            export_attr = ' "wasm-export-name"="main"' if (self.target.startswith("wasm32") and fn.name == "main") else ""
            lines = [f"define {ret_ty} @{fn.name}({', '.join(param_strs)}){export_attr} {{"]

        # Pre-seed instruction result types across blocks so backward/loop phi references resolve cleanly.
        for _ in range(3):
            for blk in fn.blocks:
                for ins in blk.instructions:
                    if not ins.result:
                        continue
                    if ins.op == "const.text":
                        val_types[ins.result] = "ptr"
                    elif ins.op == "const.char":
                        val_types[ins.result] = "i8"
                    elif ins.op == "cast" and ins.args:
                        val_types[ins.result] = _llvm_ty(ins.args[0], self.record_names, self.payload_enums)
                        raw_types[ins.result] = ins.args[0]
                    elif ins.op == "array.make" and ins.args:
                        val_types[ins.result] = "{ i32, ptr }"
                        raw_types[ins.result] = f"Array<{ins.args[0]}>"
                    elif ins.op == "map.make" and len(ins.args) >= 2:
                        raw_types[ins.result] = f"Map<{ins.args[0]}, {ins.args[1]}>"
                        val_types[ins.result] = "ptr"
                    elif ins.op == "tuple.make" and ins.args:
                        arity = len(ins.args) // 2
                        raw_t = "Tuple<" + ", ".join(ins.args[:arity]) + ">"
                        raw_types[ins.result] = raw_t
                        val_types[ins.result] = _llvm_ty(raw_t, self.record_names, self.payload_enums)
                    elif ins.op == "record.make" and ins.args:
                        val_types[ins.result] = _llvm_ty(ins.args[0], self.record_names, self.payload_enums)
                        raw_types[ins.result] = ins.args[0]
                    elif ins.op == "enum.make" and ins.args:
                        raw_types[ins.result] = ins.args[0]
                        val_types[ins.result] = _llvm_ty(ins.args[0], self.record_names, self.payload_enums)
                    elif ins.op == "enum.is_tag":
                        raw_types[ins.result] = "Bool"
                        val_types[ins.result] = "i1"
                    elif ins.op == "enum.field" and len(ins.args) >= 4:
                        ename, vname, fidx = ins.args[1], ins.args[2], int(ins.args[3])
                        edecl = self.enums.get(ename)
                        if edecl:
                            vdecl = next((v for v in edecl.variants if v.name == vname), None)
                            if vdecl and fidx < len(vdecl.payload_types):
                                pt_name = _raw_tn(vdecl.payload_types[fidx])
                                raw_types[ins.result] = pt_name
                                val_types[ins.result] = _llvm_ty(pt_name, self.record_names, self.payload_enums)
                    elif ins.op in {"borrow.var", "borrow.val"} and ins.args:
                        inner = raw_types.get(ins.args[0], "Int32")
                        mode = ins.args[1] if len(ins.args) > 1 else "ref"
                        raw_types[ins.result] = f"{'MutRef' if mode == 'mut' else 'Ref'}<{inner}>"
                        val_types[ins.result] = "ptr"
                    elif ins.op == "borrow.field" and len(ins.args) >= 2:
                        rec_raw = _unwrap_ref_raw(raw_types.get(ins.args[0], ""))
                        rdecl = self.records.get(rec_raw)
                        mode = ins.args[2] if len(ins.args) > 2 else "ref"
                        inner = "Int32"
                        if rdecl:
                            fld = next((f for f in rdecl.fields if f.name == ins.args[1]), None)
                            if fld:
                                inner = _raw_tn(fld.type_name)
                        raw_types[ins.result] = f"{'MutRef' if mode == 'mut' else 'Ref'}<{inner}>"
                        val_types[ins.result] = "ptr"
                    elif ins.op == "borrow.index" and ins.args:
                        arr_raw = _unwrap_ref_raw(raw_types.get(ins.args[0], "Array<Int32>"))
                        if arr_raw.startswith("Map<"):
                            inner = _split_top_args(arr_raw[4:-1])[1]
                        else:
                            inner = arr_raw[6:-1].strip() if arr_raw.startswith("Array<") else "Int32"
                        mode = ins.args[2] if len(ins.args) > 2 else "ref"
                        raw_types[ins.result] = f"{'MutRef' if mode == 'mut' else 'Ref'}<{inner}>"
                        val_types[ins.result] = "ptr"
                    elif ins.op == "deref.get" and ins.args:
                        inner = _unwrap_ref_raw(raw_types.get(ins.args[0], "Int32"))
                        raw_types[ins.result] = inner
                        val_types[ins.result] = _llvm_ty(inner, self.record_names, self.payload_enums)
                    elif ins.op == "field.get" and len(ins.args) >= 2:
                        rec_raw = _unwrap_ref_raw(raw_types.get(ins.args[0], ""))
                        rdecl = self.records.get(rec_raw)
                        if rdecl:
                            fld = next((f for f in rdecl.fields if f.name == ins.args[1]), None)
                            if fld:
                                ft_raw = _raw_tn(fld.type_name)
                                raw_types[ins.result] = ft_raw
                                val_types[ins.result] = _llvm_ty(ft_raw, self.record_names, self.payload_enums)
                    elif ins.op in {"index.get", "index.get_unchecked"} and ins.args:
                        arr_raw = raw_types.get(ins.args[0], "Array<Int32>")
                        if arr_raw.startswith("Tuple<") and arr_raw.endswith(">"):
                            parts = _split_top_args(arr_raw[6:-1])
                            tidx = int(ins.args[1])
                            elem_raw = parts[tidx] if tidx < len(parts) else "Int32"
                        elif arr_raw.startswith("Map<"):
                            elem_raw = _split_top_args(arr_raw[4:-1])[1]
                        else:
                            elem_raw = arr_raw[6:-1].strip() if arr_raw.startswith("Array<") else "Int32"
                        raw_types[ins.result] = elem_raw
                        val_types[ins.result] = _llvm_ty(elem_raw, self.record_names, self.payload_enums)
                    elif ins.op in _INT_CMP:
                        val_types[ins.result] = "i1"
                    elif ins.op == "unary.!":
                        val_types[ins.result] = "i1"
                    elif ins.op == "move" and ins.args:
                        if raw_types.get(ins.result) in UINT_BITS and ins.args[0].isdigit():
                            continue
                        val_types[ins.result] = self._op_arg(ins.args[0], val_types)[0]
                        if ins.args[0] in raw_types:
                            raw_types[ins.result] = raw_types[ins.args[0]]
                    elif ins.op == "closure.make" and len(ins.args) >= 2:
                        raw_types[ins.result] = ins.args[1]
                        val_types[ins.result] = "{ ptr, ptr }"
                    elif ins.op == "closure.call" and len(ins.args) >= 2:
                        fn_raw = ins.args[1].strip()
                        ret_raw = "Unit"
                        if fn_raw.startswith("Fn<") and fn_raw.endswith(">"):
                            parts = _split_top_args(fn_raw[3:-1])
                            if parts:
                                ret_raw = parts[-1]
                        raw_types[ins.result] = ret_raw
                        val_types[ins.result] = _llvm_ty(ret_raw, self.record_names, self.payload_enums)
                    elif ins.op == "phi" and ins.args:
                        for pair in ins.args:
                            v = pair.split(":", 1)[1] if ":" in pair else pair
                            if v != "pending":
                                ty, _ = self._op_arg(v, val_types)
                                val_types[ins.result] = ty
                                if v in raw_types:
                                    raw_types[ins.result] = raw_types[v]
                                break
                    elif ins.op.startswith("call "):
                        callee = ins.op[5:]
                        if callee in {"bytes_from_text", "bytes_slice"}:
                            val_types[ins.result] = "%lf.bytes"
                        elif ins.result and ins.result not in val_types:
                            val_types[ins.result] = "i32" if callee == "len" else self.fn_sigs.get(callee, ("i32", []))[0]
                    elif ins.op in _INT_ARITH or ins.op.startswith("unary."):
                        ty = self._op_arg(ins.args[0], val_types)[0] if ins.args else "i32"
                        val_types[ins.result] = "ptr" if raw_types.get(ins.result) == "Text" else ty

        # SSA records are first-class values, while mutable variables and
        # borrows need an address that remains valid after the defining
        # instruction.  Reserve slots for every value that is used as a place
        # and initialize them at the value's definition below.
        addressable: set[str] = set()
        for blk in fn.blocks:
            for ins in blk.instructions:
                if not ins.args:
                    continue
                if ins.op in {"field.set", "borrow.field", "borrow.var"}:
                    place = ins.args[0]
                    if place.startswith("%") and (ins.op == "borrow.var" or val_types.get(place) != "ptr"):
                        addressable.add(place)
        storage_slots: dict[str, str] = {}
        slot_types: dict[str, str] = {}
        # Reserve per-site output slots in the entry block, including
        # selects inside loops and case blocks emitted before their dispatch.
        select_slots = {}
        entry_allocas = []

        def scratch_slot(ty):
            slot = self._next_tmp()
            entry_allocas.append(f"  {slot} = alloca {ty}")
            return slot

        for block in fn.blocks:
            for pick in block.instructions:
                if pick.op == "conc.select_pick":
                    for idx, raw in enumerate(pick.args[3::2]):
                        ty = _llvm_ty(raw, self.record_names, self.payload_enums)
                        select_slots[pick.args[0], idx] = scratch_slot(ty)

        # SSA proves that these local arrays never escape and that every
        # element use is a field projection. Allocate register names before
        # visiting blocks, since their listing need not be dominance order.
        columns = {}
        projected = {}
        packed = {}
        extra_stack = 65536
        for root, layout in {**fn.soa_arrays, **fn.soa_params}.items():
            decl = self.records.get(layout["record"])
            wanted = layout["used_fields"]
            if not decl or not wanted:
                continue
            dynamic = root in fn.soa_params
            if dynamic or not layout["stack_storage"]:
                if not layout["repeated"] or len(wanted) * 2 > len(decl.fields):
                    continue
                if dynamic:
                    if (not self.target.startswith("x86_64") or is_closure
                            or len(decl.fields) > 32
                            or any(f.type_name.name != "Int32" for f in decl.fields)):
                        continue
                else:
                    # Limit additional fixed columns to the entry block and
                    # a conservative aggregate budget per function.
                    cost = layout["length"] * len(wanted) * 8
                    if not layout["entry"] or cost > extra_stack:
                        continue
                    extra_stack -= cost
            fields = [(i, f.type_name.name) for i, f in enumerate(decl.fields) if f.name in wanted]
            if len(fields) != len(wanted) or any(_LLVM_TYPES.get(t) not in
                    {"i1", "i8", "i16", "i32", "i64", "double"} for _, t in fields):
                continue
            cols = [(i, _LLVM_TYPES[t], self._next_tmp()) for i, t in fields]
            if dynamic:
                packed[root] = (len(decl.fields), cols)
            else:
                columns[root] = cols
            for reg in layout["elem_loads"]:
                projected[reg] = cols

        current_lines = lines

        def load_val(arg: str, _unused=None) -> tuple[str, str]:
            """Read an SSA operand, loading the current value of mutable places."""
            ty, value = self._op_arg(arg, val_types)
            slot = storage_slots.get(arg)
            # A pointer-valued binding can itself be reassigned via &mut.
            # Its slot holds the current pointer, just like a scalar's slot.
            if slot is not None:
                tmp = self._next_tmp()
                current_lines.append(f"  {tmp} = load {ty}, ptr {slot}")
                return ty, tmp
            return ty, value

        def check_index(array: str, index: str) -> None:
            self.needs_index_check = True
            length = self._next_tmp()
            lines.append(f"  {length} = extractvalue {{ i32, ptr }} {array}, 0")
            lines.append(f"  call void @lf.check_index(i32 {index}, i32 {length})")

        def aggregate_copy(ty: str, value: str, result: str) -> str:
            if ty.startswith("%") or ty.startswith("{") or ty == "double":
                return f"  {result} = select i1 true, {ty} {value}, {ty} {value}"
            return f"  {result} = add {ty} 0, {value}"

        def ensure_slot(reg: str, ty: str, value: str, lines_: list[str]) -> str:
            slot = storage_slots.get(reg)
            if slot is None:
                slot = self._next_tmp()
                storage_slots[reg] = slot
                lines_.append(f"  {slot} = alloca {ty}")
                lines_.append(f"  store {ty} {value}, ptr {slot}")
            return slot

        def initialize_result(reg: str, lines_: list[str]) -> None:
            if reg not in addressable:
                return
            ty = val_types.get(reg, "i32")
            slot = storage_slots.get(reg)
            if slot is None:
                slot = ensure_slot(reg, ty, reg, lines_)
            lines_.append(f"  store {ty} {reg}, ptr {slot}")

        def value_slot(arg: str) -> str:
            ty, value = load_val(arg, val_types)
            slot = scratch_slot(ty)
            lines.append(f"  store {ty} {value}, ptr {slot}")
            return slot

        def map_parts(arg: str) -> tuple[str, str]:
            raw = raw_types.get(arg, "")
            if not raw.startswith("Map<"):
                raise LanFlowError(f"LLVM map operation needs Map type, got {raw!r}")
            parts = _split_top_args(raw[4:-1])
            return parts[0], parts[1]

        def emit_map_get(map_arg: str, key_arg: str, value_raw: str) -> tuple[str, str]:
            self.rt_symbols.add("map_get")
            _, m = load_val(map_arg, val_types)
            key = value_slot(key_arg)
            val_ty = _llvm_ty(value_raw, self.record_names, self.payload_enums)
            out = scratch_slot(val_ty)
            found = self._next_tmp()
            lines.append(f"  store {val_ty} zeroinitializer, ptr {out}")
            lines.append(f"  {found} = call i1 @lf_llvm_map_get(ptr {m}, ptr {key}, ptr {out})")
            return found, out

        # LLVM shares a namespace for block labels, parameters and SSA values.
        # A source binding such as "entry" may occupy a generated block name.
        labels = {b.name: ("lf.bb." + b.name if "%" + b.name in val_types else b.name)
                  for b in fn.blocks}
        # Each ? splits a block. Its last success edge feeds successor phis,
        # including back edges whose predecessor hasn't been emitted yet.
        try_labels = {}
        exits = labels.copy()
        for block in fn.blocks:
            for inst in block.instructions:
                if inst.op == "try.unwrap":
                    label = f"lf.try.{len(try_labels)}"
                    try_labels[inst.result] = label
                    exits[block.name] = label + ".ok"

        release_after, release_on_return = _local_releases(fn)

        def cleanup(items):
            for symbol, handle in items:
                self.rt_symbols.add(symbol)
                lines.append(f"  call void @lf_llvm_{symbol}(ptr {handle})")

        fusions = _text_fusions(fn, raw_types)
        entry_pos = len(lines) + 1
        for bi, blk in enumerate(fn.blocks):
            lines.append(f"{labels[blk.name]}:")
            if bi == 0:
                if is_main:
                    small = not self.target.startswith("wasm") and _short_native_tasks(self.module)
                    init = "rt_init_small" if small else "rt_init"
                    self.rt_symbols.update({init, "rt_join_all"})
                    lines.append(f"  call void @lf_llvm_{init}()")
                # All mutable-place storage belongs to the entry block so LLVM
                # never sees an alloca created in a branch or phi block.
                for reg in sorted(addressable):
                    ty = val_types.get(reg, "i32")
                    slot = self._next_tmp()
                    storage_slots[reg] = slot
                    slot_types[reg] = ty
                    lines.append(f"  {slot} = alloca {ty}")
                for cidx, (cn, ct) in enumerate(cap_params):
                    cty = _llvm_ty(ct, self.record_names, self.payload_enums)
                    cep = self._next_tmp()
                    lines.append(f"  {cep} = getelementptr inbounds %env.{fn.name}, ptr %_env, i32 0, i32 {cidx}")
                    lines.append(f"  %{cn} = load {cty}, ptr {cep}")
                if is_task:
                    if is_async_task:
                        fut_ep = self._next_tmp()
                        lines.append(f"  {fut_ep} = getelementptr inbounds %targs.{fn.name}, ptr %_raw, i32 0, i32 0")
                        lines.append(f"  %_fut = load ptr, ptr {fut_ep}")
                    for pidx, (pn, pt) in enumerate(fn.params):
                        ep = self._next_tmp()
                        pty = _llvm_ty(pt, self.record_names, self.payload_enums)
                        lines.append(f"  {ep} = getelementptr inbounds %targs.{fn.name}, ptr %_raw, i32 0, i32 {pidx + int(is_async_task)}")
                        lines.append(f"  %{pn} = load {pty}, ptr {ep}")
                for root, (stride, cols) in packed.items():
                    self.rt_symbols.update(("soa_pack_i32", "soa_free"))
                    length, data, count = self._next_tmp(), self._next_tmp(), self._next_tmp()
                    mask = sum(1 << i for i, _, _ in cols)
                    lines.append(f"  {length} = extractvalue {{ i32, ptr }} {root}, 0")
                    lines.append(f"  {data} = extractvalue {{ i32, ptr }} {root}, 1")
                    lines.append(f"  {count} = zext i32 {length} to i64")
                    base = cols[0][2]
                    lines.append(f"  {base} = call ptr @lf_llvm_soa_pack_i32(ptr {data}, i32 {length}, i32 {stride}, i32 {mask})")
                    for _, _, ptr in cols[1:]:
                        lines.append(f"  {ptr} = getelementptr i32, ptr {base}, i64 {count}")
                        base = ptr
                for pn, _ in cap_params + fn.params:
                    preg = f"%{pn}"
                    if preg in storage_slots:
                        lines.append(f"  store {val_types[preg]} {preg}, ptr {storage_slots[preg]}")
            terminated = False
            deferred_phi_stores: list[str] = []

            def flush_deferred_phi_stores() -> None:
                if deferred_phi_stores:
                    lines.extend(deferred_phi_stores)
                    deferred_phi_stores.clear()

            for ins in blk.instructions:
                releases = release_after.get(id(ins), ())
                ins = fusions.get(id(ins), ins)
                if ins is None:
                    continue
                current_lines = lines
                op = ins.op
                if op == "param":
                    continue
                if op != "phi":
                    flush_deferred_phi_stores()
                if op == "jump":
                    hint = ""
                    if blk.name in fn.vector_latches and self.target.startswith("x86_64"):
                        tag = len(self.loop_metadata)
                        self.loop_metadata.append(
                            f'!{tag} = distinct !{{!{tag}, !{{!"llvm.loop.vectorize.width", i32 4}}}}')
                        hint = f", !llvm.loop !{tag}"
                    lines.append(f"  br label %{labels[ins.args[0]]}{hint}")
                    terminated = True
                elif op == "br_if":
                    _, cond_v = load_val(ins.args[0], val_types)
                    lines.append(f"  br i1 {cond_v}, label %{labels[ins.args[1]]}, label %{labels[ins.args[2]]}")
                    terminated = True
                elif op == "parallel.release":
                    for i, arg in enumerate(ins.args):
                        symbol = "parallel_counter_free" if i else "parallel_done_free"
                        self.rt_symbols.add(symbol)
                        _, ptr = load_val(arg, val_types)
                        lines.append(f"  call void @lf_llvm_{symbol}(ptr {ptr})")
                elif op == "ret":
                    cleanup(release_on_return)
                    for _, cols in packed.values():
                        lines.append(f"  call void @lf_llvm_soa_free(ptr {cols[0][2]})")
                    if is_main:
                        self.rt_symbols.add("rt_join_all")
                        lines.append("  call void @lf_llvm_rt_join_all()")
                    if is_task:
                        if is_async_task:
                            self.rt_symbols.add("future_complete")
                            if ret_ty == "void" or not ins.args or ins.args[0] == "unit":
                                slot = self._next_tmp()
                                lines.append(f"  {slot} = alloca i8")
                                lines.append(f"  store i8 0, ptr {slot}")
                            else:
                                slot = value_slot(ins.args[0])
                            lines.append(f"  call void @lf_llvm_future_complete(ptr %_fut, ptr {slot})")
                        lines.append("  ret void")
                    elif ret_ty == "void" or not ins.args or ins.args[0] == "unit":
                        lines.append("  ret void")
                    else:
                        ty, rv = load_val(ins.args[0], val_types)
                        lines.append(f"  ret {ret_ty if ty == 'i32' else ty} {rv}")
                    terminated = True
                elif op == "phi" and ins.result:
                    rty = val_types.get(ins.result, "i32")
                    pairs = []
                    for item in ins.args:
                        bname, vname = item.split(":", 1)
                        _, vv = self._op_arg(vname, val_types)
                        pairs.append(f"[ {vv}, %{exits[bname]} ]")
                    lines.append(f"  {ins.result} = phi {rty} {', '.join(pairs)}")
                    initialize_result(ins.result, deferred_phi_stores)
                elif op == "move" and ins.result:
                    ty, vv = load_val(ins.args[0], val_types)
                    if ins.args[0].isdigit() and raw_types.get(ins.result) in UINT_BITS:
                        ty = val_types[ins.result]
                    if ty == "ptr":
                        lines.append(f"  {ins.result} = getelementptr i8, ptr {vv}, i32 0")
                    else:
                        lines.append(aggregate_copy(ty, vv, ins.result))
                    initialize_result(ins.result, lines)
                elif op == "const.text" and ins.result:
                    try:
                        text = str(ast.literal_eval(ins.args[0]))
                    except Exception:
                        text = ins.args[0].strip("'\"")
                    sym, length = self._intern_str(text)
                    lines.append(f"  {ins.result} = getelementptr inbounds [{length} x i8], ptr {sym}, i32 0, i32 0")
                elif op == "const.char" and ins.result:
                    lines.append(f"  {ins.result} = add i8 0, {int(ins.args[0])}")
                elif op == "cast" and ins.result:
                    dst_ty = _llvm_ty(ins.args[0], self.record_names, self.payload_enums)
                    src_ty, src_v = load_val(ins.args[1], val_types)
                    if ins.args[2:] == ("checked",):
                        self.needs_integer_guard = True
                        ok = self._next_tmp()
                        limit = (1 << min(31, UINT_BITS[ins.args[0]])) - 1
                        lines.append(f"  {ok} = icmp ule i32 {src_v}, {limit}")
                        lines.append(f"  call void @lf.check_integer(i1 {ok})")
                    if src_ty == dst_ty:
                        # Copy the bit pattern, including the sign of zero.
                        lines.append(f"  {ins.result} = select i1 true, {dst_ty} {src_v}, {dst_ty} {src_v}")
                    elif dst_ty == "double":
                        lines.append(f"  {ins.result} = sitofp {src_ty} {src_v} to double")
                    elif src_ty == "double" and dst_ty == "i32":
                        lines.append(f"  {ins.result} = call i32 @llvm.fptosi.sat.i32.f64(double {src_v})")
                    elif src_ty == "double":
                        lines.append(f"  {ins.result} = fptosi double {src_v} to {dst_ty}")
                    else:
                        operation = "trunc"
                        if int(src_ty[1:]) < int(dst_ty[1:]):
                            operation = "sext" if src_ty == "i32" and raw_types.get(ins.args[1]) != "UInt32" else "zext"
                        lines.append(f"  {ins.result} = {operation} {src_ty} {src_v} to {dst_ty}")
                elif op == "array.make" and ins.result:
                    elem_ty = _llvm_ty(ins.args[0], self.record_names, self.payload_enums)
                    elems = ins.args[1:]
                    n = len(elems)
                    cols = columns.get(ins.result)
                    if cols:
                        # Keep the normal length descriptor for len and traps.
                        # Only the projected loads below read the column data.
                        buf = cols[0][2]
                        for _, ty, ptr in cols:
                            lines.append(f"  {ptr} = alloca [{n} x {ty}]")
                        for idx, ev in enumerate(elems):
                            _, value = load_val(ev, val_types)
                            for field, ty, ptr in cols:
                                item, addr = self._next_tmp(), self._next_tmp()
                                lines.append(f"  {item} = extractvalue {elem_ty} {value}, {field}")
                                lines.append(f"  {addr} = getelementptr inbounds {ty}, ptr {ptr}, i32 {idx}")
                                lines.append(f"  store {ty} {item}, ptr {addr}")
                    else:
                        buf = self._next_tmp()
                        lines.append(f"  {buf} = alloca [{max(1, n)} x {elem_ty}]")
                        for idx, ev in enumerate(elems):
                            _, ev_v = load_val(ev, val_types)
                            ep = self._next_tmp()
                            lines.append(f"  {ep} = getelementptr inbounds [{max(1, n)} x {elem_ty}], ptr {buf}, i32 0, i32 {idx}")
                            lines.append(f"  store {elem_ty} {ev_v}, ptr {ep}")
                    t0 = self._next_tmp()
                    lines.append(f"  {t0} = insertvalue {{ i32, ptr }} undef, i32 {n}, 0")
                    lines.append(f"  {ins.result} = insertvalue {{ i32, ptr }} {t0}, ptr {buf}, 1")
                elif op == "map.make" and ins.result:
                    self.rt_symbols.update({"map_new", "map_set"})
                    key_raw, val_raw = ins.args[:2]
                    vty = _llvm_ty(val_raw, self.record_names, self.payload_enums)
                    size = self._size_of("i8" if vty == "void" else vty, lines)
                    kind = {"Text": 1, "Bool": -1, "Char": -1, "UInt8": -1, "UInt16": -2,
                            "UInt64": -8, "UInt32": 0, "Int32": 0}.get(key_raw)
                    if kind is None:
                        raise LanFlowError(f"LLVM map key not implemented for {key_raw}")
                    lines.append(f"  {ins.result} = call ptr @lf_llvm_map_new(i32 {kind}, i32 {size})")
                    for idx in range(2, len(ins.args), 2):
                        key = value_slot(ins.args[idx])
                        val = value_slot(ins.args[idx + 1])
                        lines.append(f"  call void @lf_llvm_map_set(ptr {ins.result}, ptr {key}, ptr {val})")
                elif op == "tuple.make" and ins.result:
                    arity = len(ins.args) // 2
                    t_ty = val_types[ins.result]
                    cur = "undef"
                    for tidx in range(arity):
                        ety, ev = load_val(ins.args[arity + tidx], val_types)
                        dst_tmp = ins.result if tidx == arity - 1 else self._next_tmp()
                        lines.append(f"  {dst_tmp} = insertvalue {t_ty} {cur}, {ety} {ev}, {tidx}")
                        cur = dst_tmp
                    initialize_result(ins.result, lines)
                elif op in {"index.get", "index.get_unchecked"} and ins.result:
                    coll_raw = raw_types.get(ins.args[0], "")
                    if coll_raw.startswith("Map<"):
                        _, val_raw = map_parts(ins.args[0])
                        found, out = emit_map_get(ins.args[0], ins.args[1], val_raw)
                        self.needs_abort = True
                        lines.append(f"  call void @lf_option_check_some(i1 {found})")
                        lines.append(f"  {ins.result} = load {val_types[ins.result]}, ptr {out}")
                    elif ins.result in projected:
                        _, av = load_val(ins.args[0], val_types)
                        _, iv = load_val(ins.args[1], val_types)
                        if op == "index.get":
                            check_index(av, iv)
                        # Snapshot at index evaluation, even for copied elements.
                        # Unobserved fields never participate in an operation.
                        cols = projected[ins.result]
                        cur = "undef"
                        for j, (field, ty, ptr) in enumerate(cols):
                            addr, value = self._next_tmp(), self._next_tmp()
                            dst = ins.result if j == len(cols) - 1 else self._next_tmp()
                            lines.append(f"  {addr} = getelementptr inbounds {ty}, ptr {ptr}, i32 {iv}")
                            lines.append(f"  {value} = load {ty}, ptr {addr}")
                            lines.append(f"  {dst} = insertvalue {val_types[ins.result]} {cur}, {ty} {value}, {field}")
                            cur = dst
                    elif coll_raw.startswith("Tuple<") and coll_raw.endswith(">"):
                        tuple_ty, tv = load_val(ins.args[0], val_types)
                        lines.append(f"  {ins.result} = extractvalue {tuple_ty} {tv}, {int(ins.args[1])}")
                    else:
                        _, av = load_val(ins.args[0], val_types)
                        _, iv = load_val(ins.args[1], val_types)
                        elem_ty = val_types.get(ins.result, "i32")
                        if op == "index.get":
                            check_index(av, iv)
                        bp = self._next_tmp()
                        ep = self._next_tmp()
                        lines.append(f"  {bp} = extractvalue {{ i32, ptr }} {av}, 1")
                        lines.append(f"  {ep} = getelementptr inbounds {elem_ty}, ptr {bp}, i32 {iv}")
                        lines.append(f"  {ins.result} = load {elem_ty}, ptr {ep}")
                    initialize_result(ins.result, lines)
                elif op in {"index.set", "index.set_unchecked"}:
                    if raw_types.get(ins.args[0], "").startswith("Map<"):
                        self.rt_symbols.add("map_set")
                        _, av = load_val(ins.args[0], val_types)
                        key = value_slot(ins.args[1])
                        val = value_slot(ins.args[2])
                        lines.append(f"  call void @lf_llvm_map_set(ptr {av}, ptr {key}, ptr {val})")
                    else:
                        _, av = load_val(ins.args[0], val_types)
                        _, iv = load_val(ins.args[1], val_types)
                        vty, vv = load_val(ins.args[2], val_types)
                        if op == "index.set":
                            check_index(av, iv)
                        bp = self._next_tmp()
                        ep = self._next_tmp()
                        lines.append(f"  {bp} = extractvalue {{ i32, ptr }} {av}, 1")
                        lines.append(f"  {ep} = getelementptr inbounds {vty}, ptr {bp}, i32 {iv}")
                        lines.append(f"  store {vty} {vv}, ptr {ep}")
                elif op == "record.make" and ins.result:
                    rname = ins.args[0]
                    rty = _llvm_ty(rname, self.record_names, self.payload_enums)
                    rdecl = self.records.get(rname)
                    cur = "undef"
                    fmap = {ins.args[i]: ins.args[i + 1] for i in range(1, len(ins.args), 2)}
                    fnames = [f.name for f in rdecl.fields] if rdecl else [ins.args[i] for i in range(1, len(ins.args), 2)]
                    for fidx, fname in enumerate(fnames):
                        fv = fmap[fname]
                        _, fv_v = load_val(fv, val_types)
                        ft = _llvm_ty(_raw_tn(rdecl.fields[fidx].type_name), self.record_names, self.payload_enums) if rdecl else load_val(fv, val_types)[0]
                        is_last = (fidx == len(fnames) - 1)
                        dst_tmp = ins.result if is_last else self._next_tmp()
                        lines.append(f"  {dst_tmp} = insertvalue {rty} {cur}, {ft} {fv_v}, {fidx}")
                        cur = dst_tmp
                    initialize_result(ins.result, lines)
                elif op == "field.get" and ins.result:
                    rec_raw = _unwrap_ref_raw(raw_types.get(ins.args[0], ""))
                    rdecl = self.records.get(rec_raw)
                    fidx = next((idx for idx, f in enumerate(rdecl.fields) if f.name == ins.args[1]), 0) if rdecl else 0
                    source = ins.args[0]
                    if source in storage_slots and val_types.get(source) != "ptr":
                        ep = self._next_tmp()
                        fty = val_types.get(ins.result, "i32")
                        lines.append(f"  {ep} = getelementptr inbounds %rec.{rec_raw}, ptr {storage_slots[source]}, i32 0, i32 {fidx}")
                        lines.append(f"  {ins.result} = load {fty}, ptr {ep}")
                    else:
                        rty, rv = load_val(source, val_types)
                        if rty == "ptr":
                            ep = self._next_tmp()
                            fty = val_types.get(ins.result, "i32")
                            lines.append(f"  {ep} = getelementptr inbounds %rec.{rec_raw}, ptr {rv}, i32 0, i32 {fidx}")
                            lines.append(f"  {ins.result} = load {fty}, ptr {ep}")
                        else:
                            lines.append(f"  {ins.result} = extractvalue {rty} {rv}, {fidx}")
                    initialize_result(ins.result, lines)
                elif op == "field.set":
                    rec_raw = _unwrap_ref_raw(raw_types.get(ins.args[0], ""))
                    rdecl = self.records.get(rec_raw)
                    fidx = next((idx for idx, f in enumerate(rdecl.fields) if f.name == ins.args[1]), 0) if rdecl else 0
                    target = ins.args[0]
                    if target in storage_slots and val_types.get(target) != "ptr":
                        rty, pv = val_types[target], storage_slots[target]
                    else:
                        rty, pv = load_val(target, val_types)
                    vty, vv = load_val(ins.args[2], val_types)
                    if rty != "ptr":
                        pv = storage_slots.get(target) or ensure_slot(target, rty, pv, lines)
                    ep = self._next_tmp()
                    lines.append(f"  {ep} = getelementptr inbounds %rec.{rec_raw}, ptr {pv}, i32 0, i32 {fidx}")
                    lines.append(f"  store {vty} {vv}, ptr {ep}")
                elif op == "enum.make" and ins.result:
                    ename, vname = ins.args[0], ins.args[1]
                    if ename in self.enum_layouts:
                        _ety, tag_map, slot_map = self.enum_layouts[ename]
                        ety = f"%enum.{ename}"
                        tval = tag_map.get(vname, 0)
                        payloads = ins.args[2:]
                        cur = self._next_tmp() if payloads else ins.result
                        lines.append(f"  {cur} = insertvalue {ety} zeroinitializer, i32 {tval}, 0")
                        for pidx, pa in enumerate(payloads):
                            pty, pv = load_val(pa, val_types)
                            dst_tmp = ins.result if pidx == len(payloads) - 1 else self._next_tmp()
                            lines.append(f"  {dst_tmp} = insertvalue {ety} {cur}, {pty} {pv}, {slot_map[(vname, pidx)]}")
                            cur = dst_tmp
                    else:
                        tval = self.enum_unit_tags.get(ename, {}).get(vname, 0)
                        lines.append(f"  {ins.result} = add i32 0, {tval}")
                    initialize_result(ins.result, lines)
                elif op == "enum.is_tag" and ins.result:
                    sty, sv = load_val(ins.args[0], val_types)
                    ename, vname = ins.args[1], ins.args[2]
                    if ename in self.enum_layouts:
                        tval = self.enum_layouts[ename][1].get(vname, 0)
                        treg = self._next_tmp()
                        lines.append(f"  {treg} = extractvalue {sty} {sv}, 0")
                    else:
                        tval = self.enum_unit_tags.get(ename, {}).get(vname, 0)
                        treg = sv
                    lines.append(f"  {ins.result} = icmp eq i32 {treg}, {tval}")
                elif op == "enum.field" and ins.result:
                    sty, sv = load_val(ins.args[0], val_types)
                    ename, vname, fidx = ins.args[1], ins.args[2], int(ins.args[3])
                    slot_idx = self.enum_layouts[ename][2][(vname, fidx)]
                    lines.append(f"  {ins.result} = extractvalue {sty} {sv}, {slot_idx}")
                elif op in {"borrow.var", "borrow.val"} and ins.result:
                    source = ins.args[0]
                    if op == "borrow.var" and source in storage_slots:
                        slot = storage_slots[source]
                    else:
                        vty, vv = load_val(source, val_types)
                        if op == "borrow.var":
                            slot = storage_slots.get(source) or ensure_slot(source, vty, vv, lines)
                        else:
                            slot = self._next_tmp()
                            lines.append(f"  {slot} = alloca {vty}")
                            lines.append(f"  store {vty} {vv}, ptr {slot}")
                    lines.append(f"  {ins.result} = getelementptr i8, ptr {slot}, i32 0")
                elif op == "borrow.field" and ins.result:
                    rec_raw = _unwrap_ref_raw(raw_types.get(ins.args[0], ""))
                    rdecl = self.records.get(rec_raw)
                    fidx = next((idx for idx, f in enumerate(rdecl.fields) if f.name == ins.args[1]), 0) if rdecl else 0
                    source = ins.args[0]
                    if source in storage_slots and val_types.get(source) != "ptr":
                        base_ptr = storage_slots[source]
                    else:
                        rty, rv = load_val(source, val_types)
                        if rty == "ptr":
                            base_ptr = rv
                        else:
                            base_ptr = storage_slots.get(source) or ensure_slot(source, rty, rv, lines)
                    lines.append(f"  {ins.result} = getelementptr inbounds %rec.{rec_raw}, ptr {base_ptr}, i32 0, i32 {fidx}")
                elif op == "borrow.index" and ins.result:
                    # A borrowed place may still be a reference to the collection.
                    # Map and Ref<Map> are both ptr, but only the latter needs a load.
                    raw = raw_types.get(ins.args[0], "Array<Int32>")
                    arr_raw = _unwrap_ref_raw(raw)
                    _, av = load_val(ins.args[0])
                    if arr_raw != raw:
                        ty = _llvm_ty(arr_raw, self.record_names, self.payload_enums)
                        tmp = self._next_tmp()
                        lines.append(f"  {tmp} = load {ty}, ptr {av}")
                        av = tmp
                    if arr_raw.startswith("Map<"):
                        self.rt_symbols.add("map_borrow")
                        key = value_slot(ins.args[1])
                        lines.append(f"  {ins.result} = call ptr @lf_llvm_map_borrow(ptr {av}, ptr {key})")
                        continue
                    eraw = arr_raw[6:-1].strip() if arr_raw.startswith("Array<") else "Int32"
                    ety = _llvm_ty(eraw, self.record_names, self.payload_enums)
                    _, iv = load_val(ins.args[1], val_types)
                    check_index(av, iv)
                    bp = self._next_tmp()
                    lines.append(f"  {bp} = extractvalue {{ i32, ptr }} {av}, 1")
                    lines.append(f"  {ins.result} = getelementptr inbounds {ety}, ptr {bp}, i32 {iv}")
                elif op == "deref.get" and ins.result:
                    lty = val_types.get(ins.result, "i32")
                    _, pv = load_val(ins.args[0], val_types)
                    lines.append(f"  {ins.result} = load {lty}, ptr {pv}")
                    initialize_result(ins.result, lines)
                elif op == "deref.set":
                    _, pv = load_val(ins.args[0], val_types)
                    vty, vv = load_val(ins.args[1], val_types)
                    lines.append(f"  store {vty} {vv}, ptr {pv}")
                elif op == "unary.-" and ins.result:
                    ty, vv = load_val(ins.args[0], val_types)
                    if ty == "double":
                        lines.append(f"  {ins.result} = fneg double {vv}")
                    else:
                        lines.append(f"  {ins.result} = sub {ty} 0, {vv}")
                elif op == "unary.!" and ins.result:
                    _, vv = load_val(ins.args[0], val_types)
                    lines.append(f"  {ins.result} = xor i1 {vv}, true")
                elif op in ("text.join_len", "text.join_eq") or (op == "+" and raw_types.get(ins.result) == "Text"):
                    operands = []
                    for arg in ins.args[:2]:
                        ty, value = load_val(arg)
                        if ty == "i8":
                            slot = scratch_slot("[2 x i8]")
                            lines.append(f"  store [2 x i8] zeroinitializer, ptr {slot}")
                            lines.append(f"  store i8 {value}, ptr {slot}")
                            value = slot
                        operands.append(f"ptr {value}")
                    pair = ", ".join(operands)
                    if op == "text.join_len":
                        self.rt_symbols.add("text_join_len")
                        lines.append(f"  {ins.result} = call i32 @lf_llvm_text_join_len({pair})")
                    elif op == "text.join_eq":
                        self.rt_symbols.add("text_join_eq")
                        _, other = load_val(ins.args[2])
                        match = self._next_tmp()
                        lines.append(f"  {match} = call i32 @lf_llvm_text_join_eq({pair}, ptr {other})")
                        pred = "ne" if ins.args[3] == "==" else "eq"
                        lines.append(f"  {ins.result} = icmp {pred} i32 {match}, 0")
                    else:
                        self.rt_symbols.add("text_concat")
                        lines.append(f"  {ins.result} = call ptr @lf_llvm_text_concat({pair})")
                elif op in _INT_ARITH and ins.result:
                    ty, lv = load_val(ins.args[0], val_types)
                    _, rv = load_val(ins.args[1], val_types)
                    llvm_op = _FLOAT_ARITH[op] if ty == "double" and op in _FLOAT_ARITH else _INT_ARITH[op]
                    bits = UINT_BITS.get(raw_types.get(ins.result))
                    if bits:
                        llvm_op = {"/": "udiv", "%": "urem", ">>": "lshr"}.get(op, llvm_op)
                        if op in {"/", "%"}:
                            self.needs_integer_guard = True
                            ok = self._next_tmp()
                            lines.append(f"  {ok} = icmp ne {ty} {rv}, 0")
                            lines.append(f"  call void @lf.check_integer(i1 {ok})")
                        if op in {"<<", ">>"}:
                            amount = self._next_tmp()
                            lines.append(f"  {amount} = and {ty} {rv}, {bits - 1}")
                            rv = amount
                    lines.append(f"  {ins.result} = {llvm_op} {ty} {lv}, {rv}")
                elif op in _INT_CMP and ins.result:
                    ty, lv = load_val(ins.args[0], val_types)
                    _, rv = load_val(ins.args[1], val_types)
                    raw = raw_types.get(ins.args[0], "")
                    if op in {"==", "!="} and (raw in self.payload_enums or raw in self.records
                                               or raw.startswith(("Array<", "Tuple<"))):
                        helper = self._equality_helper(raw)
                        result = ins.result if op == "==" else self._next_tmp()
                        lines.append(f"  {result} = call i1 {helper}({ty} {lv}, {ty} {rv})")
                        if op == "!=":
                            lines.append(f"  {ins.result} = xor i1 {result}, true")
                    elif raw == "Text":
                        self.rt_symbols.add("text_cmp")
                        cmp = self._next_tmp()
                        lines.append(f"  {cmp} = call i32 @lf_llvm_text_cmp(ptr {lv}, ptr {rv})")
                        lines.append(f"  {ins.result} = icmp {_INT_CMP[op]} i32 {cmp}, 0")
                    elif ty == "%lf.bytes":
                        self.bytes_helpers.add("bytes_cmp")
                        cmp = self._next_tmp()
                        lines.append(f"  {cmp} = call i32 @lf.bytes_cmp(%lf.bytes {lv}, %lf.bytes {rv})")
                        lines.append(f"  {ins.result} = icmp {_INT_CMP[op]} i32 {cmp}, 0")
                    elif ty == "double":
                        lines.append(f"  {ins.result} = fcmp {_FLOAT_CMP[op]} double {lv}, {rv}")
                    else:
                        pred = _INT_CMP[op]
                        if pred.startswith("s") and any(raw_types.get(a) in UINT_BITS for a in ins.args):
                            pred = "u" + pred[1:]
                        lines.append(f"  {ins.result} = icmp {pred} {ty} {lv}, {rv}")
                elif op == "try.unwrap":
                    if (is_task and not is_async_task) or not fn.return_type.startswith("Result<"):
                        raise LanFlowError("LLVM requires a Result-returning function for ?")
                    ty, value = load_val(ins.args[0])
                    label = try_labels[ins.result]
                    flag, error, propagated = self._next_tmp(), self._next_tmp(), self._next_tmp()
                    err_raw = _split_top_args(fn.return_type[7:-1])[1]
                    err_ty = _llvm_ty(err_raw, self.record_names, self.payload_enums)
                    if err_ty == "void":
                        err_ty = "i8"
                    lines.extend([
                        f"  {flag} = extractvalue {ty} {value}, 0",
                        f"  br i1 {flag}, label %{label}.ok, label %{label}.err",
                        f"{label}.err:",
                        f"  {error} = extractvalue {ty} {value}, 2",
                        f"  {propagated} = insertvalue {ret_ty} zeroinitializer, {err_ty} {error}, 2",
                    ])
                    if is_async_task:
                        self.rt_symbols.add("future_complete")
                        slot = scratch_slot(ret_ty)
                        lines.append(f"  store {ret_ty} {propagated}, ptr {slot}")
                        lines.append(f"  call void @lf_llvm_future_complete(ptr %_fut, ptr {slot})")
                        lines.append("  ret void")
                    else:
                        lines.append(f"  ret {ret_ty} {propagated}")
                    lines.extend([
                        f"{label}.ok:",
                        f"  {ins.result} = extractvalue {ty} {value}, 1",
                    ])
                elif op.startswith("call "):
                    callee = op[5:]
                    if callee == "file_cap":
                        lines.append(f"  {ins.result} = add i32 0, 0")
                        initialize_result(ins.result, lines)
                    elif callee in IO_DECLS:
                        if self.target.startswith("wasm"):
                            raise LanFlowError(f"WASM does not support {callee} yet")
                        self.rt_symbols.add(callee)
                        emit_io(lines, callee, ins.result, val_types.get(ins.result),
                                [load_val(a) for a in ins.args], self._next_tmp, scratch_slot)
                        if callee != "tcp_close":
                            initialize_result(ins.result, lines)
                    elif callee == "text_from_utf8":
                        self.rt_symbols.add(callee)
                        _, view = load_val(ins.args[0])
                        ty = val_types[ins.result]
                        slot = scratch_slot("ptr")
                        n, data, err, text, ok, tag, result = (self._next_tmp() for _ in range(7))
                        lines.extend([
                            f"  {n} = extractvalue %lf.bytes {view}, 0",
                            f"  {data} = extractvalue %lf.bytes {view}, 1",
                            f"  {err} = call ptr @lf_llvm_text_from_utf8(ptr {data}, i32 {n}, ptr {slot})",
                            f"  {text} = load ptr, ptr {slot}",
                            f"  {ok} = icmp eq ptr {err}, null",
                            f"  {tag} = insertvalue {ty} zeroinitializer, i1 {ok}, 0",
                            f"  {result} = insertvalue {ty} {tag}, ptr {text}, 1",
                            f"  {ins.result} = insertvalue {ty} {result}, ptr {err}, 2",
                        ])
                        initialize_result(ins.result, lines)
                    elif callee in {"bytes_from_text", "bytes_slice", "bytes_at", "bytes_len"}:
                        args = [load_val(a) for a in ins.args]
                        if callee == "bytes_len":
                            lines.append(f"  {ins.result} = extractvalue %lf.bytes {args[0][1]}, 0")
                        else:
                            self.bytes_helpers.add(callee)
                            ret = "i32" if callee == "bytes_at" else "%lf.bytes"
                            operands = ", ".join(f"{ty} {v}" for ty, v in args)
                            lines.append(f"  {ins.result} = call {ret} @lf.{callee}({operands})")
                        initialize_result(ins.result, lines)
                    elif callee in {"text_len", "text_byte_at"}:
                        self.rt_symbols.add(callee)
                        args = [load_val(a) for a in ins.args]
                        operands = ", ".join(f"{ty} {v}" for ty, v in args)
                        lines.append(f"  {ins.result} = call i32 @lf_llvm_{callee}({operands})")
                    elif callee == "text_split":
                        self.rt_symbols.add("text_split")
                        _, text = load_val(ins.args[0])
                        _, sep = load_val(ins.args[1])
                        count = scratch_slot("i32")
                        data, n, part = self._next_tmp(), self._next_tmp(), self._next_tmp()
                        lines.append(f"  {data} = call ptr @lf_llvm_text_split(ptr {text}, ptr {sep}, ptr {count})")
                        lines.append(f"  {n} = load i32, ptr {count}")
                        lines.append(f"  {part} = insertvalue {{ i32, ptr }} undef, i32 {n}, 0")
                        lines.append(f"  {ins.result} = insertvalue {{ i32, ptr }} {part}, ptr {data}, 1")
                        initialize_result(ins.result, lines)
                    elif callee == "text_join":
                        self.rt_symbols.add("text_join")
                        _, parts = load_val(ins.args[0])
                        _, sep = load_val(ins.args[1])
                        n, data = self._next_tmp(), self._next_tmp()
                        lines.append(f"  {n} = extractvalue {{ i32, ptr }} {parts}, 0")
                        lines.append(f"  {data} = extractvalue {{ i32, ptr }} {parts}, 1")
                        lines.append(f"  {ins.result} = call ptr @lf_llvm_text_join(i32 {n}, ptr {data}, ptr {sep})")
                        initialize_result(ins.result, lines)
                    elif callee == "print":
                        self.needs_printf = True
                        ty, av = load_val(ins.args[0], val_types)
                        fmt_str = "%s\n" if ty == "ptr" else ("%g\n" if ty == "double" else "%d\n")
                        if raw_types.get(ins.args[0]) == "Char":
                            fmt_str = "%c\n"
                        elif raw_types.get(ins.args[0]) in UINT_BITS:
                            fmt_str = "%llu\n" if ty == "i64" else "%u\n"
                        if ty in {"i1", "i8", "i16"}:
                            wide = self._next_tmp()
                            lines.append(f"  {wide} = zext {ty} {av} to i32")
                            ty, av = "i32", wide
                        sym, length = self._intern_str(fmt_str)
                        freg = self._next_tmp()
                        lines.append(f"  {freg} = getelementptr inbounds [{length} x i8], ptr {sym}, i32 0, i32 0")
                        call_tmp = self._next_tmp()
                        lines.append(f"  {call_tmp} = call i32 (ptr, ...) @printf(ptr {freg}, {ty} {av})")
                        if ins.result:
                            lines.append(f"  {ins.result} = add i32 0, 0")
                    elif callee == "len":
                        _, av = load_val(ins.args[0], val_types)
                        if ins.result:
                            if raw_types.get(ins.args[0], "").startswith("Map<"):
                                self.rt_symbols.add("map_len")
                                lines.append(f"  {ins.result} = call i32 @lf_llvm_map_len(ptr {av})")
                            else:
                                lines.append(f"  {ins.result} = extractvalue {{ i32, ptr }} {av}, 0")
                    elif callee in {"map_get", "map_contains"}:
                        _, value_raw = map_parts(ins.args[0])
                        found, out = emit_map_get(ins.args[0], ins.args[1], value_raw)
                        if callee == "map_contains":
                            lines.append(f"  {ins.result} = xor i1 {found}, false")
                        else:
                            opt_ty = _llvm_ty(f"Option<{value_raw}>", self.record_names, self.payload_enums)
                            val_ty = _llvm_ty(value_raw, self.record_names, self.payload_enums)
                            val = self._next_tmp()
                            first = self._next_tmp()
                            lines.append(f"  {val} = load {val_ty}, ptr {out}")
                            lines.append(f"  {first} = insertvalue {opt_ty} zeroinitializer, i1 {found}, 0")
                            lines.append(f"  {ins.result} = insertvalue {opt_ty} {first}, {val_ty} {val}, 1")
                    elif callee == "none":
                        lines.append(aggregate_copy(val_types[ins.result], "zeroinitializer", ins.result))
                    elif callee in {"ok", "err"}:
                        ty = val_types[ins.result]
                        ety, val = load_val(ins.args[0])
                        if ety == "void":
                            ety, val = "i8", "0"
                        base = "zeroinitializer"
                        if callee == "ok":
                            base = self._next_tmp()
                            lines.append(f"  {base} = insertvalue {ty} zeroinitializer, i1 true, 0")
                        index = 1 if callee == "ok" else 2
                        lines.append(f"  {ins.result} = insertvalue {ty} {base}, {ety} {val}, {index}")
                    elif callee == "$result_error":
                        ty, val = load_val(ins.args[0])
                        lines.append(f"  {ins.result} = extractvalue {ty} {val}, 2")
                    elif callee in {"is_some", "is_ok"}:
                        ty, val = load_val(ins.args[0], val_types)
                        lines.append(f"  {ins.result} = extractvalue {ty} {val}, 0")
                    elif callee == "unwrap":
                        ty, val = load_val(ins.args[0], val_types)
                        flag = self._next_tmp()
                        lines.append(f"  {flag} = extractvalue {ty} {val}, 0")
                        self.needs_abort = True
                        lines.append(f"  call void @lf_option_check_some(i1 {flag})")
                        lines.append(f"  {ins.result} = extractvalue {ty} {val}, 1")
                    elif callee == "some":
                        ety, val = load_val(ins.args[0], val_types)
                        if ety == "void":
                            ety, val = "i8", "0"
                        opt_ty = f"{{ i1, {ety} }}"
                        first = self._next_tmp()
                        lines.append(f"  {first} = insertvalue {opt_ty} zeroinitializer, i1 true, 0")
                        lines.append(f"  {ins.result} = insertvalue {opt_ty} {first}, {ety} {val}, 1")
                    elif callee == "channel":
                        self.rt_symbols.add("chan_new")
                        elem_raw = _split_top_args(raw_types[ins.result][8:-1])[0]
                        elem_ty = _llvm_ty(elem_raw, self.record_names, self.payload_enums)
                        size = self._size_of(elem_ty if elem_ty != "void" else "i8", lines)
                        _, cap = load_val(ins.args[0], val_types)
                        lines.append(f"  {ins.result} = call ptr @lf_llvm_chan_new(i32 {cap}, i32 {size})")
                    elif callee == "send":
                        self.rt_symbols.add("chan_send")
                        _, ch = load_val(ins.args[0], val_types)
                        val = value_slot(ins.args[1])
                        lines.append(f"  call void @lf_llvm_chan_send(ptr {ch}, ptr {val})")
                    elif callee == "cancel_token":
                        self.rt_symbols.add("cancel_token")
                        lines.append(f"  {ins.result} = call ptr @lf_llvm_cancel_token()")
                    elif callee in {"cancel", "is_cancelled"}:
                        self.rt_symbols.add(callee)
                        _, token = load_val(ins.args[0])
                        if callee == "cancel":
                            lines.append(f"  call void @lf_llvm_cancel(ptr {token})")
                        else:
                            lines.append(f"  {ins.result} = call i1 @lf_llvm_is_cancelled(ptr {token})")
                    elif callee == "recv_cancel":
                        self.rt_symbols.add("recv_cancel")
                        _, ch = load_val(ins.args[0])
                        _, token = load_val(ins.args[1])
                        opt = val_types[ins.result]
                        elem = _llvm_ty(raw_types[ins.result][7:-1], self.record_names, self.payload_enums)
                        slot = scratch_slot(elem)
                        has, val, result = self._next_tmp(), self._next_tmp(), self._next_tmp()
                        lines.append(f"  store {elem} zeroinitializer, ptr {slot}")
                        lines.append(f"  {has} = call i1 @lf_llvm_recv_cancel(ptr {ch}, ptr {token}, ptr {slot})")
                        lines.append(f"  {val} = load {elem}, ptr {slot}")
                        lines.append(f"  {result} = insertvalue {opt} zeroinitializer, i1 {has}, 0")
                        lines.append(f"  {ins.result} = insertvalue {opt} {result}, {elem} {val}, 1")
                    elif callee == "recv":
                        self.rt_symbols.add("chan_recv")
                        _, ch = load_val(ins.args[0], val_types)
                        ty = val_types[ins.result]
                        slot = scratch_slot(ty)
                        lines.append(f"  call void @lf_llvm_chan_recv(ptr {ch}, ptr {slot})")
                        lines.append(f"  {ins.result} = load {ty}, ptr {slot}")
                    elif callee == "close":
                        self.rt_symbols.add("chan_close")
                        _, ch = load_val(ins.args[0], val_types)
                        lines.append(f"  call void @lf_llvm_chan_close(ptr {ch})")
                    elif callee == "sleep_ms":
                        self.rt_symbols.add("sleep_ms")
                        _, ms = load_val(ins.args[0], val_types)
                        lines.append(f"  call void @lf_llvm_sleep_ms(i32 {ms})")
                    elif callee in {"atomic", "atomic_load", "atomic_store", "atomic_add"}:
                        symbol = {"atomic": "atomic_new_i32", "atomic_load": "atomic_load_i32", "atomic_store": "atomic_store_i32", "atomic_add": "atomic_add_i32"}[callee]
                        self.rt_symbols.add(symbol)
                        args = [load_val(a, val_types)[1] for a in ins.args]
                        if callee == "atomic":
                            lines.append(f"  {ins.result} = call ptr @lf_llvm_{symbol}(i32 {args[0]})")
                        elif callee == "atomic_load":
                            lines.append(f"  {ins.result} = call i32 @lf_llvm_{symbol}(ptr {args[0]})")
                        elif callee == "atomic_add":
                            lines.append(f"  {ins.result} = call i32 @lf_llvm_{symbol}(ptr {args[0]}, i32 {args[1]})")
                        else:
                            lines.append(f"  call void @lf_llvm_{symbol}(ptr {args[0]}, i32 {args[1]})")
                    elif callee in {"mutex", "lock", "unlock", "mutex_get", "mutex_set"}:
                        symbol = {"mutex": "mutex_new", "lock": "mutex_lock", "unlock": "mutex_unlock", "mutex_get": "mutex_get", "mutex_set": "mutex_set"}[callee]
                        self.rt_symbols.add(symbol)
                        _, m = load_val(ins.args[0], val_types)
                        if callee == "mutex":
                            slot = value_slot(ins.args[0])
                            size = self._size_of(val_types.get(ins.args[0], "i32"), lines)
                            lines.append(f"  {ins.result} = call ptr @lf_llvm_mutex_new(i32 {size}, ptr {slot})")
                        elif callee in {"lock", "unlock"}:
                            lines.append(f"  call void @lf_llvm_{symbol}(ptr {m})")
                        elif callee == "mutex_get":
                            ty = val_types[ins.result]
                            slot = scratch_slot(ty)
                            lines.append(f"  call void @lf_llvm_mutex_get(ptr {m}, ptr {slot})")
                            lines.append(f"  {ins.result} = load {ty}, ptr {slot}")
                        else:
                            slot = value_slot(ins.args[1])
                            lines.append(f"  call void @lf_llvm_mutex_set(ptr {m}, ptr {slot})")
                    elif callee == "select":
                        self.rt_symbols.add("select_poll")
                        arg_raw = raw_types.get(ins.args[0], "")
                        if arg_raw.startswith("Array<"):
                            _, arr = load_val(ins.args[0], val_types)
                            count = self._next_tmp()
                            data = self._next_tmp()
                            lines.append(f"  {count} = extractvalue {{ i32, ptr }} {arr}, 0")
                            lines.append(f"  {data} = extractvalue {{ i32, ptr }} {arr}, 1")
                            charr, n = data, count
                        else:
                            _, ch = load_val(ins.args[0], val_types)
                            charr = scratch_slot("ptr")
                            lines.append(f"  store ptr {ch}, ptr {charr}")
                            n = "1"
                        picked = self._next_tmp()
                        has = self._next_tmp()
                        elem_raw = _split_top_args(raw_types[ins.result][7:-1])[0]
                        elem_ty = _llvm_ty(elem_raw, self.record_names, self.payload_enums)
                        slot = scratch_slot(elem_ty)
                        opt_tmp = self._next_tmp()
                        opt_ty = val_types[ins.result]
                        lines.append(f"  store {elem_ty} zeroinitializer, ptr {slot}")
                        lines.append(f"  {picked} = call i32 @lf_llvm_select_poll(ptr {charr}, i32 {n}, ptr {slot})")
                        lines.append(f"  {has} = icmp sge i32 {picked}, 0")
                        val = self._next_tmp()
                        lines.append(f"  {val} = load {elem_ty}, ptr {slot}")
                        lines.append(f"  {opt_tmp} = insertvalue {opt_ty} zeroinitializer, i1 {has}, 0")
                        lines.append(f"  {ins.result} = insertvalue {opt_ty} {opt_tmp}, {elem_ty} {val}, 1")
                    else:
                        sig_ret, sig_params = self.fn_sigs.get(callee, ("i32", []))
                        if callee in self.foreign_wrappers:
                            callee = "lf.c." + callee
                        typed_args = []
                        for i, a in enumerate(ins.args):
                            aty, av = load_val(a, val_types)
                            if i < len(sig_params):
                                aty = sig_params[i]
                            typed_args.append(f"{aty} {av}")
                        if sig_ret == "void":
                            lines.append(f"  call void @{callee}({', '.join(typed_args)})")
                        elif ins.result:
                            lines.append(f"  {ins.result} = call {sig_ret} @{callee}({', '.join(typed_args)})")
                        else:
                            lines.append(f"  {self._next_tmp()} = call {sig_ret} @{callee}({', '.join(typed_args)})")
                        if ins.result:
                            initialize_result(ins.result, lines)
                elif op in {"conc.spawn", "conc.async"}:
                    task_name = ins.args[0]
                    is_async = op == "conc.async"
                    self.rt_symbols.update(("rt_alloc", "rt_spawn_owned"))
                    if is_async:
                        self.rt_symbols.add("future_new")
                        elem_ty = _llvm_ty(ins.args[1], self.record_names, self.payload_enums)
                        size = self._size_of(elem_ty if elem_ty != "void" else "i8", lines)
                        lines.append(f"  {ins.result} = call ptr @lf_llvm_future_new(i32 {size})")
                    args = ins.args[2:] if is_async else ins.args[1:]
                    struct_ty = f"%targs.{task_name}"
                    size_ptr = self._next_tmp()
                    size64 = self._next_tmp()
                    raw = self._next_tmp()
                    lines.append(f"  {size_ptr} = getelementptr {struct_ty}, ptr null, i32 1")
                    lines.append(f"  {size64} = ptrtoint ptr {size_ptr} to {self.size_ty}")
                    lines.append(f"  {raw} = call ptr @lf_llvm_rt_alloc({self.size_ty} {size64})")
                    if is_async:
                        ep = self._next_tmp()
                        lines.append(f"  {ep} = getelementptr inbounds {struct_ty}, ptr {raw}, i32 0, i32 0")
                        lines.append(f"  store ptr {ins.result}, ptr {ep}")
                    for idx, arg in enumerate(args):
                        aty, av = load_val(arg, val_types)
                        ep = self._next_tmp()
                        lines.append(f"  {ep} = getelementptr inbounds {struct_ty}, ptr {raw}, i32 0, i32 {idx + int(is_async)}")
                        lines.append(f"  store {aty} {av}, ptr {ep}")
                    lines.append(f"  call void @lf_llvm_rt_spawn_owned(ptr @{task_name}, ptr {raw})")
                elif op == "conc.await":
                    self.rt_symbols.add("future_await")
                    _, fut = load_val(ins.args[0], val_types)
                    elem_ty = val_types.get(ins.result, "i32")
                    slot = scratch_slot(elem_ty if elem_ty != "void" else "i8")
                    lines.append(f"  call void @lf_llvm_future_await(ptr {fut}, ptr {slot})")
                    if elem_ty != "void":
                        lines.append(f"  {ins.result} = load {elem_ty}, ptr {slot}")
                elif op == "conc.select_pick":
                    self.rt_symbols.add("select_pick")
                    sid, default = ins.args[:2]
                    channels = tuple(ins.args[2::2])
                    storage_ty = f"[{max(1, len(channels))} x ptr]"
                    arr = scratch_slot(storage_ty)
                    outputs = scratch_slot(storage_ty)
                    for idx, ch_arg in enumerate(channels):
                        _, ch = load_val(ch_arg, val_types)
                        for base, ptr in ((arr, ch), (outputs, select_slots[sid, idx])):
                            ep = self._next_tmp()
                            lines.append(f"  {ep} = getelementptr inbounds {storage_ty}, ptr {base}, i32 0, i32 {idx}")
                            lines.append(f"  store ptr {ptr}, ptr {ep}")
                    lines.append(f"  {ins.result} = call i32 @lf_llvm_select_pick(ptr {arr}, i32 {len(channels)}, i32 {default}, ptr {outputs})")
                elif op == "conc.select_take":
                    slot = select_slots[ins.args[0], int(ins.args[1])]
                    ty = val_types[ins.result]
                    lines.append(f"  {ins.result} = load {ty}, ptr {slot}")
                elif op == "closure.make" and ins.result:
                    tname, _ft_str, cap_args = ins.args[0], ins.args[1], ins.args[2:]
                    if not cap_args:
                        t0 = self._next_tmp()
                        lines.append(f"  {t0} = insertvalue {{ ptr, ptr }} undef, ptr null, 0")
                        lines.append(f"  {ins.result} = insertvalue {{ ptr, ptr }} {t0}, ptr @{tname}, 1")
                    else:
                        env_ty = f"%env.{tname}"
                        szp = self._next_tmp()
                        sz = self._next_tmp()
                        env_ptr = self._next_tmp()
                        lines.append(f"  {szp} = getelementptr {env_ty}, ptr null, i32 1")
                        if self.target.startswith("wasm32"):
                            self.needs_wasm_alloc = True
                            lines.append(f"  {sz} = ptrtoint ptr {szp} to i32")
                            lines.append(f"  {env_ptr} = call ptr @_lf_wasm_alloc(i32 {sz})")
                        else:
                            self.needs_malloc = True
                            lines.append(f"  {sz} = ptrtoint ptr {szp} to i64")
                            lines.append(f"  {env_ptr} = call ptr @malloc(i64 {sz})")
                        for idx, carg in enumerate(cap_args):
                            cty, cv = load_val(carg, val_types)
                            cep = self._next_tmp()
                            lines.append(f"  {cep} = getelementptr inbounds {env_ty}, ptr {env_ptr}, i32 0, i32 {idx}")
                            lines.append(f"  store {cty} {cv}, ptr {cep}")
                        t0 = self._next_tmp()
                        lines.append(f"  {t0} = insertvalue {{ ptr, ptr }} undef, ptr {env_ptr}, 0")
                        lines.append(f"  {ins.result} = insertvalue {{ ptr, ptr }} {t0}, ptr @{tname}, 1")
                    initialize_result(ins.result, lines)
                elif op == "closure.call":
                    callee_reg, fn_raw, call_args = ins.args[0], ins.args[1].strip(), ins.args[2:]
                    parts = _split_top_args(fn_raw[3:-1]) if (fn_raw.startswith("Fn<") and fn_raw.endswith(">")) else ["Unit"]
                    param_raws = parts[:-1]
                    ret_raw = parts[-1] if parts else "Unit"
                    fn_ret_ty = _llvm_ty(ret_raw, self.record_names, self.payload_enums)
                    _, fn_pair = load_val(callee_reg, val_types)
                    env_ptr = self._next_tmp()
                    fn_ptr = self._next_tmp()
                    lines.append(f"  {env_ptr} = extractvalue {{ ptr, ptr }} {fn_pair}, 0")
                    lines.append(f"  {fn_ptr} = extractvalue {{ ptr, ptr }} {fn_pair}, 1")
                    typed_args = [f"ptr {env_ptr}"]
                    for i, a in enumerate(call_args):
                        aty, av = load_val(a, val_types)
                        if i < len(param_raws):
                            aty = _llvm_ty(param_raws[i], self.record_names, self.payload_enums)
                        typed_args.append(f"{aty} {av}")
                    if fn_ret_ty == "void":
                        lines.append(f"  call void {fn_ptr}({', '.join(typed_args)})")
                    elif ins.result:
                        lines.append(f"  {ins.result} = call {fn_ret_ty} {fn_ptr}({', '.join(typed_args)})")
                    else:
                        lines.append(f"  {self._next_tmp()} = call {fn_ret_ty} {fn_ptr}({', '.join(typed_args)})")
                    if ins.result and fn_ret_ty != "void":
                        initialize_result(ins.result, lines)
                else:
                    raise LanFlowError(f"LLVM backend does not yet support SSA op '{op}'")
                cleanup(releases)
            flush_deferred_phi_stores()
            if not terminated:
                if bi + 1 == len(fn.blocks):
                    cleanup(release_on_return)
                if bi + 1 < len(fn.blocks):
                    lines.append(f"  br label %{labels[fn.blocks[bi + 1].name]}")
                elif is_task:
                    if is_async_task:
                        self.rt_symbols.add("future_complete")
                        slot = self._next_tmp()
                        ty = ret_ty if ret_ty != "void" else "i8"
                        lines.append(f"  {slot} = alloca {ty}")
                        lines.append(f"  store {ty} zeroinitializer, ptr {slot}")
                        lines.append(f"  call void @lf_llvm_future_complete(ptr %_fut, ptr {slot})")
                    lines.append("  ret void")
                elif ret_ty == "void":
                    if is_main:
                        lines.append("  call void @lf_llvm_rt_join_all()")
                    lines.append("  ret void")
                else:
                    if is_main:
                        lines.append("  call void @lf_llvm_rt_join_all()")
                    lines.append(f"  ret {ret_ty} 0")
        lines[entry_pos:entry_pos] = entry_allocas
        lines.append("}")
        return lines

    def emit(self) -> LLVMModule:
        fn_blocks: list[str] = []
        for fn in self.module.functions:
            is_closure = getattr(fn, "task_kind", "") == "closure"
            fn_blocks.append("\n".join(self._emit_fn(fn, is_closure=is_closure)))

        header = [
            f'; LanFlow LLVM IR ({self.target})',
            f'target triple = "{self.target}"',
        ]
        if self.target.startswith("wasm32"):
            header.append('target datalayout = "e-m:e-p:32:32-i64:64-n32:64-S128"')
        header.append("")
        for rname, rdecl in self.records.items():
            ftys = ", ".join(_llvm_ty(_raw_tn(f.type_name), self.record_names, self.payload_enums) for f in rdecl.fields)
            header.append(f"%rec.{rname} = type {{ {ftys} }}")
        for ename, (ety, _, _) in self.enum_layouts.items():
            header.append(f"%enum.{ename} = type {ety}")
        for cname, cstruct in self.env_structs:
            header.append(f"%env.{cname} = type {cstruct}")
        for tname, tstruct in self.task_structs:
            header.append(f"%targs.{tname} = type {tstruct}")
        if self.records or self.enum_layouts or self.env_structs or self.task_structs:
            header.append("")
        if self.needs_wasm_alloc:
            header.extend([
                "@_lf_wasm_heap = internal global [65536 x i8] zeroinitializer, align 16",
                "@_lf_wasm_hp = internal global i32 0, align 4",
                "define internal ptr @_lf_wasm_alloc(i32 %sz) {",
                "  %aligned = add i32 %sz, 7",
                "  %masked = and i32 %aligned, -8",
                "  %cur = load i32, ptr @_lf_wasm_hp, align 4",
                "  %nxt = add i32 %cur, %masked",
                "  store i32 %nxt, ptr @_lf_wasm_hp, align 4",
                "  %p = getelementptr inbounds [65536 x i8], ptr @_lf_wasm_heap, i32 0, i32 %cur",
                "  ret ptr %p",
                "}",
                "",
            ])
        for sym, c_data, length in self.str_globals:
            header.append(f"{sym} = private unnamed_addr constant [{length} x i8] {c_data}, align 1")
        if self.str_globals:
            header.append("")
        if self.needs_printf:
            header.append("declare i32 @printf(ptr, ...)")
        if self.needs_malloc:
            header.append(f"declare ptr @malloc({self.size_ty})")
        header.append("declare i32 @llvm.fptosi.sat.i32.f64(double)")
        if self.needs_integer_guard or self.needs_index_check:
            header.append("declare void @llvm.trap()")
        if self.needs_integer_guard:
            header.extend([
                "define internal void @lf.check_integer(i1 %ok) {",
                "  br i1 %ok, label %valid, label %invalid",
                "invalid:",
                "  call void @llvm.trap()",
                "  unreachable",
                "valid:",
                "  ret void",
                "}",
            ])
        if self.needs_index_check:
            header.extend([
                "define internal void @lf.check_index(i32 %index, i32 %length) {",
                "entry:",
                "  %ok = icmp ult i32 %index, %length",
                "  br i1 %ok, label %valid, label %invalid",
                "invalid:",
                "  call void @llvm.trap()",
                "  unreachable",
                "valid:",
                "  ret void",
                "}",
            ])
        if self.needs_abort:
            header.extend([
                "declare void @abort()",
                "define internal void @lf_option_check_some(i1 %present) {",
                "entry:",
                "  br i1 %present, label %ok, label %bad",
                "bad:",
                "  call void @abort()",
                "  unreachable",
                "ok:",
                "  ret void",
                "}",
            ])
        rt_decls = {
            **IO_DECLS,
            "external_bytes": "ptr @lf_llvm_external_bytes(ptr, i32)",
            **{f"{kind}_free": f"void @lf_llvm_{kind}_free(ptr)"
               for kind in ("map", "future", "atomic", "channel", "mutex", "cancel_token")},
            "text_join_len": "i32 @lf_llvm_text_join_len(ptr, ptr)",
            "text_join_eq": "i32 @lf_llvm_text_join_eq(ptr, ptr, ptr)",
            "text_from_utf8": "ptr @lf_llvm_text_from_utf8(ptr, i32, ptr)",
            "text_len": "i32 @lf_llvm_text_len(ptr)",
            "text_byte_at": "i32 @lf_llvm_text_byte_at(ptr, i32)",
            "text_split": "ptr @lf_llvm_text_split(ptr, ptr, ptr)",
            "text_join": "ptr @lf_llvm_text_join(i32, ptr, ptr)",
            "text_concat": "ptr @lf_llvm_text_concat(ptr, ptr)",
            "text_cmp": "i32 @lf_llvm_text_cmp(ptr, ptr)",
            "rt_init_small": "void @lf_llvm_rt_init_small()",
            "rt_init": "void @lf_llvm_rt_init()", "rt_join_all": "void @lf_llvm_rt_join_all()",
            "rt_alloc": f"ptr @lf_llvm_rt_alloc({self.size_ty})",
            "rt_spawn_owned": "void @lf_llvm_rt_spawn_owned(ptr, ptr)",
            "soa_pack_i32": "ptr @lf_llvm_soa_pack_i32(ptr, i32, i32, i32)",
            "soa_free": "void @lf_llvm_soa_free(ptr)",
            "map_new": "ptr @lf_llvm_map_new(i32, i32)", "map_set": "void @lf_llvm_map_set(ptr, ptr, ptr)",
            "map_borrow": "ptr @lf_llvm_map_borrow(ptr, ptr)",
            "map_get": "i1 @lf_llvm_map_get(ptr, ptr, ptr)", "map_len": "i32 @lf_llvm_map_len(ptr)",
            "chan_new": "ptr @lf_llvm_chan_new(i32, i32)", "chan_send": "void @lf_llvm_chan_send(ptr, ptr)",
            "chan_recv": "void @lf_llvm_chan_recv(ptr, ptr)", "chan_close": "void @lf_llvm_chan_close(ptr)",
            "cancel_token": "ptr @lf_llvm_cancel_token()", "cancel": "void @lf_llvm_cancel(ptr)",
            "is_cancelled": "i1 @lf_llvm_is_cancelled(ptr)",
            "recv_cancel": "i1 @lf_llvm_recv_cancel(ptr, ptr, ptr)",
            "future_new": "ptr @lf_llvm_future_new(i32)", "future_complete": "void @lf_llvm_future_complete(ptr, ptr)",
            "future_await": "void @lf_llvm_future_await(ptr, ptr)",
            "select_pick": "i32 @lf_llvm_select_pick(ptr, i32, i32, ptr)",
            "select_poll": "i32 @lf_llvm_select_poll(ptr, i32, ptr)",
            "atomic_new_i32": "ptr @lf_llvm_atomic_new_i32(i32)",
            "atomic_load_i32": "i32 @lf_llvm_atomic_load_i32(ptr)",
            "atomic_store_i32": "void @lf_llvm_atomic_store_i32(ptr, i32)",
            "parallel_counter_free": "void @lf_llvm_parallel_counter_free(ptr)",
            "parallel_done_free": "void @lf_llvm_parallel_done_free(ptr)",
            "sleep_ms": "void @lf_llvm_sleep_ms(i32)",
            "atomic_add_i32": "i32 @lf_llvm_atomic_add_i32(ptr, i32)",
            "mutex_new": "ptr @lf_llvm_mutex_new(i32, ptr)",
            "mutex_lock": "void @lf_llvm_mutex_lock(ptr)", "mutex_unlock": "void @lf_llvm_mutex_unlock(ptr)",
            "mutex_get": "void @lf_llvm_mutex_get(ptr, ptr)", "mutex_set": "void @lf_llvm_mutex_set(ptr, ptr)",
        }
        for symbol in sorted(self.rt_symbols):
            header.append("declare " + rt_decls[symbol])
        if any("%lf.bytes" in line for line in header + fn_blocks) or any(
            "%lf.bytes" in [result, *params] for result, params in self.fn_sigs.values()
        ):
            header.append("%lf.bytes = type { i32, ptr }")
        for ext in self.module.externs:
            if ext["name"] in self.foreign_wrappers:
                header.extend(self.foreign_wrappers[ext["name"]])
                continue
            er = _llvm_ty(ext.get("return_type", "Int32"))
            ep = ", ".join(_llvm_ty(t) for _, t in ext.get("params", []))
            header.append(f"declare {er} @{ext['name']}({ep})")
        if self.needs_printf or self.needs_malloc or self.needs_abort or self.rt_symbols or self.module.externs:
            header.append("")

        header.extend(_BYTES_HELPERS[name] for name in sorted(self.bytes_helpers))
        comparisons = [body for _, body in self.equality_helpers.values()]
        ir = "\n".join(header + comparisons + fn_blocks + self.loop_metadata).rstrip() + "\n"
        return LLVMModule(self.target, ir, [fn.name for fn in self.module.functions])


def emit_llvm(
    module: IRModule | Program,
    target: str = "x86_64-pc-windows-msvc",
    optimize: int = 2,
) -> LLVMModule:
    ir_module = lower_to_ssa(monomorphize_program(module)) if isinstance(module, Program) else module
    if optimize > 0:
        ir_module = optimize_ssa(ir_module, optimize)
    return _LLVMEmitter(ir_module, target).emit()
