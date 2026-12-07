from __future__ import annotations

import ast
from dataclasses import dataclass

from .ast import Program
from .errors import LanFlowError
from .ir import IRFunction, IRModule, lower_to_ssa, optimize_ssa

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
    "Unit": "void",
}

_INT_ARITH = {"+": "add", "-": "sub", "*": "mul", "/": "sdiv", "%": "srem", "&": "and", "|": "or", "^": "xor", "<<": "shl", ">>": "ashr", "&&": "and", "||": "or"}
_FLOAT_ARITH = {"+": "fadd", "-": "fsub", "*": "fmul", "/": "fdiv", "%": "frem"}
_INT_CMP = {"<": "slt", "<=": "sle", ">": "sgt", ">=": "sge", "==": "eq", "!=": "ne"}
_UINT_CMP = {"<": "ult", "<=": "ule", ">": "ugt", ">=": "uge", "==": "eq", "!=": "ne"}
_FLOAT_CMP = {"<": "olt", "<=": "ole", ">": "ogt", ">=": "oge", "==": "oeq", "!=": "one"}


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
        self.needs_malloc = False
        self.needs_free = False
        self.needs_abort = False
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
        for ext in module.externs:
            self.fn_sigs[ext["name"]] = (
                _llvm_ty(ext.get("return_type", "Int32"), self.record_names, self.payload_enums),
                [_llvm_ty(t, self.record_names, self.payload_enums) for _, t in ext.get("params", [])],
            )
        for fn in module.functions:
            self.fn_sigs[fn.name] = (
                _llvm_ty(fn.return_type, self.record_names, self.payload_enums),
                [_llvm_ty(t, self.record_names, self.payload_enums) for _, t in fn.params],
            )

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
            if "." in arg:
                float(arg)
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
        param_strs = (["ptr %_env"] if is_closure else []) + [
            f"{_llvm_ty(pt, self.record_names, self.payload_enums)} %{pn}" for pn, pt in fn.params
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
                        arr_raw = raw_types.get(ins.args[0], "Array<Int32>")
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
                        if ins.result and ins.result not in val_types:
                            val_types[ins.result] = "i32" if callee == "len" else self.fn_sigs.get(callee, ("i32", []))[0]
                    elif ins.op in _INT_ARITH or ins.op.startswith("unary."):
                        ty = self._op_arg(ins.args[0], val_types)[0] if ins.args else "i32"
                        val_types[ins.result] = ty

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
                    if place.startswith("%") and val_types.get(place) != "ptr":
                        addressable.add(place)
        storage_slots: dict[str, str] = {}
        slot_types: dict[str, str] = {}
        select_channels: dict[str, tuple[str, ...]] = {}
        current_lines = lines

        def load_val(arg: str, _unused=None) -> tuple[str, str]:
            """Read an SSA operand, loading the current value of mutable places."""
            ty, value = self._op_arg(arg, val_types)
            slot = storage_slots.get(arg)
            if slot is not None and ty != "ptr":
                tmp = self._next_tmp()
                current_lines.append(f"  {tmp} = load {ty}, ptr {slot}")
                return ty, tmp
            return ty, value

        def aggregate_copy(ty: str, value: str, result: str) -> str:
            if ty.startswith("%") or ty.startswith("{"):
                return f"  {result} = select i1 true, {ty} {value}, {ty} {value}"
            if ty == "double":
                return f"  {result} = fadd double 0.0, {value}"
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
            slot = self._next_tmp()
            lines.append(f"  {slot} = alloca {ty}")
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
            out = self._next_tmp()
            found = self._next_tmp()
            lines.append(f"  {out} = alloca {val_ty}")
            lines.append(f"  store {val_ty} zeroinitializer, ptr {out}")
            lines.append(f"  {found} = call i1 @lf_llvm_map_get(ptr {m}, ptr {key}, ptr {out})")
            return found, out

        for bi, blk in enumerate(fn.blocks):
            lines.append(f"{blk.name}:")
            if bi == 0:
                if is_main:
                    self.rt_symbols.update({"rt_init", "rt_join_all"})
                    lines.append("  call void @lf_llvm_rt_init()")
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
                    self.needs_free = True
                    if is_async_task:
                        fut_ep = self._next_tmp()
                        lines.append(f"  {fut_ep} = getelementptr inbounds %targs.{fn.name}, ptr %_raw, i32 0, i32 0")
                        lines.append(f"  %_fut = load ptr, ptr {fut_ep}")
                    for pidx, (pn, pt) in enumerate(fn.params):
                        ep = self._next_tmp()
                        pty = _llvm_ty(pt, self.record_names, self.payload_enums)
                        lines.append(f"  {ep} = getelementptr inbounds %targs.{fn.name}, ptr %_raw, i32 0, i32 {pidx + int(is_async_task)}")
                        lines.append(f"  %{pn} = load {pty}, ptr {ep}")
                    lines.append("  call void @free(ptr %_raw)")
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
                current_lines = lines
                op = ins.op
                if op == "param":
                    continue
                if op != "phi":
                    flush_deferred_phi_stores()
                if op == "jump":
                    lines.append(f"  br label %{ins.args[0]}")
                    terminated = True
                elif op == "br_if":
                    _, cond_v = load_val(ins.args[0], val_types)
                    lines.append(f"  br i1 {cond_v}, label %{ins.args[1]}, label %{ins.args[2]}")
                    terminated = True
                elif op == "ret":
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
                        pairs.append(f"[ {vv}, %{bname} ]")
                    lines.append(f"  {ins.result} = phi {rty} {', '.join(pairs)}")
                    initialize_result(ins.result, deferred_phi_stores)
                elif op == "move" and ins.result:
                    ty, vv = load_val(ins.args[0], val_types)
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
                    if src_ty == dst_ty:
                        lines.append(f"  {ins.result} = add {dst_ty} 0, {src_v}" if dst_ty != "double" else f"  {ins.result} = fadd double 0.0, {src_v}")
                    elif dst_ty == "double":
                        lines.append(f"  {ins.result} = sitofp {src_ty} {src_v} to double")
                    elif src_ty == "double":
                        lines.append(f"  {ins.result} = fptosi double {src_v} to {dst_ty}")
                    else:
                        lines.append(f"  {ins.result} = zext {src_ty} {src_v} to {dst_ty}" if src_ty in {"i1", "i8", "i16"} and dst_ty in {"i32", "i64"} else f"  {ins.result} = trunc {src_ty} {src_v} to {dst_ty}")
                elif op == "array.make" and ins.result:
                    elem_ty = _llvm_ty(ins.args[0], self.record_names, self.payload_enums)
                    elems = ins.args[1:]
                    n = len(elems)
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
                    lines.append(f"  {ins.result} = call ptr @lf_llvm_map_new(i32 {int(key_raw == 'Text')}, i32 {size})")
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
                    elif coll_raw.startswith("Tuple<") and coll_raw.endswith(">"):
                        tuple_ty, tv = load_val(ins.args[0], val_types)
                        lines.append(f"  {ins.result} = extractvalue {tuple_ty} {tv}, {int(ins.args[1])}")
                    else:
                        _, av = load_val(ins.args[0], val_types)
                        _, iv = load_val(ins.args[1], val_types)
                        elem_ty = val_types.get(ins.result, "i32")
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
                        ft = _llvm_ty(rdecl.fields[fidx].type_name.name, self.record_names, self.payload_enums) if rdecl else load_val(fv, val_types)[0]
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
                    if op == "borrow.var" and source in storage_slots and val_types.get(source) != "ptr":
                        slot = storage_slots[source]
                    else:
                        vty, vv = load_val(source, val_types)
                        if vty == "ptr":
                            slot = vv
                        elif op == "borrow.var":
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
                    arr_raw = raw_types.get(ins.args[0], "Array<Int32>")
                    eraw = arr_raw[6:-1].strip() if arr_raw.startswith("Array<") else "Int32"
                    ety = _llvm_ty(eraw, self.record_names, self.payload_enums)
                    _, av = load_val(ins.args[0], val_types)
                    _, iv = load_val(ins.args[1], val_types)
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
                elif op in _INT_ARITH and ins.result:
                    ty, lv = load_val(ins.args[0], val_types)
                    _, rv = load_val(ins.args[1], val_types)
                    llvm_op = _FLOAT_ARITH[op] if ty == "double" and op in _FLOAT_ARITH else _INT_ARITH[op]
                    lines.append(f"  {ins.result} = {llvm_op} {ty} {lv}, {rv}")
                elif op in _INT_CMP and ins.result:
                    ty, lv = load_val(ins.args[0], val_types)
                    _, rv = load_val(ins.args[1], val_types)
                    if ty == "double":
                        lines.append(f"  {ins.result} = fcmp {_FLOAT_CMP[op]} double {lv}, {rv}")
                    else:
                        lines.append(f"  {ins.result} = icmp {_INT_CMP[op]} {ty} {lv}, {rv}")
                elif op.startswith("call "):
                    callee = op[5:]
                    if callee == "print":
                        self.needs_printf = True
                        ty, av = load_val(ins.args[0], val_types)
                        fmt_str = "%s\n" if ty == "ptr" else ("%g\n" if ty == "double" else "%d\n")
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
                    elif callee == "is_some":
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
                    elif callee == "recv":
                        self.rt_symbols.add("chan_recv")
                        _, ch = load_val(ins.args[0], val_types)
                        ty = val_types[ins.result]
                        slot = self._next_tmp()
                        lines.append(f"  {slot} = alloca {ty}")
                        lines.append(f"  call void @lf_llvm_chan_recv(ptr {ch}, ptr {slot})")
                        lines.append(f"  {ins.result} = load {ty}, ptr {slot}")
                    elif callee == "close":
                        self.rt_symbols.add("chan_close")
                        _, ch = load_val(ins.args[0], val_types)
                        lines.append(f"  call void @lf_llvm_chan_close(ptr {ch})")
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
                            slot = self._next_tmp()
                            lines.append(f"  {slot} = alloca {ty}")
                            lines.append(f"  call void @lf_llvm_mutex_get(ptr {m}, ptr {slot})")
                            lines.append(f"  {ins.result} = load {ty}, ptr {slot}")
                        else:
                            slot = value_slot(ins.args[1])
                            lines.append(f"  call void @lf_llvm_mutex_set(ptr {m}, ptr {slot})")
                    elif callee == "select":
                        self.rt_symbols.update({"select_pick", "chan_recv"})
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
                            charr = self._next_tmp()
                            lines.append(f"  {charr} = alloca ptr")
                            lines.append(f"  store ptr {ch}, ptr {charr}")
                            n = "1"
                        picked = self._next_tmp()
                        lines.append(f"  {picked} = call i32 @lf_llvm_select_pick(ptr {charr}, i32 {n}, i32 1)")
                        has = self._next_tmp()
                        lines.append(f"  {has} = icmp sge i32 {picked}, 0")
                        elem_raw = _split_top_args(raw_types[ins.result][7:-1])[0]
                        elem_ty = _llvm_ty(elem_raw, self.record_names, self.payload_enums)
                        slot = self._next_tmp()
                        opt_tmp = self._next_tmp()
                        opt_ty = val_types[ins.result]
                        lines.append(f"  {slot} = alloca {elem_ty}")
                        lines.append(f"  store {elem_ty} zeroinitializer, ptr {slot}")
                        # The runtime accepts a null channel for an empty nonblocking poll.
                        chosen = self._next_tmp()
                        picked_ch = self._next_tmp()
                        safe_ch = self._next_tmp()
                        ep = self._next_tmp()
                        fallback = self._next_tmp()
                        lines.append(f"  {fallback} = alloca ptr")
                        lines.append(f"  store ptr null, ptr {fallback}")
                        lines.append(f"  {ep} = getelementptr ptr, ptr {charr}, i32 {picked}")
                        lines.append(f"  {chosen} = select i1 {has}, ptr {ep}, ptr {fallback}")
                        lines.append(f"  {picked_ch} = load ptr, ptr {chosen}")
                        lines.append(f"  {safe_ch} = select i1 {has}, ptr {picked_ch}, ptr null")
                        lines.append(f"  call void @lf_llvm_select_take(ptr {safe_ch}, ptr {slot})")
                        self.rt_symbols.add("select_take")
                        val = self._next_tmp()
                        lines.append(f"  {val} = load {elem_ty}, ptr {slot}")
                        lines.append(f"  {opt_tmp} = insertvalue {opt_ty} zeroinitializer, i1 {has}, 0")
                        lines.append(f"  {ins.result} = insertvalue {opt_ty} {opt_tmp}, {elem_ty} {val}, 1")
                    else:
                        sig_ret, sig_params = self.fn_sigs.get(callee, ("i32", []))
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
                    self.rt_symbols.add("rt_spawn")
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
                    self.needs_malloc = True
                    lines.append(f"  {size_ptr} = getelementptr {struct_ty}, ptr null, i32 1")
                    lines.append(f"  {size64} = ptrtoint ptr {size_ptr} to i64")
                    lines.append(f"  {raw} = call ptr @malloc(i64 {size64})")
                    if is_async:
                        ep = self._next_tmp()
                        lines.append(f"  {ep} = getelementptr inbounds {struct_ty}, ptr {raw}, i32 0, i32 0")
                        lines.append(f"  store ptr {ins.result}, ptr {ep}")
                    for idx, arg in enumerate(args):
                        aty, av = load_val(arg, val_types)
                        ep = self._next_tmp()
                        lines.append(f"  {ep} = getelementptr inbounds {struct_ty}, ptr {raw}, i32 0, i32 {idx + int(is_async)}")
                        lines.append(f"  store {aty} {av}, ptr {ep}")
                    lines.append(f"  call void @lf_llvm_rt_spawn(ptr @{task_name}, ptr {raw})")
                elif op == "conc.await":
                    self.rt_symbols.add("future_await")
                    _, fut = load_val(ins.args[0], val_types)
                    elem_ty = val_types.get(ins.result, "i32")
                    slot = self._next_tmp()
                    lines.append(f"  {slot} = alloca {elem_ty if elem_ty != 'void' else 'i8'}")
                    lines.append(f"  call void @lf_llvm_future_await(ptr {fut}, ptr {slot})")
                    if elem_ty != "void":
                        lines.append(f"  {ins.result} = load {elem_ty}, ptr {slot}")
                elif op == "conc.select_pick":
                    self.rt_symbols.add("select_pick")
                    sid, default = ins.args[:2]
                    channels = tuple(ins.args[2::2])
                    select_channels[sid] = channels
                    arr = self._next_tmp()
                    lines.append(f"  {arr} = alloca [{max(1, len(channels))} x ptr]")
                    for idx, ch_arg in enumerate(channels):
                        _, ch = load_val(ch_arg, val_types)
                        ep = self._next_tmp()
                        lines.append(f"  {ep} = getelementptr inbounds [{max(1, len(channels))} x ptr], ptr {arr}, i32 0, i32 {idx}")
                        lines.append(f"  store ptr {ch}, ptr {ep}")
                    lines.append(f"  {ins.result} = call i32 @lf_llvm_select_pick(ptr {arr}, i32 {len(channels)}, i32 {default})")
                elif op == "conc.select_take":
                    self.rt_symbols.add("select_take")
                    ch_arg = select_channels[ins.args[0]][int(ins.args[1])]
                    _, ch = load_val(ch_arg, val_types)
                    slot = self._next_tmp()
                    ty = val_types[ins.result]
                    lines.append(f"  {slot} = alloca {ty}")
                    lines.append(f"  call void @lf_llvm_select_take(ptr {ch}, ptr {slot})")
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
            flush_deferred_phi_stores()
            if not terminated:
                if bi + 1 < len(fn.blocks):
                    lines.append(f"  br label %{fn.blocks[bi + 1].name}")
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
            header.append("declare ptr @malloc(i64)")
        if self.needs_free:
            header.append("declare void @free(ptr)")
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
            "rt_init": "void @lf_llvm_rt_init()", "rt_join_all": "void @lf_llvm_rt_join_all()",
            "rt_spawn": "void @lf_llvm_rt_spawn(ptr, ptr)",
            "map_new": "ptr @lf_llvm_map_new(i32, i32)", "map_set": "void @lf_llvm_map_set(ptr, ptr, ptr)",
            "map_get": "i1 @lf_llvm_map_get(ptr, ptr, ptr)", "map_len": "i32 @lf_llvm_map_len(ptr)",
            "chan_new": "ptr @lf_llvm_chan_new(i32, i32)", "chan_send": "void @lf_llvm_chan_send(ptr, ptr)",
            "chan_recv": "void @lf_llvm_chan_recv(ptr, ptr)", "chan_close": "void @lf_llvm_chan_close(ptr)",
            "future_new": "ptr @lf_llvm_future_new(i32)", "future_complete": "void @lf_llvm_future_complete(ptr, ptr)",
            "future_await": "void @lf_llvm_future_await(ptr, ptr)",
            "select_pick": "i32 @lf_llvm_select_pick(ptr, i32, i32)",
            "select_take": "void @lf_llvm_select_take(ptr, ptr)",
            "atomic_new_i32": "ptr @lf_llvm_atomic_new_i32(i32)",
            "atomic_load_i32": "i32 @lf_llvm_atomic_load_i32(ptr)",
            "atomic_store_i32": "void @lf_llvm_atomic_store_i32(ptr, i32)",
            "atomic_add_i32": "i32 @lf_llvm_atomic_add_i32(ptr, i32)",
            "mutex_new": "ptr @lf_llvm_mutex_new(i32, ptr)",
            "mutex_lock": "void @lf_llvm_mutex_lock(ptr)", "mutex_unlock": "void @lf_llvm_mutex_unlock(ptr)",
            "mutex_get": "void @lf_llvm_mutex_get(ptr, ptr)", "mutex_set": "void @lf_llvm_mutex_set(ptr, ptr)",
        }
        for symbol in sorted(self.rt_symbols):
            header.append("declare " + rt_decls[symbol])
        for ext in self.module.externs:
            er = _llvm_ty(ext.get("return_type", "Int32"))
            ep = ", ".join(_llvm_ty(t) for _, t in ext.get("params", []))
            header.append(f"declare {er} @{ext['name']}({ep})")
        if self.needs_printf or self.needs_malloc or self.needs_free or self.needs_abort or self.rt_symbols or self.module.externs:
            header.append("")

        ir = "\n".join(header + fn_blocks).rstrip() + "\n"
        return LLVMModule(self.target, ir, [fn.name for fn in self.module.functions])


def emit_llvm(
    module: IRModule | Program,
    target: str = "x86_64-pc-windows-msvc",
    optimize: int = 2,
) -> LLVMModule:
    ir_module = lower_to_ssa(module) if isinstance(module, Program) else module
    if optimize > 0:
        ir_module = optimize_ssa(ir_module, optimize)
    return _LLVMEmitter(ir_module, target).emit()
