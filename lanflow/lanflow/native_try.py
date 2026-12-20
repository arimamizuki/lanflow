"""Lower synchronous local unwrap failures to structured control flow.

The handler runs outside the protected scope. No setjmp, global exception
state or changes to native calling conventions are needed.
"""

from copy import deepcopy
from dataclasses import fields
from . import ast as a
from .errors import LanFlowError
from .typesys import BOOL, TEXT


def walk(node):
    if isinstance(node, a.Node):
        yield node
        for field in fields(node):
            yield from walk(getattr(node, field.name))
    elif isinstance(node, (tuple, list)):
        for item in node:
            yield from walk(item)


def typed(expr, typ):
    expr.inferred_type = typ
    return expr


def lower_native_try(program):
    if not any(isinstance(n, a.TryCatchStmt) for n in walk(program)):
        return program
    functions = {fn.name: fn for fn in program.functions}
    program = deepcopy(program)
    names = {n.name for n in walk(program) if hasattr(n, "name")}
    names.update(n.error_name for n in walk(program) if isinstance(n, a.TryCatchStmt))

    def fresh():
        i = len(names)
        while f"lf_try_{i}" in names:
            i += 1
        name = f"lf_try_{i}"
        names.add(name)
        return name

    def check(expr, seen=frozenset()):
        # Reject potentially throwing calls until the ABI carries errors.
        for node in walk(expr):
            if isinstance(node, a.CallExpr):
                name = getattr(node.callee, "name", None)
                if name in functions and name not in seen:
                    check(functions[name].body, seen | {name})
                elif name not in seen and name not in {
                    "some",
                    "none",
                    "ok",
                    "err",
                    "is_ok",
                    "is_some",
                    "print",
                    "text_len",
                }:
                    raise LanFlowError(
                        "native try cannot protect this call yet", node.span
                    )
            if isinstance(
                node, (a.IndexExpr, a.AsyncExpr, a.AwaitExpr, a.SpawnStmt, a.LambdaExpr)
            ) or (isinstance(node, a.BinaryExpr) and node.operator in ("/", "%")):
                raise LanFlowError("unsupported operation inside native try", node.span)

    def status(span, error, op):
        ref = typed(a.NameExpr(span, error), TEXT)
        return typed(
            a.BinaryExpr(span, ref, op, typed(a.StringLiteral(span, ""), TEXT)), BOOL
        )

    def is_unwrap(expr):
        return (
            isinstance(expr, a.CallExpr)
            and isinstance(expr.callee, a.NameExpr)
            and expr.callee.name == "unwrap"
        )

    def sequence(stmts, error=None):
        out = []
        for i, stmt in enumerate(stmts):
            span = stmt.span
            if isinstance(stmt, a.TryCatchStmt):
                local = fresh()
                text = a.TypeName(span, "Text", [])
                out.append(
                    a.LetStmt(
                        span, local, text, typed(a.StringLiteral(span, ""), TEXT), True
                    )
                )
                body = sequence(stmt.try_block.statements, local)
                # Preserve the lexical scope of variables declared in try.
                out.append(
                    a.IfStmt(
                        span,
                        typed(a.BoolLiteral(span, True), BOOL),
                        a.Block(span, body),
                        None,
                    )
                )
                bind = a.LetStmt(
                    span,
                    stmt.error_name,
                    text,
                    typed(a.NameExpr(span, local), TEXT),
                    False,
                )
                handler = [bind] + sequence(stmt.catch_block.statements, error)
                out.append(
                    a.IfStmt(
                        span, status(span, local, "!="), a.Block(span, handler), None
                    )
                )
            elif isinstance(stmt, a.IfStmt):
                if error:
                    check(stmt.condition)
                for branch in (stmt.then_block, stmt.else_block):
                    if branch:
                        branch.statements = sequence(branch.statements, error)
                out.append(stmt)
            elif not error:
                out.append(stmt)
                for field in fields(stmt):
                    child = getattr(stmt, field.name)
                    if isinstance(child, a.Block):
                        child.statements = sequence(child.statements)
            else:
                if not isinstance(
                    stmt, (a.ReturnStmt, a.AssignStmt, a.LetStmt, a.ExprStmt)
                ):
                    raise LanFlowError("unsupported statement inside native try", span)
                expr = getattr(
                    stmt,
                    "initializer",
                    getattr(stmt, "value", getattr(stmt, "expression", None)),
                )
                # Lift only an unconditionally evaluated first operand. Moving
                # later arguments could reorder effects or break short circuiting.
                if isinstance(expr, a.BinaryExpr) and is_unwrap(expr.left):
                    first = expr.left
                    name = fresh()
                    expr.left = typed(a.NameExpr(span, name), first.inferred_type)
                elif (
                    isinstance(expr, a.CallExpr)
                    and not is_unwrap(expr)
                    and isinstance(expr.callee, a.NameExpr)
                    and expr.arguments
                    and is_unwrap(expr.arguments[0])
                ):
                    first = expr.arguments[0]
                    name = fresh()
                    expr.arguments[0] = typed(
                        a.NameExpr(span, name), first.inferred_type
                    )
                else:
                    first = None
                if first is not None:
                    let = a.LetStmt(span, name, None, first, False)
                    return out + sequence([let] + stmts[i:], error)
                if not is_unwrap(expr):
                    check(expr)
                    out.append(stmt)
                    continue
                arg = expr.arguments[0]
                check(arg)
                typ = arg.inferred_type
                temp = fresh()
                out.append(a.LetStmt(span, temp, None, arg, False))
                ref = typed(a.NameExpr(span, temp), typ)
                expr.arguments = [ref]
                if typ.name == "Option":
                    predicate = "is_some"
                    message = typed(
                        a.StringLiteral(span, "unwrap called on none"), TEXT
                    )
                elif typ.name == "Result" and typ.args[1] == TEXT:
                    predicate = "is_ok"
                    payload = typed(
                        a.CallExpr(span, a.NameExpr(span, "$result_error"), [ref]), TEXT
                    )
                    prefix = typed(
                        a.StringLiteral(span, "unwrap called on err: "), TEXT
                    )
                    message = typed(a.BinaryExpr(span, prefix, "+", payload), TEXT)
                else:
                    raise LanFlowError(
                        "native try requires Option or Result<T, Text>", span
                    )
                cond = typed(a.CallExpr(span, a.NameExpr(span, predicate), [ref]), BOOL)
                success = [stmt] + sequence(stmts[i + 1 :], error)
                failure = [a.AssignStmt(span, error, message)]
                out.append(
                    a.IfStmt(span, cond, a.Block(span, success), a.Block(span, failure))
                )
                return out
            if error and i + 1 < len(stmts):
                rest = sequence(stmts[i + 1 :], error)
                out.append(
                    a.IfStmt(span, status(span, error, "=="), a.Block(span, rest), None)
                )
                return out
        return out

    for fn in [
        *program.functions,
        *(m for impl in program.impls for m in impl.methods),
    ]:
        fn.body.statements = sequence(fn.body.statements)
    return program
