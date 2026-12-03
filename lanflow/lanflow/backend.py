from __future__ import annotations

from .ast import (
    BinaryExpr, BoolLiteral, CallExpr, CharLiteral, ExprStmt, FloatLiteral,
    FunctionDecl, IntLiteral, LetStmt, NameExpr, Program, ReturnStmt,
    StringLiteral, UnaryExpr,
)
from .errors import LanFlowError
from .typesys import BOOL, CHAR, FLOAT, INT, TEXT, UNIT, TypeChecker, convert_type


def emit_c11(program: Program) -> str:
    """Emit a readable C11 translation for the scalar subset of LanFlow.

    Records, channels, lambdas and match are intentionally rejected until their
    runtime ABI is fixed; this keeps generated C honest and compilable.
    """
    TypeChecker(program).check()
    lines = [
        "#include <stdbool.h>",
        "#include <stdint.h>",
        "#include <stdio.h>",
        "",
    ]
    for function in program.functions:
        lines.append(_prototype(function))
    if program.functions:
        lines.append("")
    for function in program.functions:
        lines.extend(_emit_function(function))
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _prototype(function: FunctionDecl) -> str:
    params = ", ".join(f"{_ctype(param.type_name)} {param.name}" for param in function.params) or "void"
    return f"{_ctype(function.return_type)} {function.name}({params});"


def _ctype(type_name) -> str:
    type_obj = convert_type(type_name) if hasattr(type_name, "name") else type_name
    return {
        INT: "int32_t",
        FLOAT: "double",
        BOOL: "bool",
        CHAR: "char",
        TEXT: "const char *",
        UNIT: "void",
    }.get(type_obj, "/* unsupported LanFlow type */ void *")


def _emit_function(function: FunctionDecl) -> list[str]:
    params = ", ".join(f"{_ctype(param.type_name)} {param.name}" for param in function.params) or "void"
    lines = [f"{_ctype(function.return_type)} {function.name}({params}) {{"]
    for statement in function.body.statements:
        if isinstance(statement, LetStmt):
            if statement.type_name is None:
                raise LanFlowError("C11 backend requires explicit type for let", statement.span)
            lines.append(f"    {_ctype(statement.type_name)} {statement.name} = {_expr(statement.initializer)};")
        elif isinstance(statement, ReturnStmt):
            lines.append("    return;" if statement.value is None else f"    return {_expr(statement.value)};")
        elif isinstance(statement, ExprStmt):
            lines.append(f"    {_expr(statement.expression)};")
        else:
            raise LanFlowError(f"C11 backend does not support {type(statement).__name__}", statement.span)
    lines.append("}")
    return lines


def _expr(expression) -> str:
    if isinstance(expression, IntLiteral):
        return str(expression.value)
    if isinstance(expression, FloatLiteral):
        return repr(expression.value)
    if isinstance(expression, BoolLiteral):
        return "true" if expression.value else "false"
    if isinstance(expression, CharLiteral):
        escaped = expression.value.replace("\\", "\\\\").replace("'", "\\'")
        return f"'{escaped}'"
    if isinstance(expression, StringLiteral):
        escaped = expression.value.replace("\\", "\\\\").replace('"', '\\"')
        return f'"{escaped}"'
    if isinstance(expression, NameExpr):
        return expression.name
    if isinstance(expression, UnaryExpr):
        return f"({expression.operator}{_expr(expression.operand)})"
    if isinstance(expression, BinaryExpr):
        return f"({_expr(expression.left)} {expression.operator} {_expr(expression.right)})"
    if isinstance(expression, CallExpr):
        if not isinstance(expression.callee, NameExpr):
            raise LanFlowError("C11 backend requires named calls", expression.span)
        if expression.callee.name == "print":
            if len(expression.arguments) != 1:
                raise LanFlowError("C11 print expects one argument", expression.span)
            argument = expression.arguments[0]
            if isinstance(argument, StringLiteral):
                return f"printf(\"%s\\n\", {_expr(argument)})"
            if isinstance(argument, FloatLiteral):
                return f"printf(\"%g\\n\", {_expr(argument)})"
            return f"printf(\"%d\\n\", (int)({_expr(argument)}))"
        return f"{expression.callee.name}({', '.join(_expr(arg) for arg in expression.arguments)})"
    raise LanFlowError(f"C11 backend does not support {type(expression).__name__}", expression.span)
