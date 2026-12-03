from __future__ import annotations

from dataclasses import dataclass, field

from .ast import BinaryExpr, BoolLiteral, CallExpr, ExprStmt, FloatLiteral, FunctionDecl, IntLiteral, LetStmt, NameExpr, Program, ReturnStmt, StringLiteral, UnaryExpr
from .errors import LanFlowError
from .typesys import TypeChecker


@dataclass
class IRInstruction:
    op: str
    result: str | None = None
    args: tuple[str, ...] = ()

    def render(self) -> str:
        prefix = f"{self.result} = " if self.result else ""
        return f"    {prefix}{self.op}({', '.join(self.args)})"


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
    block: IRBlock

    def render(self) -> str:
        return f"fn {self.name} {{\n{self.block.render()}\n}}"


@dataclass
class IRModule:
    functions: list[IRFunction]

    def render(self) -> str:
        return "\n\n".join(function.render() for function in self.functions) + "\n"


class Lowerer:
    def __init__(self):
        self.counter = 0
        self.names: dict[str, str] = {}

    def lower(self, program: Program) -> IRModule:
        TypeChecker(program).check()
        return IRModule([self._function(function) for function in program.functions])

    def _function(self, function: FunctionDecl) -> IRFunction:
        self.counter = 0
        self.names = {parameter.name: f"%{parameter.name}" for parameter in function.params}
        block = IRBlock("entry")
        for parameter in function.params:
            block.instructions.append(IRInstruction("param", self.names[parameter.name], (parameter.name,)))
        for statement in function.body.statements:
            if isinstance(statement, LetStmt):
                value = self._expr(statement.initializer, block)
                name = f"%{statement.name}"
                block.instructions.append(IRInstruction("move", name, (value,)))
                self.names[statement.name] = name
            elif isinstance(statement, ExprStmt):
                self._expr(statement.expression, block)
            elif isinstance(statement, ReturnStmt):
                value = "unit" if statement.value is None else self._expr(statement.value, block)
                block.instructions.append(IRInstruction("ret", None, (value,)))
            else:
                raise LanFlowError(f"SSA lowering does not support {type(statement).__name__}", statement.span)
        return IRFunction(function.name, block)

    def _tmp(self) -> str:
        self.counter += 1
        return f"%t{self.counter}"

    def _expr(self, expression, block: IRBlock) -> str:
        if isinstance(expression, IntLiteral):
            return str(expression.value)
        if isinstance(expression, FloatLiteral):
            return repr(expression.value)
        if isinstance(expression, BoolLiteral):
            return "true" if expression.value else "false"
        if isinstance(expression, StringLiteral):
            result = self._tmp()
            block.instructions.append(IRInstruction("const.text", result, (repr(expression.value),)))
            return result
        if isinstance(expression, NameExpr):
            if expression.name not in self.names:
                raise LanFlowError(f"unknown SSA value {expression.name}", expression.span)
            return self.names[expression.name]
        if isinstance(expression, UnaryExpr):
            operand = self._expr(expression.operand, block)
            result = self._tmp()
            block.instructions.append(IRInstruction(f"unary.{expression.operator}", result, (operand,)))
            return result
        if isinstance(expression, BinaryExpr):
            left = self._expr(expression.left, block)
            right = self._expr(expression.right, block)
            result = self._tmp()
            block.instructions.append(IRInstruction(expression.operator, result, (left, right)))
            return result
        if isinstance(expression, CallExpr):
            if not isinstance(expression.callee, NameExpr):
                raise LanFlowError("SSA lowering requires named calls", expression.span)
            args = tuple(self._expr(argument, block) for argument in expression.arguments)
            result = self._tmp()
            block.instructions.append(IRInstruction(f"call {expression.callee.name}", result, args))
            return result
        raise LanFlowError(f"SSA lowering does not support {type(expression).__name__}", expression.span)


def lower_to_ssa(program: Program) -> IRModule:
    return Lowerer().lower(program)
