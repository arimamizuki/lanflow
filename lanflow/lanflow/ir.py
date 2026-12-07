from __future__ import annotations

from dataclasses import dataclass, field

from .ast import (ArrayLiteral, AssignStmt, AsyncExpr, AwaitExpr, BinaryExpr, BoolLiteral, BorrowExpr, BreakStmt, CallExpr, CastExpr, CharLiteral, ComptimeExpr, ContinueStmt, DerefAssignStmt, DerefExpr, DoWhileStmt, ExprStmt, FieldAssignStmt, FieldExpr, FloatLiteral, ForStmt, FunctionDecl, IfExpr, IfStmt, IndexAssignStmt, IndexExpr, IntLiteral, LambdaExpr, LetStmt, MapLiteral, MatchExpr, MatchStmt, NameExpr, Program, RangeExpr, RecordLiteral, ReturnStmt, SelectStmt, SpawnStmt, StringLiteral, TupleLiteral, TryExpr, UnaryExpr, WhileStmt)
from .errors import LanFlowError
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

    def lower(self, program: Program) -> IRModule:
        TypeChecker(program).check()
        self.task_counter = 0
        self.lifted_tasks = []
        self.enum_names = {e.name for e in getattr(program, "enums", [])}
        self.enums = {e.name: e for e in getattr(program, "enums", [])}
        self.py_import_aliases = {d.alias for d in getattr(program, "py_imports", [])}
        externs = [
            {
                "name": ext.name,
                "abi": ext.abi,
                "params": [(p.name, p.type_name.name) for p in ext.params],
                "return_type": ext.return_type.name,
            }
            for ext in getattr(program, "externs", [])
        ]
        functions = [self._function(function) for function in program.functions]
        for impl in getattr(program, "impls", []):
            target = getattr(impl.target_type, "name", str(impl.target_type))
            functions.extend(self._function(method, f"{target}_{method.name}") for method in impl.methods)
        functions.extend(self.lifted_tasks)
        return IRModule(functions, externs=externs, records=list(getattr(program, "records", [])), enums=list(getattr(program, "enums", [])), type_aliases=list(getattr(program, "type_aliases", [])), impls=list(getattr(program, "impls", [])), py_imports=list(getattr(program, "py_imports", [])))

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
        return IRFunction(name or function.name, blocks, params=params, return_type=str(convert_type(function.return_type)), value_types=value_types)

    def _statements(self, statements, block: IRBlock, blocks: list[IRBlock]) -> IRBlock:
        current = block
        for statement in statements:
            tagged_blocks = list(blocks)
            before = {id(ins) for b in tagged_blocks for ins in b.instructions}
            if isinstance(statement, LetStmt):
                value, current = self._emit_expr(statement.initializer, current)
                name = f"%{statement.name}"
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
        for name in sorted(set().union(*(set(path[1]) for path in incoming_paths)) if incoming_paths else set()):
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
        phis = {"__idx" if arr_val is not None else statement.name: header.instructions[0]}
        loop_names = dict(incoming)
        loop_moved = dict(incoming_moved)
        for name in sorted(tracked & incoming.keys()):
            result = self._tmp()
            phi = IRInstruction("phi", result, (f"{current.name}:{incoming[name]}", "pending"), incoming_moved.get(name, False))
            if incoming[name] in self.value_types:
                self.value_types[result] = self.value_types[incoming[name]]
            header.instructions.append(phi)
            phis[name] = phi
            loop_names[name] = result
            loop_moved[name] = incoming_moved.get(name, False)
        self.names = loop_names
        self.moved = loop_moved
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
        loop_key = "__idx" if arr_val is not None else statement.name
        for name, phi in phis.items():
            if name == loop_key:
                phi.args = (f"{current.name}:{start}", f"{step.name}:{step_value}")
            else:
                value = step_names.get(name, incoming.get(name))
                phi.args = (phi.args[0], f"{step.name}:{value}")
                phi.moved = step_moved.get(name, False)
        exit_paths = [(header, dict(loop_names), dict(loop_moved))] + context["breaks"]
        self.names, self.moved = self._merge_exit(exit_block, exit_paths, incoming)
        self.names.pop(statement.name, None)
        self.moved.pop(statement.name, None)
        return exit_block, [*nested, header, body, step, exit_block]

    def _merge_at_block(self, block, paths, fallback_names, fallback_moved):
        if not paths:
            return dict(fallback_names), dict(fallback_moved)
        merged = {}
        moved = {}
        for name in sorted(set().union(*(set(path[1]) for path in paths))):
            values = [path[1].get(name) for path in paths]
            if all(value == values[0] for value in values):
                if values[0] is not None:
                    merged[name] = values[0]
            else:
                result = self._tmp()
                block.instructions.append(IRInstruction("phi", result, tuple(f"{path[0].name}:{path[1].get(name)}" for path in paths), any(path[2].get(name, False) for path in paths)))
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
        if isinstance(operand, NameExpr):
            op, args = "borrow.var", (self._expr(operand, self._cur_block), mode)
        elif isinstance(operand, FieldExpr):
            if isinstance(operand.target, (FieldExpr, IndexExpr)):
                target = self._emit_borrow_place(operand.target, mode)
            else:
                target = self._expr(operand.target, self._cur_block)
            op, args = "borrow.field", (target, operand.field_name, mode)
        elif isinstance(operand, IndexExpr):
            if isinstance(operand.collection, (FieldExpr, IndexExpr)):
                coll = self._emit_borrow_place(operand.collection, mode)
            else:
                coll = self._expr(operand.collection, self._cur_block)
            idx = self._expr(operand.index, self._cur_block)
            op, args = "borrow.index", (coll, idx, mode)
        else:
            op, args = "borrow.val", (self._expr(operand, self._cur_block), mode)
        result = self._tmp()
        self._cur_block.instructions.append(IRInstruction(op, result, args))
        return result

    def _expr(self, expression, block: IRBlock) -> str:
        self._cur_block = block
        res = self._expr_raw(expression)
        return self._record_expr_type(res, expression)

    def _expr_raw(self, expression) -> str:
        if isinstance(expression, IntLiteral):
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
            value = self._expr(expression.operand, self._cur_block); result = self._tmp(); self._cur_block.instructions.append(IRInstruction("cast", result, (str(convert_type(expression.target_type)), value))); return result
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
            args = tuple(self._expr(argument, self._cur_block) for argument in expression.arguments)
            if isinstance(expression.callee, FieldExpr):
                if isinstance(expression.callee.target, NameExpr) and expression.callee.target.name in self.enum_names:
                    result = self._tmp()
                    self._cur_block.instructions.append(IRInstruction("enum.make", result, (expression.callee.target.name, expression.callee.field_name, *args)))
                    return result
                recv = self._expr(expression.callee.target, self._cur_block)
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
            fallback = self._new_block("match_next") if index + 1 < len(statement.arms) else join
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
            if fallback is not join:
                created.append(fallback)
            next_block = fallback
        if next_block is not join and not self._terminated(next_block):
            next_block.instructions.append(IRInstruction("jump", None, (join.name,)))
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


def lower_to_ssa(program: Program) -> IRModule:
    return Lowerer().lower(program)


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
                      "/": lambda: left / right, "%": lambda: left % right, "<": lambda: left < right,
                      "<=": lambda: left <= right, ">": lambda: left > right, ">=": lambda: left >= right,
                      "==": lambda: left == right, "!=": lambda: left != right, "&&": lambda: bool(left and right),
                      "||": lambda: bool(left or right), "|": lambda: int(left) | int(right), "&": lambda: int(left) & int(right),
                      "^": lambda: int(left) ^ int(right), "<<": lambda: int(left) << int(right), ">>": lambda: int(left) >> int(right)}[op]()
        return "true" if result is True else "false" if result is False else str(result)
    except (ArithmeticError, KeyError):
        return None


def _hoist_loop_invariants(function: IRFunction) -> None:
    """Hoist pure non-trapping loop-invariant SSA instructions into a loop's jump preheader."""
    licm_ops = (_PURE_OPS - {"/", "%"}) | {"unary.-", "unary.!", "const.text"}
    for hi, header in enumerate(function.blocks):
        if not header.name.startswith("loop") or header.name.startswith(("loop_body", "loop_step", "loop_cond", "loop_exit")):
            continue
        preheaders = [
            b for b in function.blocks[:hi]
            if b.instructions and b.instructions[-1].op == "jump" and b.instructions[-1].args == (header.name,)
        ]
        if len(preheaders) != 1:
            continue
        preheader = preheaders[0]
        backedges = [
            b for b in function.blocks[hi:]
            if b.instructions and any(
                ins.op in {"jump", "br_if"} and header.name in ins.args
                for ins in b.instructions
            )
        ]
        if not backedges:
            continue
        # Block order is not a loop membership test: a nested if may place
        # unrelated successor blocks between the header and a back edge.
        preds: dict[str, set[str]] = {b.name: set() for b in function.blocks}
        for b in function.blocks:
            if not b.instructions:
                continue
            term = b.instructions[-1]
            targets = term.args[1:3] if term.op == "br_if" else term.args[:1] if term.op == "jump" else ()
            for target in targets:
                if target in preds:
                    preds[target].add(b.name)
        members = {header.name}
        pending = [b.name for b in backedges]
        while pending:
            name = pending.pop()
            if name in members:
                continue
            members.add(name)
            pending.extend(preds.get(name, ()))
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
                if b is header:
                    continue
                kept: list[IRInstruction] = []
                for ins in b.instructions:
                    if (
                        ins.result
                        and not ins.moved
                        and ins.op in licm_ops
                        and not any(arg in loop_defs for arg in ins.args if arg.startswith("%"))
                    ):
                        preheader.instructions.insert(max(0, len(preheader.instructions) - 1), ins)
                        loop_defs.discard(ins.result)
                        changed = True
                    else:
                        kept.append(ins)
                b.instructions = kept


def _eliminate_common_subexprs(function: IRFunction) -> None:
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
    for block in function.blocks:
        table = {}
        if len(preds.get(block.name, [])) == 1:
            table.update(available_by_block.get(preds[block.name][0], {}))
        for ins in block.instructions:
            if ins.op != "phi":
                ins.args = tuple(resolve(a) for a in ins.args)
            if ins.result and not ins.moved and (ins.op in _PURE_OPS or ins.op in {"unary.-", "unary.!"}):
                operands = tuple(resolve(a) for a in ins.args)
                if ins.op in _COMMUTATIVE_OPS: operands = tuple(sorted(operands))
                key = (ins.op, operands)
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
    """Upgrade index.get/set to _unchecked only when provably within 0 <= idx < len(arr)."""
    len_of: dict[str, str] = {}
    less_defs: dict[str, tuple[str, str]] = {}
    step_defs: dict[str, tuple[str, int]] = {}
    for block in function.blocks:
        for ins in block.instructions:
            if ins.op == "call len" and ins.result and len(ins.args) == 1:
                len_of[ins.result] = ins.args[0]
            elif ins.op == "move" and ins.result and len(ins.args) == 1 and ins.args[0] in len_of:
                len_of[ins.result] = len_of[ins.args[0]]
            elif ins.op == "<" and ins.result and len(ins.args) == 2:
                less_defs[ins.result] = ins.args
            elif ins.op == "+" and ins.result and len(ins.args) == 2:
                inc = _literal(ins.args[1])
                if isinstance(inc, int) and inc > 0:
                    step_defs[ins.result] = (ins.args[0], inc)

    idx_map = {b.name: i for i, b in enumerate(function.blocks)}
    for hi, header in enumerate(function.blocks):
        if not header.instructions:
            continue
        term = header.instructions[-1]
        if term.op != "br_if" or not term.args or term.args[0] not in less_defs:
            continue
        idx_var, bound_var = less_defs[term.args[0]]
        if bound_var not in len_of:
            continue
        arr_var = len_of[bound_var]
        phi_ins = next((ins for ins in header.instructions if ins.op == "phi" and ins.result == idx_var), None)
        if phi_ins is None or len(phi_ins.args) < 2:
            continue
        # Every incoming value to induction phi must be either a non-negative literal or a positive increment of idx_var.
        valid_induction = True
        for incoming in phi_ins.args:
            val = incoming.split(":", 1)[1] if ":" in incoming else incoming
            lit = _literal(val)
            if isinstance(lit, int) and lit >= 0:
                continue
            step = step_defs.get(val)
            if step and step[0] == idx_var and step[1] > 0:
                continue
            valid_induction = False
            break
        if not valid_induction:
            continue
        # Only rewrite blocks inside this loop before the exit target, and only if arr_var is never rebound there.
        body_name, exit_name = term.args[1], term.args[2]
        if body_name not in idx_map or exit_name not in idx_map:
            continue
        b_start = min(hi, idx_map[body_name])
        b_end = idx_map[exit_name]
        loop_region = function.blocks[b_start:b_end]
        reassigned = {
            ins.result
            for b in loop_region
            for ins in b.instructions
            if ins.result == arr_var
        }
        if reassigned:
            continue
        for b in loop_region:
            for ins in b.instructions:
                if ins.op in {"index.get", "index.set"} and len(ins.args) >= 2 and ins.args[0] == arr_var and ins.args[1] == idx_var:
                    ins.op += "_unchecked"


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

    for b in function.blocks:
        for ins in b.instructions:
            if ins.op != "array.make" or not ins.result or len(ins.args) < 2:
                continue
            arr_reg = ins.result
            n_elems = len(ins.args) - 1
            rec_name = ins.args[0]
            closure = move_closure(arr_reg)

            # 1. Try Ownership-Driven Auto-SoA for Array<Record> with >= 2 fields.
            rdecl = records_by_name.get(rec_name)
            if rdecl is not None and len(rdecl.fields) >= 2:
                rec_field_names = [f.name for f in rdecl.fields]
                valid_field_set = set(rec_field_names)
                soa_ok = True
                used_fields_set: set[str] = set()
                elem_loads: dict[str, tuple[str, bool]] = {}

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
                            for _, eins in uses_of.get(ereg, ()):
                                if eins.op == "field.get" and len(eins.args) >= 2 and eins.args[0] == ereg and eins.args[1] in valid_field_set:
                                    used_fields_set.add(eins.args[1])
                                else:
                                    soa_ok = False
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
                    for v_arg in ins.args[1:]:
                        if v_arg.startswith("%") and v_arg in defs and def_counts.get(v_arg, 0) == 1:
                            db, dins = defs[v_arg]
                            if db is b and dins.op == "record.make" and dins.args and dins.args[0] == rec_name:
                                if all(ui is ins for _, ui in uses_of.get(v_arg, ())):
                                    elide_records.add(v_arg)
                    soa_arrays[arr_reg] = {
                        "record": rec_name,
                        "length": n_elems,
                        "aliases": closure,
                        "used_fields": used_fields,
                        "elem_loads": elem_loads,
                        "elide_records": elide_records,
                        "stack_storage": n_elems <= 256,
                    }
                    continue

            # 2. Try Escape-Proven Stack Array Promotion for remaining small fixed arrays.
            if n_elems > 256:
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
            def replace_arg(arg: str) -> str:
                if ":" in arg and arg.split(":", 1)[0] in {b.name for b in function.blocks}:
                    block_name, value = arg.split(":", 1)
                    return f"{block_name}:{replacements.get(value, value)}"
                return replacements.get(arg, arg)
            for block in function.blocks:
                new_instructions = []
                for instruction in block.instructions:
                    args = tuple(replace_arg(arg) for arg in instruction.args)
                    instruction.args = args
                    if instruction.op == "move" and instruction.result and instruction.result not in pinned and not instruction.moved and len(args) == 1 and not args[0].startswith("%t"):
                        replacements[instruction.result] = args[0]
                        continue
                    folded = _fold(instruction.op, args) if instruction.result and instruction.result not in pinned and (instruction.op in _PURE_OPS or instruction.op.startswith("unary.")) and not instruction.moved else None
                    if folded is not None:
                        replacements[instruction.result] = folded
                        continue
                    new_instructions.append(instruction)
                block.instructions = new_instructions
            _hoist_loop_invariants(function)
            _eliminate_common_subexprs(function)
            if level >= 2:
                _eliminate_ssa_bounds_checks(function)
            uses = set()
            block_names = {block.name for block in function.blocks}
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
