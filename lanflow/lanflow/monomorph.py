from __future__ import annotations

import copy
from collections import deque
from dataclasses import fields, is_dataclass

from .ast import CallExpr, EnumDecl, FieldExpr, FunctionDecl, MatchExpr, MatchStmt, NameExpr, Program, RecordDecl, RecordLiteral, TypeName
from .errors import LanFlowError
from .typesys import ANY, Type, TypeChecker


def _mangle_type(t: Type) -> str:
    if not t.args:
        return t.name
    return f"{t.name}_{'_'.join(_mangle_type(arg) for arg in t.args)}"


def _unique_name(base: str, reserved: set[str]) -> str:
    name = base
    suffix = 0
    while name in reserved:
        suffix += 1
        name = f"{base}__{suffix}"
    reserved.add(name)
    return name


def _type_to_typename(t: Type, span) -> TypeName:
    return TypeName(span, t.name, [_type_to_typename(arg, span) for arg in t.args])


def _substitute_typename(type_name: TypeName, subs: dict[str, Type]) -> TypeName:
    if type_name.name in subs and not type_name.args:
        return _type_to_typename(subs[type_name.name], type_name.span)
    return TypeName(
        type_name.span,
        type_name.name,
        [_substitute_typename(arg, subs) for arg in type_name.args],
    )


def _substitute_type_obj(t: Type, subs: dict[str, Type]) -> Type:
    if t.name in subs and not t.args:
        return subs[t.name]
    if not t.args:
        return t
    return Type(t.name, tuple(_substitute_type_obj(arg, subs) for arg in t.args))


def _match_param_type(param_type: TypeName, actual: Type, subs: dict[str, Type], type_params: set[str], span) -> None:
    if param_type.name in type_params and not param_type.args:
        if param_type.name in subs and subs[param_type.name] != actual and actual != ANY:
            raise LanFlowError(
                f"conflicting generic type for {param_type.name}: {subs[param_type.name]} vs {actual}",
                span,
            )
        subs[param_type.name] = actual
        return
    if param_type.args and len(param_type.args) == len(actual.args):
        for expected_arg, actual_arg in zip(param_type.args, actual.args):
            _match_param_type(expected_arg, actual_arg, subs, type_params, span)


def _rewrite_node(node, subs: dict[str, Type], call_rewriter):
    if isinstance(node, TypeName):
        return _substitute_typename(node, subs)
    if isinstance(node, CallExpr):
        new_args = [_rewrite_node(arg, subs, call_rewriter) for arg in node.arguments]
        new_callee = _rewrite_node(node.callee, subs, call_rewriter)
        rewritten = CallExpr(node.span, new_callee, new_args)
        rewritten.inferred_type = _substitute_type_obj(node.inferred_type, subs) if node.inferred_type else None
        return call_rewriter(rewritten, subs)
    if isinstance(node, list):
        return [_rewrite_node(item, subs, call_rewriter) for item in node]
    if isinstance(node, tuple):
        return tuple(_rewrite_node(item, subs, call_rewriter) for item in node)
    if is_dataclass(node):
        kwargs = {}
        for item in fields(node):
            val = getattr(node, item.name)
            if item.name == "span":
                kwargs[item.name] = val
            else:
                kwargs[item.name] = _rewrite_node(val, subs, call_rewriter)
        rebuilt = type(node)(**kwargs)
        if hasattr(node, "inferred_type"):
            inf = getattr(node, "inferred_type", None)
            rebuilt.inferred_type = _substitute_type_obj(inf, subs) if inf is not None else None
        if hasattr(node, "captured_vars"):
            caps = getattr(node, "captured_vars", [])
            rebuilt.captured_vars = [(cname, _substitute_type_obj(ct, subs)) for cname, ct in caps]
        return rebuilt
    return node


def monomorphize_program(program: Program) -> Program:
    """Specialize all generic functions per concrete call-site type arguments."""
    TypeChecker(program).check()
    generics = {fn.name: fn for fn in program.functions if fn.type_params}
    generic_records = {r.name: r for r in program.records if r.type_params}
    generic_enums = {e.name: e for e in program.enums if e.type_params}

    # Printable names can collide, e.g. (A_B, C) and (A, B_C). Cache by
    # declaration and structural types, reserving symbols before rewriting.
    specialized: dict[tuple[str, tuple[Type, ...]], str] = {}
    reserved = {fn.name for fn in (*program.functions, *program.externs)}
    reserved.update(f"{impl.target_type.name}_{m.name}" for impl in program.impls for m in impl.methods)
    type_symbols = {t.name for t in (*program.records, *program.enums, *program.type_aliases)}
    pending = deque()
    depth = 0
    specialized_order: list[FunctionDecl] = []

    def rewrite_call(call: CallExpr, active_subs: dict[str, Type]) -> CallExpr:
        if not isinstance(call.callee, NameExpr) or call.callee.name not in generics:
            return call
        template = generics[call.callee.name]
        call_subs: dict[str, Type] = {}
        tp_set = set(template.type_params)
        for param, arg in zip(template.params, call.arguments):
            actual = arg.inferred_type or ANY
            if active_subs:
                actual = _substitute_type_obj(actual, active_subs)
            _match_param_type(param.type_name, actual, call_subs, tp_set, call.span)
        concrete_args = tuple(call_subs.get(tp, ANY) for tp in template.type_params)
        key = template.name, concrete_args
        if key not in specialized:
            if depth >= 32:
                raise LanFlowError("generic instantiation depth exceeds 32", call.span)
            if len(specialized) >= 1024:
                raise LanFlowError("more than 1024 generic instances", call.span)
            if any(len(str(t)) > 4096 for t in concrete_args):
                raise LanFlowError("excessive generic type size", call.span)
            base = f"{template.name}__{'_'.join(_mangle_type(t) for t in concrete_args)}"
            specialized[key] = _unique_name(base, reserved)
            pending.append((template, call_subs, specialized[key], depth + 1))
        rewritten_call = CallExpr(
            call.span,
            NameExpr(call.callee.span, specialized[key]),
            call.arguments,
        )
        rewritten_call.inferred_type = call.inferred_type
        return rewritten_call

    concrete_fns = [
        _rewrite_node(fn, {}, rewrite_call)
        for fn in program.functions
        if not fn.type_params
    ]
    new_impls = []
    for impl in program.impls:
        new_impl = copy.copy(impl)
        new_impl.methods = [_rewrite_node(m, {}, rewrite_call) for m in impl.methods]
        new_impls.append(new_impl)
    new_stages = [_rewrite_node(stage, {}, rewrite_call) for stage in program.stages]
    while pending:
        template, bindings, symbol, depth = pending.popleft()
        instance = copy.copy(template)
        instance.name = symbol
        instance.type_params = []
        instance.constraints = []
        specialized_order.append(_rewrite_node(instance, bindings, rewrite_call))

    result = Program(
        program.span,
        concrete_fns + specialized_order,
        program.records,
        program.enums,
        program.module_name,
        program.imports,
        program.type_aliases,
        program.interfaces,
        new_impls,
        new_stages,
        program.pipelines,
        getattr(program, "externs", []),
        list(getattr(program, "py_imports", [])),
    )
    def _has_any(t: Type) -> bool:
        return t == ANY or any(_has_any(a) for a in t.args)

    def _type_from_typename(tn: TypeName, active_subs: dict[str, Type] | None = None) -> Type | None:
        if active_subs and tn.name in active_subs and not tn.args:
            return active_subs[tn.name]
        args: list[Type] = []
        for a in tn.args:
            ca = _type_from_typename(a, active_subs)
            if ca is None:
                return None
            args.append(ca)
        return Type(tn.name, tuple(args))

    instances: dict[tuple[str, tuple[Type, ...]], Type] = {}

    def record_type(t: Type | None) -> None:
        if t is None:
            return
        if t.name in generic_records | generic_enums and t.args and not _has_any(t):
            instances[(t.name, t.args)] = t
        for arg in t.args:
            record_type(arg)

    def discover(node) -> None:
        record_type(getattr(node, "inferred_type", None))
        if isinstance(node, Type):
            record_type(node)
            return
        if isinstance(node, TypeName) and node.args:
            record_type(_type_from_typename(node))
        if isinstance(node, (list, tuple)):
            for item in node:
                discover(item)
        elif is_dataclass(node):
            for item in fields(node):
                if item.name != "span":
                    discover(getattr(node, item.name))

    discover(result)

    type_names: dict[tuple[str, tuple[Type, ...]], str] = {}
    specialized_records: list[RecordDecl] = []
    specialized_enums: list[EnumDecl] = []
    processed: set[tuple[str, tuple[Type, ...]]] = set()
    while len(processed) < len(instances):
        for key in list(instances):
            if key in processed:
                continue
            processed.add(key)
            name, args = key
            mangled = _unique_name(f"{name}_{'_'.join(_mangle_type(arg) for arg in args)}", type_symbols)
            type_names[key] = mangled
            subs = dict(zip((generic_records.get(name) or generic_enums[name]).type_params, args))
            if name in generic_records:
                template = generic_records[name]
                fields_ = [copy.copy(field) for field in template.fields]
                for field in fields_:
                    field.type_name = _substitute_typename(field.type_name, subs)
                    discover(field.type_name)
                specialized_records.append(RecordDecl(template.span, mangled, fields_, []))
            else:
                template = generic_enums[name]
                variants = []
                for variant in template.variants:
                    current = copy.copy(variant)
                    current.payload_types = [_substitute_typename(t, subs) for t in variant.payload_types]
                    for pt in current.payload_types:
                        discover(pt)
                    variants.append(current)
                specialized_enums.append(EnumDecl(template.span, mangled, variants, []))

    def concrete_name(t: Type | None) -> str | None:
        return type_names.get((t.name, t.args)) if t and t.args else None

    def rewrite(value, active_subs=None):
        active_subs = active_subs or {}
        if isinstance(value, TypeName):
            rewritten = _substitute_typename(value, active_subs)
            if rewritten.args:
                t = _type_from_typename(rewritten)
                name = concrete_name(t)
                if name:
                    return TypeName(value.span, name, [])
            return rewritten
        if isinstance(value, RecordLiteral):
            obj = copy.copy(value)
            obj.fields = [(n, rewrite(v, active_subs)) for n, v in value.fields]
            inf = _substitute_type_obj(value.inferred_type, active_subs) if getattr(value, "inferred_type", None) else None
            if inf:
                name = concrete_name(inf)
                if name:
                    obj.record_name = name
                obj.inferred_type = Type(name, ()) if name else inf
            return obj
        if isinstance(value, FieldExpr):
            obj = copy.copy(value)
            obj.target = rewrite(value.target, active_subs)
            inf = _substitute_type_obj(value.inferred_type, active_subs) if getattr(value, "inferred_type", None) else None
            if isinstance(obj.target, NameExpr) and obj.target.name in generic_enums and inf:
                name = concrete_name(inf)
                if name:
                    obj.target = NameExpr(obj.target.span, name)
            obj.inferred_type = Type(concrete_name(inf), ()) if concrete_name(inf) else inf
            return obj
        if isinstance(value, (MatchStmt, MatchExpr)):
            obj = copy.copy(value)
            obj.subject = rewrite(value.subject, active_subs)
            subject_type = getattr(value.subject, "inferred_type", None)
            subject_name = concrete_name(_substitute_type_obj(subject_type, active_subs)) if subject_type else None
            obj.arms = [
                ("_" if enum_name == "_" else (subject_name or enum_name), variant, rewrite(body, active_subs))
                for enum_name, variant, body in value.arms
            ]
            obj.arm_bindings = [list(b) for b in value.arm_bindings]
            if hasattr(value, "inferred_type") and getattr(value, "inferred_type", None) is not None:
                inf = _substitute_type_obj(value.inferred_type, active_subs)
                obj.inferred_type = Type(concrete_name(inf), ()) if concrete_name(inf) else inf
            if hasattr(value, "captured_vars"):
                caps = getattr(value, "captured_vars", [])
                obj.captured_vars = [(cname, _substitute_type_obj(ct, active_subs)) for cname, ct in caps]
            return obj
        if isinstance(value, CallExpr):
            obj = copy.copy(value)
            obj.arguments = [rewrite(a, active_subs) for a in value.arguments]
            obj.callee = rewrite(value.callee, active_subs)
            inf = _substitute_type_obj(value.inferred_type, active_subs) if getattr(value, "inferred_type", None) else None
            if isinstance(obj.callee, FieldExpr) and isinstance(obj.callee.target, NameExpr) and obj.callee.target.name in generic_enums:
                name = concrete_name(inf)
                if name:
                    obj.callee.target = NameExpr(obj.callee.target.span, name)
            obj.inferred_type = Type(concrete_name(inf), ()) if concrete_name(inf) else inf
            return obj
        if isinstance(value, list):
            return [rewrite(item, active_subs) for item in value]
        if isinstance(value, tuple):
            return tuple(rewrite(item, active_subs) for item in value)
        if is_dataclass(value):
            kwargs = {f.name: (getattr(value, f.name) if f.name == "span" else rewrite(getattr(value, f.name), active_subs)) for f in fields(value)}
            obj = type(value)(**kwargs)
            if hasattr(value, "inferred_type") and getattr(value, "inferred_type", None) is not None:
                inf = _substitute_type_obj(value.inferred_type, active_subs)
                obj.inferred_type = Type(concrete_name(inf), ()) if concrete_name(inf) else inf
            if hasattr(value, "captured_vars"):
                caps = getattr(value, "captured_vars", [])
                obj.captured_vars = [(cname, _substitute_type_obj(ct, active_subs)) for cname, ct in caps]
            return obj
        return value

    rewritten_functions = [rewrite(fn) for fn in result.functions]
    rewritten_impls = []
    for impl in result.impls:
        item = copy.copy(impl)
        item.methods = [rewrite(method) for method in impl.methods]
        rewritten_impls.append(item)
    result = Program(
        result.span,
        rewritten_functions,
        [r for r in result.records if not r.type_params] + specialized_records,
        [e for e in result.enums if not e.type_params] + specialized_enums,
        result.module_name,
        result.imports,
        result.type_aliases,
        result.interfaces,
        rewritten_impls,
        [rewrite(stage) for stage in result.stages],
        result.pipelines,
        getattr(result, "externs", []),
        list(getattr(result, "py_imports", [])),
    )
    TypeChecker(result).check()
    return result
