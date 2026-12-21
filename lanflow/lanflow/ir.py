from __future__ import annotations

from dataclasses import dataclass, field

from .ast import (ArrayLiteral, AssignStmt, AsyncExpr, AwaitExpr, BinaryExpr, BoolLiteral, BorrowExpr, BreakStmt, CallExpr, CastExpr, CharLiteral, ComptimeExpr, ContinueStmt, DerefAssignStmt, DerefExpr, DoWhileStmt, ExprStmt, FieldAssignStmt, FieldExpr, FloatLiteral, ForStmt, FunctionDecl, IfExpr, IfStmt, IndexAssignStmt, IndexExpr, IntLiteral, LambdaExpr, LetStmt, MapLiteral, MatchExpr, MatchStmt, NameExpr, Program, RangeExpr, RecordLiteral, ReturnStmt, SelectStmt, SpawnStmt, StringLiteral, TupleLiteral, TryExpr, UnaryExpr, WhileStmt)
from .errors import LanFlowError
from .numeric import UINT_BITS, divide, remainder
from .typesys import TypeChecker, convert_type


@dataclass
class IRInstruction:
    op: str
    result: str | None = None
    args: tuple[str, ...] = ()
    moved: bool = False
    span: object | None = None

    def render(self) -> str:
        prefix = f"{self.result} = " if self.result else ""
        suffix = " [moved]" if self.moved else ""
        return f"    {prefix}{self.op}({', '.join(self.args)}){suffix}"


@dataclass
class IRBlock:
    name: str
    instructions: list[IRInstruction] = field(default_factory=list)

    def render(self) -> str:
        lines = [f"{self.name}:"]
        lines.extend(instruction.render() for instruction in self.instructions)
        return "\n".join(lines)


@dataclass
class IRFunction:
    name: str
    blocks: list[IRBlock]
    params: list[tuple[str, str]] = field(default_factory=list)
    return_type: str = "Int32"
    value_types: dict[str, str] = field(default_factory=dict)
    stack_arrays: set[str] = field(default_factory=set)
    soa_arrays: dict[str, dict] = field(default_factory=dict)
    is_task: bool = False
    task_kind: str = ""
    fut_elem_type: str = ""
    capture_params: list[tuple[str, str]] = field(default_factory=list)
    stage_outputs: tuple[str, ...] = ()
    borrow_checked: bool = False
    vector_latches: set[str] = field(default_factory=set)
    soa_params: dict[str, dict] = field(default_factory=dict)

    @property
    def block(self) -> IRBlock:
        """Compatibility access for callers that only inspect the entry block."""
        return self.blocks[0]

    def render(self) -> str:
        return f"fn {self.name} {{\n" + "\n".join(block.render() for block in self.blocks) + "\n}"


@dataclass
class IRModule:
    functions: list[IRFunction]
    externs: list[dict] = field(default_factory=list)
    records: list = field(default_factory=list)
    enums: list = field(default_factory=list)
    type_aliases: list = field(default_factory=list)
    impls: list = field(default_factory=list)
    py_imports: list = field(default_factory=list)
    stage_tasks: dict[tuple[str, str], str] = field(default_factory=dict)

    def render(self) -> str:
        return "\n\n".join(function.render() for function in self.functions) + "\n"


class Lowerer:
    def __init__(self):
        self.counter = 0
        self.block_counter = 0
        self.task_counter = 0
        self.names: dict[str, str] = {}
        self.moved: dict[str, bool] = {}
        self.loop_stack: list[dict] = []
        self._active_blocks: list[IRBlock] = []
        self._cur_block: IRBlock | None = None
        self.value_types: dict[str, str] = {}
        self.enum_names: set[str] = set()
        self.enums: dict[str, object] = {}
        self.py_import_aliases: set[str] = set()
        self.lifted_tasks: list[IRFunction] = []

    def lower(self, program: Program, *, include_stages: bool = False) -> IRModule:
        TypeChecker(program).check()
        from .native_try import lower_native_try
        program = lower_native_try(program)
        self.task_counter = 0
        self.lifted_tasks = []
        self.enum_names = {e.name for e in getattr(program, "enums", [])}
        self.enums = {e.name: e for e in getattr(program, "enums", [])}
        self.py_import_aliases = {d.alias for d in getattr(program, "py_imports", [])}
        aliases = {alias.name: alias.target for alias in getattr(program, "type_aliases", [])}

        def extern_type(ty):
            # Validation has already rejected cyclic and generic ABI types.
            # Preserve the concrete ABI even when a declaration uses aliases.
            while ty.name in aliases:
                ty = aliases[ty.name]
            return ty.name

        externs = [
            {
                "name": ext.name,
                "abi": ext.abi,
                "params": [(p.name, extern_type(p.type_name)) for p in ext.params],
                "return_type": extern_type(ext.return_type),
            }
            for ext in getattr(program, "externs", [])
        ]
        functions = [self._function(function) for function in program.functions]
        for impl in getattr(program, "impls", []):
            target = getattr(impl.target_type, "name", str(impl.target_type))
            functions.extend(self._function(method, f"{target}_{method.name}") for method in impl.methods)
        stage_tasks = self._lower_pipeline_stages(program, functions) if include_stages else {}
        functions.extend(self.lifted_tasks)
        return IRModule(functions, externs=externs, records=list(getattr(program, "records", [])), enums=list(getattr(program, "enums", [])), type_aliases=list(getattr(program, "type_aliases", [])), impls=list(getattr(program, "impls", [])), py_imports=list(getattr(program, "py_imports", [])), stage_tasks=stage_tasks)

    def _lower_pipeline_stages(self, program: Program, functions: list[IRFunction]) -> dict[tuple[str, str], str]:
        stages = {stage.name: stage for stage in program.stages}
        pipelines = {pipeline.name: pipeline for pipeline in program.pipelines}
        pending: dict[str, None] = {}
        seen: set[str] = set()
        tasks = {}

        def collect_calls(new_functions: list[IRFunction]) -> None:
            for fn in new_functions:
                for block in fn.blocks:
                    for ins in block.instructions:
                        if ins.op.startswith("call ") and ins.op[5:] in pipelines and ins.op[5:] not in seen:
                            pending[ins.op[5:]] = None

        collect_calls(functions)
        collect_calls(self.lifted_tasks)
        while pending:
            pipeline_name, _ = pending.popitem()
            seen.add(pipeline_name)
            pipeline = pipelines[pipeline_name]
            first_new_task = len(self.lifted_tasks)
            incoming: dict[str, int] = {}
            outgoing: dict[str, int] = {}
            members: dict[str, None] = {}
            for source, target, _ in pipeline.edges:
                incoming[target] = incoming.get(target, 0) + 1
                outgoing[source] = outgoing.get(source, 0) + 1
                members[source] = members[target] = None
            for name in members:
                stage = stages[name]
                params = [(p.name, convert_type(p.type_name)) for p in stage.params]
                self.names = {param: f"%{param}" for param, _ in params}
                task, _ = self._lift_task("stage", stage.body, params, None)
                first = incoming.get(name, 0)
                last = first + outgoing.get(name, 0)
                self.lifted_tasks[-1].stage_outputs = tuple(p.name for p in stage.params[first:last])
                tasks[pipeline.name, name] = task
            collect_calls(self.lifted_tasks[first_new_task:])
        return tasks

    def _finalize_value_types(self, blocks: list[IRBlock], value_types: dict[str, str]) -> dict[str, str]:
        for b in blocks:
            for ins in b.instructions:
                if ins.result and ins.result not in value_types:
                    if ins.op == "const.text": value_types[ins.result] = "Text"
                    elif ins.op == "const.char": value_types[ins.result] = "Char"
                    elif ins.op == "array.make" and ins.args: value_types[ins.result] = f"Array<{ins.args[0]}>"
                    elif ins.op == "map.make" and len(ins.args) >= 2: value_types[ins.result] = f"Map<{ins.args[0]}, {ins.args[1]}>"
                    elif ins.op == "record.make" and ins.args: value_types[ins.result] = ins.args[0]
                    elif ins.op == "enum.make" and ins.args: value_types[ins.result] = ins.args[0]
                    elif ins.op == "enum.is_tag": value_types[ins.result] = "Bool"
                    elif ins.op == "cast" and ins.args: value_types[ins.result] = ins.args[0]
                    elif ins.op == "tuple.make" and ins.args: value_types[ins.result] = "Tuple<" + ", ".join(ins.args[: len(ins.args) // 2]) + ">"
                    elif ins.op in {"<", "<=", ">", ">=", "==", "!=", "&&", "||", "unary.!"}: value_types[ins.result] = "Bool"
                    elif ins.op == "conc.async" and len(ins.args) >= 2: value_types[ins.result] = f"Future<{ins.args[1]}>"
                    elif ins.op == "conc.await" and len(ins.args) >= 2: value_types[ins.result] = ins.args[1]
                    elif ins.op == "conc.select_pick": value_types[ins.result] = "Int32"
                    elif ins.op == "closure.make" and len(ins.args) >= 2: value_types[ins.result] = ins.args[1]
                    elif ins.op == "conc.select_take" and len(ins.args) >= 3: value_types[ins.result] = ins.args[2]
                    elif ins.op in {"move", "+", "-", "*", "/", "%", "|", "&", "^", "<<", ">>", "unary.-", "unary.+"} and ins.args and ins.args[0] in value_types:
                        value_types[ins.result] = value_types[ins.args[0]]
                    elif ins.op == "phi":
                        for arg in ins.args:
                            rhs = arg.split(":", 1)[1] if ":" in arg else arg
                            if rhs in value_types:
                                value_types[ins.result] = value_types[rhs]
                                break
        return value_types

    def _lift_task(self, kind: str, body, captured_vars, fut_elem_type: str | None) -> tuple[str, tuple[str, ...]]:
        self.task_counter += 1
        task_name = f"_lf_ssa_task_{kind}_{self.task_counter}"
        valid_caps = [(cname, ct) for cname, ct in (captured_vars or []) if cname not in self.py_import_aliases and cname in self.names]
        cap_args = tuple(self.names[cname] for cname, _ in valid_caps)
        saved = (
            self.counter,
            self.block_counter,
            self.names,
            self.moved,
            self.loop_stack,
            self._active_blocks,
            self._cur_block,
            self.value_types,
        )
        try:
            self.counter = 0
            self.block_counter = 0
            self.names = {cname: f"%{cname}" for cname, _ in valid_caps}
            self.moved = {cname: False for cname, _ in valid_caps}
            self.loop_stack = []
            self.value_types = {f"%{cname}": str(ct) for cname, ct in valid_caps}
            entry = IRBlock("entry")
            blocks = [entry]
            self._active_blocks = blocks
            self._cur_block = entry
            for cname, _ in valid_caps:
                entry.instructions.append(IRInstruction("param", f"%{cname}", (cname,)))
            self._statements(body.statements, entry, blocks)
            ret_str = fut_elem_type if fut_elem_type is not None else "Unit"
            params = [(cname, str(ct)) for cname, ct in valid_caps]
            vtypes = self._finalize_value_types(blocks, dict(self.value_types))
            self.lifted_tasks.append(
                IRFunction(
                    task_name,
                    blocks,
                    params=params,
                    return_type=ret_str,
                    value_types=vtypes,
                    is_task=True,
                    task_kind=kind,
                    fut_elem_type=ret_str,
                )
            )
            return task_name, cap_args
        finally:
            (
                self.counter,
                self.block_counter,
                self.names,
                self.moved,
                self.loop_stack,
                self._active_blocks,
                self._cur_block,
                self.value_types,
            ) = saved

    def _lift_closure(self, lam: LambdaExpr) -> tuple[str, str, tuple[str, ...]]:
        self.task_counter += 1
        task_name = f"_lf_ssa_lam_{self.task_counter}"
        valid_caps = [(cname, ct) for cname, ct in (getattr(lam, "captured_vars", []) or []) if cname not in self.py_import_aliases and cname in self.names]
        cap_args = tuple(self.names[cname] for cname, _ in valid_caps)
        fn_t = getattr(lam, "inferred_type", None)
        ret_str = str(fn_t.args[-1]) if (fn_t is not None and getattr(fn_t, "args", None)) else "Unit"
        fn_type_str = str(fn_t) if fn_t is not None else "Fn<Unit>"
        call_params = [(p.name, str(convert_type(p.type_name))) for p in lam.params]
        cap_params = [(cname, str(ct)) for cname, ct in valid_caps]
        saved = (
            self.counter,
            self.block_counter,
            self.names,
            self.moved,
            self.loop_stack,
            self._active_blocks,
            self._cur_block,
            self.value_types,
        )
        try:
            self.counter = 0
            self.block_counter = 0
            self.names = {cname: f"%{cname}" for cname, _ in cap_params}
            for pname, _ in call_params:
                self.names[pname] = f"%{pname}"
            self.moved = {n: False for n in self.names}
            self.loop_stack = []
            self.value_types = {f"%{cname}": cty for cname, cty in cap_params}
            for pname, pty in call_params:
                self.value_types[f"%{pname}"] = pty
            entry = IRBlock("entry")
            blocks = [entry]
            self._active_blocks = blocks
            self._cur_block = entry
            for cname, _ in cap_params:
                entry.instructions.append(IRInstruction("param", f"%{cname}", (cname,)))
            for pname, _ in call_params:
                entry.instructions.append(IRInstruction("param", f"%{pname}", (pname,)))
            self._statements(lam.body.statements, entry, blocks)
            vtypes = self._finalize_value_types(blocks, dict(self.value_types))
            self.lifted_tasks.append(
                IRFunction(
                    task_name,
                    blocks,
                    params=call_params,
                    return_type=ret_str,
                    value_types=vtypes,
                    is_task=True,
                    task_kind="closure",
                    capture_params=cap_params,
                )
            )
            return task_name, fn_type_str, cap_args
        finally:
            (
                self.counter,
                self.block_counter,
                self.names,
                self.moved,
                self.loop_stack,
                self._active_blocks,
                self._cur_block,
                self.value_types,
            ) = saved

    def _function(self, function: FunctionDecl, name: str | None = None) -> IRFunction:
        if getattr(function, "is_async", False):
            inner_ret = str(convert_type(function.return_type))
            captured = [(p.name, convert_type(p.type_name)) for p in function.params]
            # Seed the lowering environment before lifting so every declared
            # parameter is retained as an internal task argument.
            self.names = {p.name: f"%{p.name}" for p in function.params}
            self.value_types = {f"%{p.name}": str(convert_type(p.type_name)) for p in function.params}
            task_name, _ = self._lift_task("async", function.body, captured, inner_ret)
            self.counter = 0
            self.block_counter = 0
            self.names = {p.name: f"%{p.name}" for p in function.params}
            self.moved = {p.name: False for p in function.params}
            self.loop_stack = []
            self.value_types = {f"%{p.name}": str(convert_type(p.type_name)) for p in function.params}
            entry = IRBlock("entry")
            for p in function.params:
                entry.instructions.append(IRInstruction("param", f"%{p.name}", (p.name,)))
            result = "%async_result"
            entry.instructions.append(IRInstruction("conc.async", result, (task_name, inner_ret, *(f"%{p.name}" for p in function.params))))
            entry.instructions.append(IRInstruction("ret", None, (result,)))
            self._active_blocks = [entry]
            self._cur_block = entry
            value_types = self._finalize_value_types([entry], dict(self.value_types))
            params = [(p.name, str(convert_type(p.type_name))) for p in function.params]
            return IRFunction(name or function.name, [entry], params=params, return_type=f"Future<{inner_ret}>", value_types=value_types)
        self.counter = 0
        self.block_counter = 0
        self.names = {parameter.name: f"%{parameter.name}" for parameter in function.params}
        self.moved = {parameter.name: False for parameter in function.params}
        self.loop_stack = []
        self.value_types = {f"%{p.name}": str(convert_type(p.type_name)) for p in function.params}
        entry = IRBlock("entry")
        blocks = [entry]
        self._active_blocks = blocks
        for parameter in function.params:
            entry.instructions.append(IRInstruction("param", self.names[parameter.name], (parameter.name,)))
        self._statements(function.body.statements, entry, blocks)
        params = [(p.name, str(convert_type(p.type_name))) for p in function.params]
        value_types = self._finalize_value_types(blocks, dict(self.value_types))
        # Lowerer.lower runs TypeChecker (including Borrowck) before lifting.
        return IRFunction(name or function.name, blocks, params=params,
                          return_type=str(convert_type(function.return_type)),
                          value_types=value_types, borrow_checked=True)

    def _statements(self, statements, block: IRBlock, blocks: list[IRBlock]) -> IRBlock:
        current = block
        for statement in statements:
            tagged_blocks = list(blocks)
            before = {id(ins) for b in tagged_blocks for ins in b.instructions}
            if isinstance(statement, LetStmt):
                value, current = self._emit_expr(statement.initializer, current)
                name = f"%{statement.name}"
                # Disjoint lexical scopes may reuse a spelling. Generated
                # temporary names and LLVM SSA definitions are function-wide.
                if name in self.value_types or (statement.name.startswith("t") and statement.name[1:].isdigit()):
                    name = self._tmp()
                current.instructions.append(IRInstruction("move", name, (value,), self._value_moved(value)))
                self.names[statement.name] = name
                self.moved[statement.name] = False
                if statement.type_name is not None:
                    self.value_types[name] = str(convert_type(statement.type_name))
                elif getattr(statement.initializer, "inferred_type", None) is not None:
                    self.value_types[name] = str(statement.initializer.inferred_type)
            elif isinstance(statement, AssignStmt):
                value, current = self._emit_expr(statement.value, current)
                name = self._tmp()
                current.instructions.append(IRInstruction("move", name, (value,), self._value_moved(value)))
                self.names[statement.name] = name
                self.moved[statement.name] = False
                if getattr(statement.value, "inferred_type", None) is not None:
                    self.value_types[name] = str(statement.value.inferred_type)
            elif isinstance(statement, (FieldAssignStmt, IndexAssignStmt, DerefAssignStmt)):
                if isinstance(statement, FieldAssignStmt):
                    target_expr = statement.target.target
                    if isinstance(target_expr, DerefExpr):
                        target, current = self._emit_expr(target_expr.operand, current)
                    elif isinstance(target_expr, (FieldExpr, IndexExpr)):
                        self._cur_block = current
                        target = self._emit_borrow_place(target_expr, "mut")
                        current = self._cur_block
                    else:
                        target, current = self._emit_expr(target_expr, current)
                    rhs, current = self._emit_expr(statement.value, current)
                    current.instructions.append(IRInstruction("field.set", None, (target, statement.target.field_name, rhs)))
                elif isinstance(statement, IndexAssignStmt):
                    target, current = self._emit_expr(statement.target.collection, current)
                    index, current = self._emit_expr(statement.target.index, current)
                    value, current = self._emit_expr(statement.value, current)
                    coll_t = getattr(statement.target.collection, "inferred_type", None)
                    op = "py.setitem" if (coll_t is not None and coll_t.name == "PyValue") else "index.set"
                    current.instructions.append(IRInstruction(op, None, (target, index, value)))
                else:
                    target, current = self._emit_expr(statement.target, current)
                    value, current = self._emit_expr(statement.value, current)
                    current.instructions.append(IRInstruction("deref.set", None, (target, value)))
            elif isinstance(statement, MatchStmt):
                current, created = self._match_statement(statement, current)
                blocks.extend(created)
            elif isinstance(statement, ExprStmt):
                _, current = self._emit_expr(statement.expression, current)
            elif isinstance(statement, ReturnStmt):
                if statement.value is None:
                    value = "unit"
                else:
                    value, current = self._emit_expr(statement.value, current)
                current.instructions.append(IRInstruction("ret", None, (value,)))
            elif isinstance(statement, BreakStmt):
                if not self.loop_stack:
                    raise LanFlowError("break outside loop", statement.span)
                target = self.loop_stack[-1]
                current.instructions.append(IRInstruction("jump", None, (target["exit"].name,)))
                target["breaks"].append((current, dict(self.names), dict(self.moved)))
            elif isinstance(statement, ContinueStmt):
                if not self.loop_stack:
                    raise LanFlowError("continue outside loop", statement.span)
                target = self.loop_stack[-1]
                current.instructions.append(IRInstruction("jump", None, (target["continue"].name,)))
                target["continues"].append((current, dict(self.names), dict(self.moved)))
            elif isinstance(statement, IfStmt):
                current, created = self._if_statement(statement, current)
                blocks.extend(created)
            elif isinstance(statement, WhileStmt):
                current, created = self._while_statement(statement, current, post_test=False)
                blocks.extend(created)
            elif isinstance(statement, DoWhileStmt):
                current, created = self._while_statement(statement, current, post_test=True)
                blocks.extend(created)
            elif isinstance(statement, ForStmt):
                current, created = self._for_statement(statement, current)
                blocks.extend(created)
                owned = getattr(statement, "parallel_owned", ())
                if owned:
                    args = tuple(self.names[name] for name in owned)
                    current.instructions.append(IRInstruction("parallel.release", None, args))
            elif isinstance(statement, SpawnStmt):
                task_name, cap_args = self._lift_task("spawn", statement.body, getattr(statement, "captured_vars", []), None)
                current.instructions.append(IRInstruction("conc.spawn", None, (task_name, *cap_args)))
            elif isinstance(statement, SelectStmt):
                current, created = self._select_statement(statement, current)
                blocks.extend(created)
            else:
                raise LanFlowError(f"SSA lowering does not support {type(statement).__name__}", statement.span)
            # Preserve source locations on every instruction emitted for this
            # statement, including expression instructions in newly-created CFG
            # blocks.  Existing callers can continue constructing instructions
            # without a span because the field is optional.
            for emitted_block in blocks:
                for emitted in emitted_block.instructions:
                    if id(emitted) not in before and emitted.span is None:
                        emitted.span = getattr(statement, "span", None)
            if self._terminated(current):
                break
        return current

    def _new_block(self, prefix: str) -> IRBlock:
        self.block_counter += 1
        return IRBlock(f"{prefix}{self.block_counter}")

    @staticmethod
    def _terminated(block: IRBlock) -> bool:
        return bool(block.instructions and block.instructions[-1].op in {"ret", "jump", "br_if"})

    def _if_statement(self, statement: IfStmt, current: IRBlock) -> tuple[IRBlock, list[IRBlock]]:
        condition, current = self._emit_expr(statement.condition, current)
        then_block = self._new_block("then")
        else_block = self._new_block("else")
        join_block = self._new_block("join")
        current.instructions.append(IRInstruction("br_if", None, (condition, then_block.name, else_block.name)))
        incoming = dict(self.names)
        incoming_moved = dict(self.moved)

        then_nested: list[IRBlock] = []
        self.names = dict(incoming)
        self.moved = dict(incoming_moved)
        then_end = self._statements(statement.then_block.statements, then_block, then_nested)
        then_names = dict(self.names)
        then_moved = dict(self.moved)
        then_reaches = not self._terminated(then_end)
        if then_reaches:
            then_end.instructions.append(IRInstruction("jump", None, (join_block.name,)))

        else_nested: list[IRBlock] = []
        self.names = dict(incoming)
        self.moved = dict(incoming_moved)
        if statement.else_block is not None:
            else_end = self._statements(statement.else_block.statements, else_block, else_nested)
        else:
            else_end = else_block
        else_names = dict(self.names)
        else_moved = dict(self.moved)
        else_reaches = not self._terminated(else_end)
        if else_reaches:
            else_end.instructions.append(IRInstruction("jump", None, (join_block.name,)))

        merged: dict[str, str] = {}
        incoming_paths = []
        if then_reaches:
            incoming_paths.append((then_end, then_names, then_moved))
        if else_reaches:
            incoming_paths.append((else_end, else_names, else_moved))
        # Branch-local bindings cannot escape the join. In particular no
        # predecessor may contribute a missing value to an LLVM phi.
        for name in sorted(incoming if incoming_paths else ()):
            if len(incoming_paths) == 1:
                value = incoming_paths[0][1].get(name)
                if value is not None:
                    merged[name] = value
                    self.moved[name] = incoming_paths[0][2].get(name, False)
                continue
            then_value = then_names.get(name, incoming.get(name))
            else_value = else_names.get(name, incoming.get(name))
            if then_value == else_value:
                if then_value is not None:
                    moved = then_moved.get(name, False) or else_moved.get(name, False)
                    if moved:
                        result = self._tmp()
                        join_block.instructions.append(
                            IRInstruction(
                                "phi",
                                result,
                                (f"{then_end.name}:{then_value}", f"{else_end.name}:{else_value}"),
                                True,
                            )
                        )
                        merged[name] = result
                    else:
                        merged[name] = then_value
                    self.moved[name] = moved
                continue
            result = self._tmp()
            moved = then_moved.get(name, False) or else_moved.get(name, False)
            join_block.instructions.append(IRInstruction("phi", result, (f"{then_end.name}:{then_value}", f"{else_end.name}:{else_value}"), moved))
            merged[name] = result
            self.moved[name] = moved
        self.names = merged
        return join_block, [*then_nested, then_block, *else_nested, else_block, join_block]

    def _while_statement(
        self,
        statement: WhileStmt | DoWhileStmt,
        current: IRBlock,
        post_test: bool,
    ) -> tuple[IRBlock, list[IRBlock]]:
        incoming = dict(self.names)
        header = self._new_block("loop")
        body = self._new_block("loop_body")
        condition = self._new_block("loop_cond") if post_test else header
        exit_block = self._new_block("loop_exit")
        current.instructions.append(IRInstruction("jump", None, (header.name,)))

        assigned = self._assigned_names(statement.body.statements)
        moved_in_body = self._moved_names(statement.body.statements)
        loop_tracked = assigned | moved_in_body
        loop_names = dict(incoming)
        loop_moved = dict(self.moved)
        phis: dict[str, IRInstruction] = {}
        for name in sorted(loop_tracked & incoming.keys()):
            result = self._tmp()
            instruction = IRInstruction("phi", result, (f"{current.name}:{incoming[name]}", "pending"), self.moved.get(name, False))
            header.instructions.append(instruction)
            phis[name] = instruction
            loop_names[name] = result
            loop_moved[name] = self.moved.get(name, False)
        header_names = dict(loop_names)
        if not post_test:
            self.names = loop_names
            self.moved = loop_moved
            condition_value, cond_end = self._emit_expr(statement.condition, header)
            cond_end.instructions.append(IRInstruction("br_if", None, (condition_value, body.name, exit_block.name)))
        else:
            cond_end = header
            self.names = loop_names
            self.moved = loop_moved
            header.instructions.append(IRInstruction("jump", None, (body.name,)))

        nested: list[IRBlock] = []
        context = {"continue": condition if post_test else header, "exit": exit_block, "breaks": [], "continues": []}
        self.loop_stack.append(context)
        body_end = self._statements(statement.body.statements, body, nested)
        body_names = dict(self.names)
        body_moved = dict(self.moved)
        body_reaches = not self._terminated(body_end)
        if body_reaches:
            body_end.instructions.append(IRInstruction("jump", None, (condition.name,)))
            context["continues"].append((body_end, body_names, body_moved))
        self.loop_stack.pop()

        if post_test:
            back_paths = context["continues"]
            self.names, self.moved = self._merge_at_block(condition, back_paths, body_names, body_moved)
            if back_paths:
                condition_value, cond_end = self._emit_expr(statement.condition, condition)
                cond_end.instructions.append(IRInstruction("br_if", None, (condition_value, header.name, exit_block.name)))
            for name, instruction in phis.items():
                value = self.names.get(name, incoming[name])
                instruction.args = (instruction.args[0], f"{condition.name}:{value}") if back_paths else instruction.args
                instruction.moved = self.moved.get(name, False)
            exit_paths = ([(cond_end if back_paths else condition, dict(self.names), dict(self.moved))] if back_paths else []) + context["breaks"]
        else:
            paths = context["continues"]
            for name, instruction in phis.items():
                if paths:
                    instruction.args = (instruction.args[0], *(f"{path[0].name}:{path[1].get(name, incoming[name])}" for path in paths))
                    moved = any(path[2].get(name, False) for path in paths)
                    instruction.moved = moved
                    loop_moved[name] = moved
                else:
                    instruction.args = (instruction.args[0], f"{header.name}:{incoming[name]}")
                    instruction.moved = loop_moved.get(name, False)
            exit_paths = [(cond_end, dict(header_names), dict(loop_moved))]
            exit_paths.extend(context["breaks"])
        if exit_paths:
            self.names, self.moved = self._merge_exit(exit_block, exit_paths, incoming)
        blocks = [*nested, header, body]
        if post_test:
            blocks.append(condition)
        blocks.append(exit_block)
        return exit_block, blocks

    def _for_statement(self, statement: ForStmt, current: IRBlock) -> tuple[IRBlock, list[IRBlock]]:
        if isinstance(statement.iterable, RangeExpr):
            start, current = self._emit_expr(statement.iterable.start, current)
            end, current = self._emit_expr(statement.iterable.end, current)
            arr_val = None
        else:
            arr_val, current = self._emit_expr(statement.iterable, current)
            start = "0"
            end = self._tmp()
            current.instructions.append(IRInstruction("call len", end, (arr_val,)))
            self.value_types[end] = "Int32"
        header = self._new_block("loop")
        body = self._new_block("loop_body")
        step = self._new_block("loop_step")
        exit_block = self._new_block("loop_exit")
        incoming = dict(self.names)
        incoming_moved = dict(self.moved)
        current.instructions.append(IRInstruction("jump", None, (header.name,)))
        tracked = self._assigned_names(statement.body.statements) | self._moved_names(statement.body.statements)
        induction = self._tmp()
        self.value_types[induction] = "Int32"
        header.instructions.append(IRInstruction("phi", induction, (f"{current.name}:{start}", "pending")))
        phis: dict[str, IRInstruction] = {}
        loop_names = dict(incoming)
        loop_moved = dict(incoming_moved)
        for name in sorted((tracked & incoming.keys()) - {statement.name}):
            result = self._tmp()
            phi = IRInstruction("phi", result, (f"{current.name}:{incoming[name]}", "pending"), incoming_moved.get(name, False))
            if incoming[name] in self.value_types:
                self.value_types[result] = self.value_types[incoming[name]]
            header.instructions.append(phi)
            phis[name] = phi
            loop_names[name] = result
            loop_moved[name] = incoming_moved.get(name, False)
        # Keep the header snapshot intact. The false branch (including zero
        # iterations) must see its phis, never a value defined only in the body.
        self.names = dict(loop_names)
        self.moved = dict(loop_moved)
        if arr_val is not None:
            elem_var = self._tmp()
            elem_t = getattr(getattr(statement.iterable, "inferred_type", None), "args", (None,))[0]
            if elem_t is not None:
                self.value_types[elem_var] = str(elem_t)
            body.instructions.append(IRInstruction("index.get", elem_var, (arr_val, induction)))
            self.names[statement.name] = elem_var
        else:
            self.names[statement.name] = induction
        self.moved[statement.name] = False
        condition = self._tmp()
        self.value_types[condition] = "Bool"
        header.instructions.append(IRInstruction("<", condition, (induction, end)))
        header.instructions.append(IRInstruction("br_if", None, (condition, body.name, exit_block.name)))
        nested: list[IRBlock] = []
        context = {"continue": step, "exit": exit_block, "breaks": [], "continues": []}
        self.loop_stack.append(context)
        body_end = self._statements(statement.body.statements, body, nested)
        body_names = dict(self.names)
        body_moved = dict(self.moved)
        if not self._terminated(body_end):
            body_end.instructions.append(IRInstruction("jump", None, (step.name,)))
            context["continues"].append((body_end, body_names, body_moved))
        self.loop_stack.pop()
        step_names, step_moved = self._merge_at_block(step, context["continues"], body_names, body_moved)
        step_value = self._tmp()
        self.value_types[step_value] = "Int32"
        step.instructions.append(IRInstruction("+", step_value, (induction, "1")))
        step.instructions.append(IRInstruction("jump", None, (header.name,)))
        header.instructions[0].args = (f"{current.name}:{start}", f"{step.name}:{step_value}")
        for name, phi in phis.items():
            value = step_names.get(name, incoming[name])
            phi.args = (phi.args[0], f"{step.name}:{value}")
            phi.moved = step_moved.get(name, False)
        # The induction binding is local even if an outer variable has the same name.
        exit_paths = [(header, loop_names, loop_moved)]
        for pred, names, moved in context["breaks"]:
            names = {k: names.get(k, v) for k, v in loop_names.items() if k != statement.name}
            if statement.name in incoming:
                names[statement.name] = incoming[statement.name]
                moved[statement.name] = incoming_moved.get(statement.name, False)
            exit_paths.append((pred, names, moved))
        self.names, self.moved = self._merge_exit(exit_block, exit_paths, incoming)
        return exit_block, [*nested, header, body, step, exit_block]

    def _merge_at_block(self, block, paths, fallback_names, fallback_moved):
        if not paths:
            return dict(fallback_names), dict(fallback_moved)
        merged = {}
        moved = {}
        for name in sorted(fallback_names):
            values = [path[1].get(name, fallback_names[name]) for path in paths]
            if all(value == values[0] for value in values):
                if values[0] is not None:
                    merged[name] = values[0]
            else:
                result = self._tmp()
                block.instructions.append(IRInstruction("phi", result, tuple(f"{path[0].name}:{value}" for path, value in zip(paths, values)), any(path[2].get(name, False) for path in paths)))
                merged[name] = result
            moved[name] = any(path[2].get(name, False) for path in paths)
        return merged, moved

    def _merge_exit(self, block, paths, incoming):
        if len(paths) == 1:
            return dict(paths[0][1]), dict(paths[0][2])
        return self._merge_at_block(block, paths, incoming, self.moved)

    def _select_statement(self, statement: SelectStmt, current: IRBlock) -> tuple[IRBlock, list[IRBlock]]:
        created: list[IRBlock] = []
        if not statement.cases:
            if statement.default_block is not None:
                end_blk = self._statements(statement.default_block.statements, current, created)
                return end_blk, created
            return current, created

        case_chs: list[str] = []
        case_elem_types: list[str] = []
        for case in statement.cases:
            ch_val, current = self._emit_expr(case.operation.arguments[0], current)
            case_chs.append(ch_val)
            ct = getattr(case.operation.arguments[0], "inferred_type", None)
            elem_s = str(ct.args[0]) if (ct is not None and getattr(ct, "args", None)) else "Int32"
            case_elem_types.append(elem_s)

        self.block_counter += 1
        sel_id = f"s{self.block_counter}"
        picked = self._tmp()
        self.value_types[picked] = "Int32"
        pick_args: list[str] = [sel_id, "1" if statement.default_block is not None else "0"]
        for ch_v, et_s in zip(case_chs, case_elem_types):
            pick_args.extend((ch_v, et_s))
        current.instructions.append(IRInstruction("conc.select_pick", picked, tuple(pick_args)))

        base_names = dict(self.names)
        base_moved = dict(self.moved)
        merge = self._new_block("select_merge")
        paths: list[tuple[IRBlock, dict[str, str], dict[str, bool]]] = []
        check_block: IRBlock | None = current

        for idx, case in enumerate(statement.cases):
            case_block = self._new_block(f"select_case_{idx}_")
            created.append(case_block)
            has_more = (idx < len(statement.cases) - 1) or (statement.default_block is not None)
            if has_more:
                next_check = self._new_block(f"select_next_{idx}_")
                created.append(next_check)
                cmp_res = self._tmp()
                self.value_types[cmp_res] = "Bool"
                check_block.instructions.append(IRInstruction("==", cmp_res, (picked, str(idx))))
                check_block.instructions.append(IRInstruction("br_if", None, (cmp_res, case_block.name, next_check.name)))
            else:
                check_block.instructions.append(IRInstruction("jump", None, (case_block.name,)))
                next_check = None

            self.names = dict(base_names)
            self.moved = dict(base_moved)
            if case.binding and case.binding != "_":
                val_reg = self._tmp()
                self.value_types[val_reg] = case_elem_types[idx]
                case_block.instructions.append(IRInstruction("conc.select_take", val_reg, (sel_id, str(idx), case_elem_types[idx])))
                self.names[case.binding] = val_reg
                self.moved[case.binding] = False
            arm_end = self._statements(case.body.statements, case_block, created)
            if not self._terminated(arm_end):
                arm_end.instructions.append(IRInstruction("jump", None, (merge.name,)))
                paths.append((
                    arm_end,
                    {k: v for k, v in self.names.items() if k in base_names},
                    {k: v for k, v in self.moved.items() if k in base_names},
                ))
            check_block = next_check

        if statement.default_block is not None and check_block is not None:
            self.names = dict(base_names)
            self.moved = dict(base_moved)
            def_end = self._statements(statement.default_block.statements, check_block, created)
            if not self._terminated(def_end):
                def_end.instructions.append(IRInstruction("jump", None, (merge.name,)))
                paths.append((
                    def_end,
                    {k: v for k, v in self.names.items() if k in base_names},
                    {k: v for k, v in self.moved.items() if k in base_names},
                ))

        created.append(merge)
        self.names, self.moved = self._merge_at_block(merge, paths, base_names, base_moved)
        return merge, created

    def _value_moved(self, value: str) -> bool:
        return value.startswith("%") and any(current == value and self.moved.get(name, False) for name, current in self.names.items())

    def _assigned_names(self, statements) -> set[str]:
        assigned: set[str] = set()
        for statement in statements:
            if isinstance(statement, AssignStmt):
                assigned.add(statement.name)
            elif isinstance(statement, IfStmt):
                assigned.update(self._assigned_names(statement.then_block.statements))
                if statement.else_block:
                    assigned.update(self._assigned_names(statement.else_block.statements))
            elif isinstance(statement, (WhileStmt, DoWhileStmt)):
                assigned.update(self._assigned_names(statement.body.statements))
            elif isinstance(statement, ForStmt):
                assigned.add(statement.name)
                assigned.update(self._assigned_names(statement.body.statements))
            elif isinstance(statement, SelectStmt):
                for case in statement.cases:
                    assigned.update(self._assigned_names(case.body.statements))
                if statement.default_block:
                    assigned.update(self._assigned_names(statement.default_block.statements))
        return assigned

    def _moved_names(self, statements) -> set[str]:
        moved: set[str] = set()
        for statement in statements:
            if isinstance(statement, ExprStmt):
                expression = statement.expression
                if (
                    isinstance(expression, CallExpr)
                    and isinstance(expression.callee, NameExpr)
                    and expression.callee.name == "send"
                    and len(expression.arguments) >= 2
                    and isinstance(expression.arguments[1], NameExpr)
                ):
                    moved.add(expression.arguments[1].name)
            elif isinstance(statement, IfStmt):
                moved.update(self._moved_names(statement.then_block.statements))
                if statement.else_block:
                    moved.update(self._moved_names(statement.else_block.statements))
            elif isinstance(statement, (WhileStmt, DoWhileStmt)):
                moved.update(self._moved_names(statement.body.statements))
            elif isinstance(statement, ForStmt):
                moved.update(self._moved_names(statement.body.statements))
            elif isinstance(statement, SelectStmt):
                for case in statement.cases:
                    moved.update(self._moved_names(case.body.statements))
                if statement.default_block:
                    moved.update(self._moved_names(statement.default_block.statements))
        return moved

    def _tmp(self) -> str:
        self.counter += 1
        while f"%t{self.counter}" in self.value_types:
            self.counter += 1
        return f"%t{self.counter}"

    def _record_expr_type(self, result: str, expression) -> str:
        inf = getattr(expression, "inferred_type", None)
        if inf is not None and result.startswith("%"):
            self.value_types[result] = str(inf)
        return result

    def _emit_expr(self, expression, block: IRBlock) -> tuple[str, IRBlock]:
        self._cur_block = block
        val = self._expr(expression, block)
        return val, (self._cur_block or block)

    def _emit_borrow_place(self, operand, mode: str) -> str:
        if isinstance(operand, DerefExpr):
            return self._expr(operand.operand, self._cur_block)
        if isinstance(operand, NameExpr):
            op, args = "borrow.var", (self._expr(operand, self._cur_block), mode)
        elif isinstance(operand, FieldExpr):
            if isinstance(operand.target, (FieldExpr, IndexExpr)):
                target = self._emit_borrow_place(operand.target, mode)
            elif isinstance(operand.target, DerefExpr):
                target = self._expr(operand.target.operand, self._cur_block)
            else:
                target = self._expr(operand.target, self._cur_block)
            op, args = "borrow.field", (target, operand.field_name, mode)
        elif isinstance(operand, IndexExpr):
            if isinstance(operand.collection, (FieldExpr, IndexExpr)):
                coll = self._emit_borrow_place(operand.collection, mode)
            elif isinstance(operand.collection, DerefExpr):
                coll = self._expr(operand.collection.operand, self._cur_block)
            else:
                coll = self._expr(operand.collection, self._cur_block)
            idx = self._expr(operand.index, self._cur_block)
            op, args = "borrow.index", (coll, idx, mode)
        else:
            op, args = "borrow.val", (self._expr(operand, self._cur_block), mode)
        result = self._tmp()
        self._cur_block.instructions.append(IRInstruction(op, result, args))
        inf = getattr(operand, "inferred_type", None)
        if inf is not None:
            ref_name = "MutRef" if mode == "mut" else "Ref"
            self.value_types[result] = f"{ref_name}<{inf}>"
        return result

    def _expr(self, expression, block: IRBlock) -> str:
        self._cur_block = block
        res = self._expr_raw(expression)
        return self._record_expr_type(res, expression)

    def _expr_raw(self, expression) -> str:
        if isinstance(expression, IntLiteral):
            if getattr(expression.inferred_type, "name", None) in UINT_BITS:
                result = self._tmp()
                self._cur_block.instructions.append(IRInstruction("move", result, (str(expression.value),)))
                return result
            return str(expression.value)
        if isinstance(expression, FloatLiteral):
            return repr(expression.value)
        if isinstance(expression, BoolLiteral):
            return "true" if expression.value else "false"
        if isinstance(expression, CharLiteral):
            result = self._tmp(); self._cur_block.instructions.append(IRInstruction("const.char", result, (str(ord(expression.value)),))); return result
        if isinstance(expression, ComptimeExpr):
            return self._expr(expression.operand, self._cur_block)
        if isinstance(expression, StringLiteral):
            result = self._tmp()
            self._cur_block.instructions.append(IRInstruction("const.text", result, (repr(expression.value),)))
            return result
        if isinstance(expression, MapLiteral):
            mt = getattr(expression, "inferred_type", None)
            kt = str(mt.args[0]) if mt and len(mt.args) == 2 else "Text"
            vt = str(mt.args[1]) if mt and len(mt.args) == 2 else "Int32"
            kv: list[str] = [kt, vt]
            for k, v in expression.entries:
                kv.append(self._expr(k, self._cur_block))
                kv.append(self._expr(v, self._cur_block))
            result = self._tmp(); self._cur_block.instructions.append(IRInstruction("map.make", result, tuple(kv))); return result
        if isinstance(expression, (ArrayLiteral, TupleLiteral)):
            values = tuple(self._expr(item, self._cur_block) for item in expression.elements)
            if isinstance(expression, ArrayLiteral):
                type_args = getattr(getattr(expression, "inferred_type", None), "args", ())
                typ = type_args[0] if type_args else "Int32"
                op, args = "array.make", (str(typ), *values)
            else:
                typ = getattr(expression, "inferred_type", None)
                types = tuple(str(t) for t in getattr(typ, "args", ()))
                op, args = "tuple.make", (*types, *values)
            result = self._tmp(); self._cur_block.instructions.append(IRInstruction(op, result, args)); return result
        if isinstance(expression, RecordLiteral):
            args = [expression.record_name]
            for field_name, value_expr in expression.fields:
                args.extend((field_name, self._expr(value_expr, self._cur_block)))
            result = self._tmp(); self._cur_block.instructions.append(IRInstruction("record.make", result, tuple(args))); return result
        if isinstance(expression, FieldExpr):
            if isinstance(expression.target, NameExpr) and expression.target.name in self.enum_names:
                result = self._tmp(); self._cur_block.instructions.append(IRInstruction("enum.make", result, (expression.target.name, expression.field_name))); return result
            target = self._expr(expression.target, self._cur_block)
            tt = getattr(expression.target, "inferred_type", None)
            op = "py.getattr" if (tt is not None and tt.name == "PyValue") else "field.get"
            result = self._tmp(); self._cur_block.instructions.append(IRInstruction(op, result, (target, expression.field_name))); return result
        if isinstance(expression, IndexExpr):
            coll, idx = self._expr(expression.collection, self._cur_block), self._expr(expression.index, self._cur_block)
            ct = getattr(expression.collection, "inferred_type", None)
            op = "py.getitem" if (ct is not None and ct.name == "PyValue") else "index.get"
            result = self._tmp(); self._cur_block.instructions.append(IRInstruction(op, result, (coll, idx))); return result
        if isinstance(expression, BorrowExpr):
            mode = "mut" if expression.mutable else "ref"
            return self._emit_borrow_place(expression.operand, mode)
        if isinstance(expression, DerefExpr):
            ptr = self._expr(expression.operand, self._cur_block); result = self._tmp(); self._cur_block.instructions.append(IRInstruction("deref.get", result, (ptr,))); return result
        if isinstance(expression, CastExpr):
            value = self._expr(expression.operand, self._cur_block)
            result = self._tmp()
            args = (str(convert_type(expression.target_type)), value)
            if expression.checked:
                args += ("checked",)
            self._cur_block.instructions.append(IRInstruction("cast", result, args))
            return result
        if isinstance(expression, TryExpr):
            value = self._expr(expression.operand, self._cur_block); result = self._tmp(); typ = getattr(expression, "inferred_type", None); self._cur_block.instructions.append(IRInstruction("try.unwrap", result, (value, str(typ) if typ else "Int32", "Text"))); return result
        if isinstance(expression, AsyncExpr):
            fut_t = getattr(expression, "inferred_type", None)
            elem_t = fut_t.args[0] if (fut_t is not None and getattr(fut_t, "args", None)) else "Unit"
            task_name, cap_args = self._lift_task("async", expression.body, getattr(expression, "captured_vars", []), str(elem_t))
            result = self._tmp()
            self._cur_block.instructions.append(IRInstruction("conc.async", result, (task_name, str(elem_t), *cap_args)))
            return result
        if isinstance(expression, AwaitExpr):
            fut_val = self._expr(expression.operand, self._cur_block)
            fut_t = getattr(expression.operand, "inferred_type", None)
            elem_s = str(fut_t.args[0]) if (fut_t is not None and getattr(fut_t, "args", None)) else "Unit"
            result = self._tmp()
            self._cur_block.instructions.append(IRInstruction("conc.await", result, (fut_val, elem_s)))
            return result
        if isinstance(expression, MatchExpr):
            return self._match_expression(expression, self._cur_block)
        if isinstance(expression, NameExpr):
            if expression.name in self.py_import_aliases:
                result = self._tmp()
                self._cur_block.instructions.append(IRInstruction("py.import", result, (expression.name,)))
                return result
            if expression.name not in self.names:
                raise LanFlowError(f"unknown SSA value {expression.name}", expression.span)
            if self.moved.get(expression.name, False):
                raise LanFlowError(f"use of moved binding {expression.name}", expression.span)
            return self.names[expression.name]
        if isinstance(expression, UnaryExpr):
            operand = self._expr(expression.operand, self._cur_block)
            result = self._tmp()
            self._cur_block.instructions.append(IRInstruction(f"unary.{expression.operator}", result, (operand,)))
            return result
        if isinstance(expression, BinaryExpr):
            if expression.operator == "&&":
                sc = IfExpr(expression.span, expression.left, expression.right, BoolLiteral(expression.span, False))
                sc.inferred_type = getattr(expression, "inferred_type", None)
                return self._if_expression(sc, self._cur_block)
            if expression.operator == "||":
                sc = IfExpr(expression.span, expression.left, BoolLiteral(expression.span, True), expression.right)
                sc.inferred_type = getattr(expression, "inferred_type", None)
                return self._if_expression(sc, self._cur_block)
            left = self._expr(expression.left, self._cur_block)
            right = self._expr(expression.right, self._cur_block)
            result = self._tmp()
            self._cur_block.instructions.append(IRInstruction(expression.operator, result, (left, right)))
            return result
        if isinstance(expression, IfExpr):
            return self._if_expression(expression, self._cur_block)
        if isinstance(expression, RangeExpr):
            raise LanFlowError("range expressions are only valid in for loops", expression.span)
        if isinstance(expression, LambdaExpr):
            lam_name, fn_type_str, cap_args = self._lift_closure(expression)
            result = self._tmp()
            self._cur_block.instructions.append(IRInstruction("closure.make", result, (lam_name, fn_type_str, *cap_args)))
            return result
        if isinstance(expression, CallExpr):
            if isinstance(expression.callee, FieldExpr):
                target = expression.callee.target
                variant = isinstance(target, NameExpr) and target.name in self.enum_names
                if not variant:
                    recv = self._expr(target, self._cur_block)
            args = tuple(self._expr(argument, self._cur_block) for argument in expression.arguments)
            if isinstance(expression.callee, FieldExpr):
                if variant:
                    result = self._tmp()
                    self._cur_block.instructions.append(IRInstruction("enum.make", result, (expression.callee.target.name, expression.callee.field_name, *args)))
                    return result
                recv_type_obj = getattr(expression.callee.target, "inferred_type", None)
                if recv_type_obj is not None and recv_type_obj.name == "PyValue":
                    result = self._tmp()
                    self._cur_block.instructions.append(IRInstruction("py.call_method", result, (recv, expression.callee.field_name, *args)))
                    return result
                recv_type = getattr(recv_type_obj, "name", "Value")
                call_name = f"{recv_type}_{expression.callee.field_name}"
                args = (recv, *args)
            elif getattr(expression.callee, "inferred_type", None) is not None and expression.callee.inferred_type.name == "PyValue":
                callee_val = self._expr(expression.callee, self._cur_block)
                result = self._tmp()
                self._cur_block.instructions.append(IRInstruction("py.call", result, (callee_val, *args)))
                return result
            elif getattr(expression.callee, "inferred_type", None) is not None and expression.callee.inferred_type.name == "Fn":
                callee_t = expression.callee.inferred_type
                callee_val = self._expr(expression.callee, self._cur_block)
                result = self._tmp()
                self._cur_block.instructions.append(IRInstruction("closure.call", result, (callee_val, str(callee_t), *args)))
                return result
            elif isinstance(expression.callee, NameExpr):
                call_name = expression.callee.name
            else:
                raise LanFlowError("SSA lowering requires named calls", expression.span)
            result = self._tmp()
            self._cur_block.instructions.append(IRInstruction(f"call {call_name}", result, args))
            if call_name == "send" and len(expression.arguments) >= 2 and isinstance(expression.arguments[1], NameExpr):
                self.moved[expression.arguments[1].name] = True
            return result
        raise LanFlowError(f"SSA lowering does not support {type(expression).__name__}", expression.span)

    def _if_expression(self, expression: IfExpr, current: IRBlock) -> str:
        condition, current = self._emit_expr(expression.condition, current)
        then_block = self._new_block("then")
        else_block = self._new_block("else")
        join_block = self._new_block("join")
        current.instructions.append(IRInstruction("br_if", None, (condition, then_block.name, else_block.name)))
        incoming, incoming_moved = dict(self.names), dict(self.moved)
        self.names, self.moved = dict(incoming), dict(incoming_moved)
        then_value, then_end = self._emit_expr(expression.then_expr, then_block)
        then_names, then_moved = dict(self.names), dict(self.moved)
        then_end.instructions.append(IRInstruction("jump", None, (join_block.name,)))
        self.names, self.moved = dict(incoming), dict(incoming_moved)
        else_value, else_end = self._emit_expr(expression.else_expr, else_block)
        else_names, else_moved = dict(self.names), dict(self.moved)
        else_end.instructions.append(IRInstruction("jump", None, (join_block.name,)))
        branch_moved = any(
            moved and not incoming_moved.get(name, False)
            for name, moved in then_moved.items()
        ) or any(
            moved and not incoming_moved.get(name, False)
            for name, moved in else_moved.items()
        )
        self.names, self.moved = self._merge_at_block(
            join_block,
            [(then_end, then_names, then_moved), (else_end, else_names, else_moved)],
            incoming,
            incoming_moved,
        )
        result = self._tmp()
        join_block.instructions.append(IRInstruction("phi", result, (f"{then_end.name}:{then_value}", f"{else_end.name}:{else_value}"), branch_moved))
        self.names = incoming
        self.moved[result] = branch_moved
        self._active_blocks.extend([then_block, else_block, join_block])
        self._cur_block = join_block
        return result

    def _match_statement(self, statement: MatchStmt, current: IRBlock):
        subject, current = self._emit_expr(statement.subject, current)
        join = self._new_block("match_join")
        incoming = dict(self.names)
        incoming_moved = dict(self.moved)
        created = []
        arm_paths = []
        next_block = current
        for index, (pattern, guard, arm) in enumerate(statement.arms):
            arm_block = self._new_block("match_arm")
            # PatternChecker proves exhaustiveness. A failed test on the last
            # variant would add a spurious predecessor with no incoming phi value.
            fallback = self._new_block("match_next") if index + 1 < len(statement.arms) else None
            if pattern == "_" or fallback is None:
                next_block.instructions.append(IRInstruction("jump", None, (arm_block.name,)))
            else:
                cond = self._tmp()
                self.value_types[cond] = "Bool"
                next_block.instructions.append(IRInstruction("enum.is_tag", cond, (subject, pattern, guard)))
                next_block.instructions.append(IRInstruction("br_if", None, (cond, arm_block.name, fallback.name)))
            self.names = dict(incoming)
            self.moved = dict(incoming_moved)
            bindings = statement.arm_bindings[index] if index < len(statement.arm_bindings) else []
            for payload_index, binding in enumerate(bindings):
                if binding != "_":
                    value = self._tmp()
                    arm_block.instructions.append(IRInstruction("enum.field", value, (subject, pattern, guard, str(payload_index))))
                    enum_decl = self.enums.get(pattern)
                    if enum_decl is not None:
                        variant = next((v for v in enum_decl.variants if v.name == guard), None)
                        if variant and payload_index < len(variant.payload_types):
                            self.value_types[value] = str(convert_type(variant.payload_types[payload_index]))
                    self.names[binding] = value
                    self.moved[binding] = False
            nested: list[IRBlock] = []
            end = self._statements(arm.statements, arm_block, nested)
            if not self._terminated(end):
                end.instructions.append(IRInstruction("jump", None, (join.name,)))
                arm_paths.append((end, dict(self.names), dict(self.moved)))
            created.extend([*nested, arm_block])
            if fallback is not None:
                created.append(fallback)
                next_block = fallback
        if arm_paths:
            self.names, self.moved = self._merge_exit(join, arm_paths, incoming)
        else:
            self.names, self.moved = dict(incoming), dict(incoming_moved)
        return join, created + [join]

    def _match_expression(self, expression: MatchExpr, current: IRBlock) -> str:
        subject, current = self._emit_expr(expression.subject, current)
        join = self._new_block("match_join")
        incoming = dict(self.names)
        incoming_moved = dict(self.moved)
        values = []
        created = []
        next_block = current
        for index, (pattern, guard, arm_expr) in enumerate(expression.arms):
            arm_block = self._new_block("match_arm")
            fallback = self._new_block("match_next") if index + 1 < len(expression.arms) else None
            if pattern == "_" or fallback is None:
                next_block.instructions.append(IRInstruction("jump", None, (arm_block.name,)))
            else:
                cond = self._tmp()
                self.value_types[cond] = "Bool"
                next_block.instructions.append(IRInstruction("enum.is_tag", cond, (subject, pattern, guard)))
                target = fallback.name if fallback else join.name
                next_block.instructions.append(IRInstruction("br_if", None, (cond, arm_block.name, target)))
            self.names = dict(incoming)
            self.moved = dict(incoming_moved)
            bindings = expression.arm_bindings[index] if index < len(expression.arm_bindings) else []
            for payload_index, binding in enumerate(bindings):
                if binding != "_":
                    value_name = self._tmp()
                    arm_block.instructions.append(IRInstruction("enum.field", value_name, (subject, pattern, guard, str(payload_index))))
                    enum_decl = self.enums.get(pattern)
                    if enum_decl is not None:
                        variant = next((v for v in enum_decl.variants if v.name == guard), None)
                        if variant and payload_index < len(variant.payload_types):
                            self.value_types[value_name] = str(convert_type(variant.payload_types[payload_index]))
                    self.names[binding] = value_name
                    self.moved[binding] = False
            value, arm_end = self._emit_expr(arm_expr, arm_block)
            values.append((arm_end, value))
            arm_end.instructions.append(IRInstruction("jump", None, (join.name,)))
            created.append(arm_block)
            if fallback:
                created.append(fallback)
                next_block = fallback
        if next_block is not join and not self._terminated(next_block):
            next_block.instructions.append(IRInstruction("jump", None, (join.name,)))
        result = self._tmp()
        join.instructions.append(IRInstruction("phi", result, tuple(f"{b.name}:{v}" for b, v in values)))
        self.names = dict(incoming)
        self.moved = dict(incoming_moved)
        self._active_blocks.extend(created + [join])
        self._cur_block = join
        return result


def lower_to_ssa(program: Program, *, include_stages: bool = False) -> IRModule:
    return Lowerer().lower(program, include_stages=include_stages)


_PURE_OPS = {"+", "-", "*", "/", "%", "<", "<=", ">", ">=", "==", "!=", "&&", "||", "|", "&", "^", "<<", ">>"}
_COMMUTATIVE_OPS = {"+", "*", "&", "|", "^", "==", "!="}
_TERMINATORS = {"ret", "br_if", "jump"}


def _literal(value: str):
    if value in {"true", "false"}:
        return value == "true"
    try:
        return float(value) if "." in value else int(value)
    except ValueError:
        return None


def _fold(op: str, args: tuple[str, ...]):
    values = [_literal(arg) for arg in args]
    if any(value is None for value in values):
        return None
    try:
        if op.startswith("unary."):
            value = values[0]
            operator = op[6:]
            result = -value if operator == "-" else (not value if operator == "!" else +value)
        else:
            left, right = values
            result = {"+": lambda: left + right, "-": lambda: left - right, "*": lambda: left * right,
                      "/": lambda: divide(left, right), "%": lambda: remainder(left, right), "<": lambda: left < right,
                      "<=": lambda: left <= right, ">": lambda: left > right, ">=": lambda: left >= right,
                      "==": lambda: left == right, "!=": lambda: left != right, "&&": lambda: bool(left and right),
                      "||": lambda: bool(left or right), "|": lambda: int(left) | int(right), "&": lambda: int(left) & int(right),
                      "^": lambda: int(left) ^ int(right), "<<": lambda: int(left) << int(right), ">>": lambda: int(left) >> int(right)}[op]()
        return "true" if result is True else "false" if result is False else str(result)
    except (ArithmeticError, KeyError):
        return None


def natural_loops(blocks: list[IRBlock]):
    """Yield structured loop headers, their preheaders, and CFG member names."""
    by_name = {b.name: b for b in blocks}
    preds = {b.name: set() for b in blocks}
    successors = {}
    for block in blocks:
        if not block.instructions:
            continue
        term = block.instructions[-1]
        targets = term.args[1:3] if term.op == "br_if" else term.args[:1] if term.op == "jump" else ()
        successors[block.name] = targets
        for target in targets:
            if target in preds:
                preds[target].add(block.name)

    for header in blocks:
        if not header.name.startswith("loop") or not header.name[4:].isdigit():
            continue
        # Nested blocks can precede their own preheader in the emitted list.
        # A predecessor reachable without visiting this header is an entry,
        # not a back edge. Ignore unreachable or irreducible loops.
        outside = {header.name}
        pending = [blocks[0].name]
        while pending:
            name = pending.pop()
            if name not in outside:
                outside.add(name)
                pending.extend(successors.get(name, ()))
        outside.remove(header.name)
        entries = preds[header.name] & outside
        if len(entries) != 1:
            continue
        preheader = by_name[next(iter(entries))]
        if preheader.instructions[-1].op != "jump":
            continue
        pending = list(preds[header.name] - entries)
        if not pending:
            continue
        members = {header.name}
        while pending:
            name = pending.pop()
            if name in members:
                continue
            members.add(name)
            pending.extend(preds.get(name, ()))
        if members.isdisjoint(outside):
            yield header, preheader, members


_FIELD_SCALARS = {"Int32", "UInt8", "UInt16", "UInt32", "UInt64", "Float64", "Bool", "Char"}


def _stable_field(ins, types, records):
    # Only by-value records. Dereferencing a reference can observe writes.
    return (ins.op == "field.get" and types.get(ins.args[0]) in records
            and types.get(ins.result) in _FIELD_SCALARS)


def _stable_operands(ins, pinned):
    # Address-taken registers denote mutable locations even in SSA.
    return (ins.result not in pinned and not ins.moved
            and all(arg not in pinned for arg in ins.args))


def _inline_leaves(module, records):
    """Expand small straight-line computations once, before local simplification."""
    leaves = {}
    allowed = {"+", "-", "*", "&", "|", "^", "unary.-", "unary.!", "move", "field.get"}
    for fn in module.functions:
        if fn.is_task or len(fn.blocks) != 1 or fn.return_type not in _FIELD_SCALARS:
            continue
        if any(ty not in _FIELD_SCALARS and ty not in records for _, ty in fn.params):
            continue
        code = fn.blocks[0].instructions
        params = [i.result for i in code if i.op == "param"]
        body = [i for i in code[:-1] if i.op != "param"]
        if not 1 <= len(body) <= 12 or code[-1].op != "ret" or code[-1].args != (body[-1].result,):
            continue
        if any(i.moved or i.op not in allowed or fn.value_types.get(i.result) not in _FIELD_SCALARS
               or (i.op == "field.get" and not _stable_field(i, fn.value_types, records))
               for i in body):
            continue
        leaves[fn.name] = (fn, params, body)

    for caller in module.functions:
        budget = 96
        serial = 0
        types = caller.value_types
        for block in caller.blocks:
            out = []
            for call in block.instructions:
                leaf = leaves.get(call.op[5:]) if call.op.startswith("call ") else None
                if not leaf or not call.result or call.moved or len(leaf[2]) > budget:
                    out.append(call)
                    continue
                fn, params, body = leaf
                if len(call.args) != len(params) or types.get(call.result) != fn.return_type:
                    out.append(call)
                    continue
                # No calls, writes, borrows, control transfers or traps in the
                # template. Arguments have already been evaluated in the caller.
                rename = dict(zip(params, call.args))
                for inst in body:
                    dest = call.result
                    if inst is not body[-1]:
                        while True:
                            serial += 1
                            dest = f"%t_inline_{serial}"
                            if dest not in types:
                                break
                        types[dest] = fn.value_types[inst.result]
                    args = tuple(rename.get(a, a) for a in inst.args)
                    out.append(IRInstruction(inst.op, dest, args, span=call.span))
                    rename[inst.result] = dest
                budget -= len(body)
            block.instructions = out


def _dominator_order(blocks, preds):
    """Find immediate dominators in reverse postorder, including loop joins."""
    by_name = {b.name: b for b in blocks}
    successors = {b.name: [] for b in blocks}
    for child, parents in preds.items():
        for parent in parents:
            successors[parent].append(child)
    root = blocks[0].name
    pending = [(root, False)]
    seen, order = set(), []
    while pending:
        node, done = pending.pop()
        if done:
            order.append(node)
        elif node not in seen:
            seen.add(node)
            pending.append((node, True))
            pending.extend((child, False) for child in successors[node])
    order.reverse()
    rank = {name: i for i, name in enumerate(order)}
    parent = {root: root}
    changed = True
    while changed:
        changed = False
        for name in order[1:]:
            incoming = [p for p in preds[name] if p in parent]
            common = incoming[0]
            for other in incoming[1:]:
                while common != other:
                    if rank[common] > rank[other]:
                        common = parent[common]
                    else:
                        other = parent[other]
            if parent.get(name) != common:
                parent[name] = common
                changed = True
    for name in order:
        yield by_name[name], parent[name]



def _hoist_loop_invariants(function: IRFunction, pinned, records) -> None:
    """Hoist pure non-trapping loop-invariant SSA instructions into a loop's jump preheader."""
    licm_ops = (_PURE_OPS - {"/", "%"}) | {"unary.-", "unary.!", "const.text"}
    for header, preheader, members in natural_loops(function.blocks):
        loop_blocks = [b for b in function.blocks if b.name in members]
        changed = True
        while changed:
            changed = False
            loop_defs = {
                ins.result
                for b in loop_blocks
                for ins in b.instructions
                if ins.result
            }
            for b in loop_blocks:
                # The header condition can contain invariant expressions too.
                kept: list[IRInstruction] = []
                for ins in b.instructions:
                    if (
                        ins.result
                        and _stable_operands(ins, pinned)
                        and (ins.op in licm_ops or _stable_field(ins, function.value_types, records)
                             or (ins.op == "cast" and ins.args[0] == "Float64"
                                 and function.value_types.get(ins.args[1]) == "Int32"))
                        and function.value_types.get(ins.result) != "Text"
                        and not any(arg in loop_defs for arg in ins.args if arg.startswith("%"))
                    ):
                        preheader.instructions.insert(max(0, len(preheader.instructions) - 1), ins)
                        loop_defs.discard(ins.result)
                        changed = True
                    else:
                        kept.append(ins)
                b.instructions = kept


def _eliminate_common_subexprs(function: IRFunction, pinned, records) -> None:
    replacements: dict[str, str] = {}
    available_by_block: dict[str, dict[tuple, str]] = {}
    preds: dict[str, list[str]] = {b.name: [] for b in function.blocks}
    for b in function.blocks:
        if b.instructions:
            term = b.instructions[-1]
            targets = term.args[1:] if term.op == "br_if" else term.args[:1] if term.op == "jump" else ()
            for target in targets:
                if target in preds: preds[target].append(b.name)
    def resolve(value: str) -> str:
        while value in replacements and replacements[value] != value: value = replacements[value]
        return value
    # A join inherits only expressions available on every path to it.
    for block, parent in _dominator_order(function.blocks, preds):
        table = available_by_block.get(parent, {}).copy()
        for ins in block.instructions:
            if ins.op != "phi":
                ins.args = tuple(resolve(a) for a in ins.args)
            if (ins.result and _stable_operands(ins, pinned)
                    and (ins.op in _PURE_OPS or ins.op in {"unary.-", "unary.!"}
                         or _stable_field(ins, function.value_types, records))):
                operands = tuple(resolve(a) for a in ins.args)
                result_type = function.value_types.get(ins.result)
                # Text concatenation is ordered. Only commute numeric addition.
                if ins.op in _COMMUTATIVE_OPS and (ins.op != "+" or result_type in _FIELD_SCALARS):
                    operands = tuple(sorted(operands))
                key = (ins.op, result_type, operands)
                previous = table.get(key)
                if previous:
                    replacements[ins.result] = previous
                    ins.op = "move"
                    ins.args = (previous,)
                else:
                    table[key] = ins.result
        available_by_block[block.name] = table
    for block in function.blocks:
        for ins in block.instructions:
            if ins.op == "phi":
                ins.args = tuple(f"{a.split(':',1)[0]}:{resolve(a.split(':',1)[1])}" if ":" in a else resolve(a) for a in ins.args)
            else:
                ins.args = tuple(resolve(a) for a in ins.args)


def _eliminate_ssa_bounds_checks(function: IRFunction) -> None:
    """Prove array offsets from a guard and a non-wrapping induction phi."""
    function.vector_latches.clear()
    defs = {}
    owners = {}
    borrowed = set()
    preds = {b.name: set() for b in function.blocks}
    for block in function.blocks:
        for ins in block.instructions:
            if ins.result:
                defs[ins.result] = ins
                owners[ins.result] = block.name
            if ins.op == "borrow.var":
                borrowed.add(ins.args[0])
        if block.instructions:
            term = block.instructions[-1]
            targets = term.args[1:3] if term.op == "br_if" else term.args[:1] if term.op == "jump" else ()
            for target in targets:
                if target in preds:
                    preds[target].add(block.name)

    def source(value):
        # Follow SSA copies, never a snapshot of an address-taken location.
        while value in defs and value not in borrowed:
            ins = defs[value]
            if ins.moved:
                return None
            if ins.op != "move":
                return ins
            value = ins.args[0]
        return None

    def constant(text):
        if not text.isascii() or not text.isdecimal():
            return None
        value = int(text)
        return value if value <= 2147483647 else None

    for header, preheader, members in natural_loops(function.blocks):
        term = header.instructions[-1]
        if term.op != "br_if":
            continue
        cond, body, exit_name = term.args
        # The successful edge must be the only way into the loop body.
        if body not in members or exit_name in members or preds[body] != {header.name}:
            continue
        test = source(cond)
        if not test or test.op != "<":
            continue
        idx, limit = test.args
        phi = defs.get(idx)
        if (not phi or phi.op != "phi" or owners[idx] != header.name or idx in borrowed
                or function.value_types.get(idx) != "Int32" or len(phi.args) != 2):
            continue
        incoming = dict(arg.split(":", 1) for arg in phi.args if ":" in arg)
        if set(incoming) != preds[header.name] or len(incoming) != 2:
            continue
        start = constant(incoming.pop(preheader.name))
        step = source(next(iter(incoming.values())))
        # i < length <= INT_MAX guarantees that i+1 cannot wrap. Larger
        # strides need a separate proof even if the stride is positive.
        if start is None or not step or step.op != "+" or step.args != (idx, "1"):
            continue
        bound = source(limit)
        width = 1
        if bound and bound.op == "/":
            width = constant(bound.args[1])
            if not width:
                continue
            bound = source(bound.args[0])
        if not bound or bound.op != "call len":
            continue
        array = bound.args[0]
        if (owners.get(array) in members or array in borrowed
                or not function.value_types.get(array, "").startswith("Array<")):
            continue

        def safe_offset(value):
            # start <= i < len implies -start <= offset <= 0.
            # i < len/width implies width*i + (width-1) < len. Each
            # intermediate fits Int32 even for the last complete group.
            delta = 0
            expr = source(value)
            if expr and expr.op in {"+", "-"}:
                amount = constant(expr.args[1])
                if amount is None:
                    return None
                delta = amount if expr.op == "+" else -amount
                value = expr.args[0]
            if width == 1:
                return delta if value == idx and -start <= delta <= 0 else None
            product = source(value)
            if (product and product.op == "*" and 0 <= delta < width
                    and product.args in ((idx, str(width)), (str(width), idx))):
                return delta
            return None

        # Only hint at SIMD for complete, read-only, straight-line Int32
        # groups. LLVM still performs its own legality and alias analysis.
        hint = (width in (3, 4) and start == 0 and len(members) == 3
                and function.value_types.get(array) == "Array<Int32>")
        offsets = set()
        for block in function.blocks:
            if block.name not in members:
                continue
            for ins in block.instructions:
                if (block is not header and ins.op in {"index.get", "index.set", "index.get_unchecked"}
                        and ins.args[0] == array):
                    offset = safe_offset(ins.args[1])
                    if offset is not None:
                        if ins.op == "index.set":
                            ins.op = "index.set_unchecked"
                        else:
                            ins.op = "index.get_unchecked"
                            offsets.add(offset)
                            continue
                if ins.op not in {"phi", "move", "+", "-", "*", "<", "jump", "br_if"}:
                    hint = False
                if ins.op == "br_if" and block is not header:
                    hint = False
        if hint and len(offsets) == width:
            function.vector_latches.update(preds[header.name] - {preheader.name})


def _analyze_memory_layouts(module: IRModule, function: IRFunction) -> None:
    """Identify escape-proven Auto-SoA record arrays and stack-promotable fixed arrays."""
    records_by_name = {r.name: r for r in getattr(module, "records", []) if not getattr(r, "type_params", ())}
    block_names = {b.name for b in function.blocks}
    defs: dict[str, tuple[IRBlock, IRInstruction]] = {}
    def_counts: dict[str, int] = {}
    uses_of: dict[str, list[tuple[IRBlock, IRInstruction]]] = {}
    move_children: dict[str, list[str]] = {}

    for b in function.blocks:
        for ins in b.instructions:
            if ins.result:
                def_counts[ins.result] = def_counts.get(ins.result, 0) + 1
                defs[ins.result] = (b, ins)
            if ins.op == "move" and ins.result and len(ins.args) == 1 and ins.args[0].startswith("%"):
                move_children.setdefault(ins.args[0], []).append(ins.result)
            for arg in ins.args:
                val = arg.split(":", 1)[1] if (ins.op == "phi" and ":" in arg and arg.split(":", 1)[0] in block_names) else arg
                if val.startswith("%"):
                    uses_of.setdefault(val, []).append((b, ins))

    def move_closure(root: str) -> set[str]:
        seen = {root}
        stack = [root]
        while stack:
            cur = stack.pop()
            for ch in move_children.get(cur, ()):
                if def_counts.get(ch, 0) == 1 and ch not in seen:
                    seen.add(ch)
                    stack.append(ch)
        return seen

    soa_arrays: dict[str, dict] = {}
    stack_arrays: set[str] = set()
    function.soa_params = {}

    # Parameter layouts are private LLVM scratch copies. Do not speculate
    # across calls, writes, indirect accesses, concurrency or exceptional exits.
    readonly_ops = _PURE_OPS | {"param", "phi", "move", "jump", "br_if", "ret",
                                "call len", "index.get", "index.get_unchecked",
                                "field.get", "unary.-", "unary.!", "cast"}
    can_pack = (not function.is_task and function.return_type == "Int32"
                and len(function.params) == 1 and function.params[0][1].startswith("Array<")
                and all(i.op in readonly_ops for b in function.blocks for i in b.instructions))
    loops = None

    def counted_loop(header, preheader):
        # Match a zero-based unit stride, not merely a large upper bound:
        # e.g. 127..128 is one iteration and cannot amortize a copy.
        branch = header.instructions[-1]
        if branch.op != "br_if" or branch.args[0] not in defs:
            return None
        test = defs[branch.args[0]][1]
        if test.op != "<" or test.args[0] not in defs:
            return None
        block, phi = defs[test.args[0]]
        if block is not header or phi.op != "phi" or len(phi.args) != 2:
            return None
        initial = preheader.name + ":0"
        if initial not in phi.args:
            return None
        back = next((a.partition(":")[2] for a in phi.args if a != initial), "")
        if back not in defs:
            return None
        step = defs[back][1]
        return test if step.op == "+" and step.args == (phi.result, "1") else None

    def repeated_scan(loads, aliases):
        # This is a profitability heuristic. The separate use checks below
        # establish that the copy cannot observe writes or escape.
        nonlocal loops
        if loops is None:
            loops = [(counted_loop(h, p), blocks) for h, p, blocks in natural_loops(function.blocks)]
        for cond, inner in loops:
            if cond is None or cond.args[1] not in defs:
                continue
            length = defs[cond.args[1]][1]
            if length.op != "call len" or length.args[0] not in aliases:
                continue
            if not any(defs[r][0].name in inner and idx == cond.args[0] and safe
                       for r, (idx, safe) in loads.items()):
                continue
            for test, outer in loops:
                if (test and inner < outer and test.args[1].isdecimal()
                        and int(test.args[1]) >= 16):
                    return True
        return False

    for b in function.blocks:
        for ins in b.instructions:
            param = can_pack and ins.op == "param" and ins.result == "%" + function.params[0][0]
            if not param and (ins.op != "array.make" or not ins.result or len(ins.args) < 2):
                continue
            arr_reg = ins.result
            n_elems = 0 if param else len(ins.args) - 1
            rec_name = function.params[0][1][6:-1] if param else ins.args[0]
            closure = move_closure(arr_reg)

            # 1. Try Ownership-Driven Auto-SoA for Array<Record> with >= 2 fields.
            rdecl = records_by_name.get(rec_name)
            if rdecl is not None and len(rdecl.fields) >= 2:
                rec_field_names = [f.name for f in rdecl.fields]
                valid_field_set = set(rec_field_names)
                soa_ok = True
                used_fields_set: set[str] = set()
                elem_loads: dict[str, tuple[str, bool]] = {}
                element_copies: dict[str, str] = {}

                for r in closure:
                    for _, uins in uses_of.get(r, ()):
                        if uins is ins or (uins.op == "move" and uins.result in closure):
                            continue
                        if uins.op == "call len" and uins.args == (r,):
                            continue
                        if uins.op in {"index.get", "index.get_unchecked"} and len(uins.args) >= 2 and uins.args[0] == r and uins.args[1] != r and uins.result:
                            ereg = uins.result
                            if def_counts.get(ereg, 0) != 1:
                                soa_ok = False
                                break
                            # A local copy of a read-only element shares the
                            # checked index. Any other use requires the full record.
                            copies = move_closure(ereg)
                            for copy in copies:
                                if copy != ereg:
                                    element_copies[copy] = ereg
                                for _, eins in uses_of.get(copy, ()):
                                    if eins.op == "move" and eins.result in copies:
                                        continue
                                    if (eins.op == "field.get" and len(eins.args) >= 2
                                            and eins.args[0] == copy and eins.args[1] in valid_field_set):
                                        used_fields_set.add(eins.args[1])
                                    else:
                                        soa_ok = False
                                        break
                                if not soa_ok:
                                    break
                            if not soa_ok:
                                break
                            elem_loads[ereg] = (uins.args[1], uins.op == "index.get_unchecked")
                            continue
                        soa_ok = False
                        break
                    if not soa_ok:
                        break

                if soa_ok and elem_loads:
                    used_fields = [f for f in rec_field_names if f in used_fields_set]
                    elide_records: set[str] = set()
                    for v_arg in set(ins.args[1:]):
                        if v_arg.startswith("%") and v_arg in defs and def_counts.get(v_arg, 0) == 1:
                            db, dins = defs[v_arg]
                            if db is b and dins.op == "record.make" and dins.args and dins.args[0] == rec_name:
                                if all(ui is ins for _, ui in uses_of.get(v_arg, ())):
                                    elide_records.add(v_arg)
                    layouts = function.soa_params if param else soa_arrays
                    layouts[arr_reg] = {
                        "repeated": (param or n_elems > 256) and repeated_scan(elem_loads, closure),
                        "entry": b is function.blocks[0],
                        "record": rec_name,
                        "length": n_elems,
                        "aliases": closure,
                        "used_fields": used_fields,
                        "elem_loads": elem_loads,
                        "element_copies": element_copies,
                        "elide_records": elide_records,
                        "stack_storage": n_elems <= 256,
                    }
                    continue

            # 2. Try Escape-Proven Stack Array Promotion for remaining small fixed arrays.
            if param or n_elems > 256:
                continue
            stk_ok = True
            for r in closure:
                for _, uins in uses_of.get(r, ()):
                    if uins is ins or (uins.op == "move" and uins.result in closure):
                        continue
                    if uins.op == "call len" and uins.args == (r,):
                        continue
                    if uins.op in {"index.get", "index.get_unchecked"} and len(uins.args) >= 2 and uins.args[0] == r and uins.args[1] != r:
                        continue
                    if uins.op in {"index.set", "index.set_unchecked"} and len(uins.args) >= 3 and uins.args[0] == r and uins.args[1] != r and uins.args[2] != r:
                        continue
                    stk_ok = False
                    break
                if not stk_ok:
                    break
            if stk_ok:
                stack_arrays.add(arr_reg)

    function.soa_arrays = soa_arrays
    function.stack_arrays = stack_arrays


def optimize_ssa(module: IRModule, level: int = 1) -> IRModule:
    """Run conservative SSA simplification passes while preserving ownership boundaries."""
    if level <= 0:
        return module
    records = {r.name for r in module.records if not r.type_params}
    if level >= 2:
        # Preserve record call boundaries at O2. O3 also admits by-value fields.
        _inline_leaves(module, records if level >= 3 else set())
    for function in module.functions:
        function.stack_arrays = set()
        function.soa_arrays = {}
        for _ in range(max(1, level)):
            reachable = {function.blocks[0].name}
            changed = True
            while changed:
                changed = False
                for block in function.blocks:
                    if block.name not in reachable:
                        continue
                    for instruction in block.instructions:
                        if instruction.op == "jump" and instruction.args and instruction.args[0] not in reachable:
                            reachable.add(instruction.args[0]); changed = True
                        elif instruction.op == "br_if":
                            for target in instruction.args[1:3]:
                                if target not in reachable:
                                    reachable.add(target); changed = True
            function.blocks[:] = [block for block in function.blocks if block.name in reachable]
            pinned: set[str] = set()
            for b in function.blocks:
                for ins in b.instructions:
                    if ins.op in {"borrow.var", "borrow.field", "borrow.index", "field.set", "index.set", "index.set_unchecked"} and ins.args:
                        if ins.args[0].startswith("%"):
                            pinned.add(ins.args[0])
            replacements: dict[str, str] = {}
            block_names = {b.name for b in function.blocks}

            def replace_arg(arg: str) -> str:
                label, sep, value = arg.partition(":")
                edge = sep and label in block_names
                if not edge:
                    value = arg
                seen = set()
                while value in replacements and value not in seen:
                    seen.add(value)
                    value = replacements[value]
                return f"{label}:{value}" if edge else value

            for block in function.blocks:
                new_instructions = []
                for instruction in block.instructions:
                    args = tuple(replace_arg(arg) for arg in instruction.args)
                    instruction.args = args
                    # Bare integer operands carry no signedness. Keep a typed
                    # definition until a fold can preserve its unsigned width.
                    if (function.value_types.get(instruction.result) in UINT_BITS and
                            (instruction.op in _PURE_OPS or instruction.op in {"move", "unary.-", "unary.+"})):
                        new_instructions.append(instruction)
                        continue
                    # A copy of address-taken storage snapshots its current value.
                    # Substituting the source after a later write would alias it.
                    if (instruction.op == "move" and instruction.result
                            and instruction.result not in pinned and not instruction.moved
                            and len(args) == 1 and args[0] not in pinned
                            and not args[0].startswith("%t")):
                        replacements[instruction.result] = args[0]
                        continue
                    folded = _fold(instruction.op, args) if instruction.result and instruction.result not in pinned and (instruction.op in _PURE_OPS or instruction.op.startswith("unary.")) and not instruction.moved else None
                    if folded is not None:
                        replacements[instruction.result] = folded
                        continue
                    new_instructions.append(instruction)
                block.instructions = new_instructions
            # Phi back edges and nested blocks can use a definition before the
            # simplifier visits it. Repair those uses before deleting dead inputs.
            if replacements:
                for block in function.blocks:
                    for instruction in block.instructions:
                        instruction.args = tuple(replace_arg(a) for a in instruction.args)
            _hoist_loop_invariants(function, pinned, records)
            _eliminate_common_subexprs(function, pinned, records)
            if level >= 2:
                _eliminate_ssa_bounds_checks(function)
            uses = set()
            for block in function.blocks:
                for instruction in block.instructions:
                    for arg in instruction.args:
                        value = arg.split(":", 1)[1] if ":" in arg and arg.split(":", 1)[0] in block_names else arg
                        if value.startswith("%"):
                            uses.add(value)
            for block in function.blocks:
                block.instructions[:] = [instruction for instruction in block.instructions if not (instruction.result and instruction.result not in uses and instruction.result not in pinned and instruction.op not in _TERMINATORS and instruction.op not in {"phi"} and not instruction.moved and not instruction.op.startswith(("call ", "py.", "conc.", "closure.call")))]
        if level >= 2:
            _analyze_memory_layouts(module, function)
    return module
