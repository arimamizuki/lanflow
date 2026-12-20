"""Conservative, pipeline-local fusion before SSA task lifting."""
import os
from dataclasses import replace

from .ast import (AssignStmt, BinaryExpr, CallExpr, ExprStmt, ForStmt, IntLiteral,
                  LetStmt, NameExpr, Program, RangeExpr, ReturnStmt, TypeName)


# Interleaved W7 measurements favor separate workers on Linux.
DEFAULT_STAGE_FUSION = os.name == "nt"


class _Ineligible(Exception):
    """The loop does not prove one-to-one, side-effect-free transfer."""


def _require(condition):
    if not condition:
        raise _Ineligible


def _name(expr, name):
    return isinstance(expr, NameExpr) and expr.name == name


def _call(stmt, names, channel, arity):
    _require(isinstance(stmt, ExprStmt))
    call = stmt.expression
    _require(isinstance(call, CallExpr) and isinstance(call.callee, NameExpr)
             and call.callee.name in names and len(call.arguments) == arity
             and _name(call.arguments[0], channel))
    return call


def _loop(stage, sink):
    statements = stage.body.statements
    if statements and isinstance(statements[-1], ReturnStmt) and statements[-1].value is None:
        statements = statements[:-1]
    prefix = []
    while sink and statements and isinstance(statements[0], LetStmt):
        binding = statements[0]
        _require(isinstance(binding.initializer, IntLiteral)
                 and (binding.type_name is None or binding.type_name.name == "Int32"))
        prefix.append(binding)
        statements = statements[1:]
    _require(statements and isinstance(statements[0], ForStmt))
    loop, tail = statements[0], statements[1:]
    bounds = loop.iterable
    _require(isinstance(bounds, RangeExpr) and isinstance(bounds.start, IntLiteral)
             and isinstance(bounds.end, IntLiteral))
    if sink:
        # No external interaction before the final input has been consumed.
        external = {p.name for p in stage.params[1:]}
        locals_ = {b.name for b in prefix}
        for stmt in tail:
            _require(isinstance(stmt, ExprStmt) and isinstance(stmt.expression, CallExpr)
                     and len(stmt.expression.arguments) == 2)
            channel, value = stmt.expression.arguments
            _require(isinstance(channel, NameExpr) and channel.name in external
                     and isinstance(value, NameExpr) and value.name in locals_)
            _call(stmt, {"send", "atomic_add"}, channel.name, 2)
    elif tail:
        _require(len(tail) == 1)
        _call(tail[0], {"close"}, stage.params[-1].name, 1)
    return loop, prefix, (bounds.start.value, bounds.end.value)


def _combine(group, *, sink):
    """Build a single loop. Evaluate each message exactly once, even if unused."""
    first, last = group[0], group[-1]
    _require(all(s.params for s in group))
    final_loop, prefix, bounds = _loop(last, sink)
    params = last.params if sink else first.params
    taken = {p.name for p in params} | {b.name for b in prefix}
    _require(final_loop.name not in taken)
    taken.add(final_loop.name)
    statements = []
    value = None

    def bind(expr):
        name = f"_lf_fused_{len(statements)}"
        while name in taken:
            name += "_"
        taken.add(name)
        statements.append(LetStmt(expr.span, name, TypeName(expr.span, "Int32"), expr, False))
        return NameExpr(expr.span, name)

    for index, stage in enumerate(group):
        is_source = not sink and index == 0
        is_sink = sink and stage is last
        loop, _, limits = _loop(stage, is_sink)
        _require(limits == bounds)
        channels = 1 if is_source or is_sink else 2
        _require(len(stage.params) >= channels and (is_sink or len(stage.params) == channels))
        for param in stage.params[:channels]:
            t = param.type_name
            _require(t is not None and t.name == "Channel" and len(t.args) == 1 and t.args[0].name == "Int32")
        names = {loop.name: final_loop.name}
        if is_sink:
            names.update((b.name, b.name) for b in prefix)
        received = 0

        def rewrite(expr):
            nonlocal received
            if isinstance(expr, IntLiteral):
                return expr
            if isinstance(expr, NameExpr) and expr.name in names:
                return replace(expr, name=names[expr.name])
            if isinstance(expr, BinaryExpr) and expr.operator in {"+", "-", "*", "&", "|", "^"}:
                return replace(expr, left=rewrite(expr.left), right=rewrite(expr.right))
            _require(not is_source and isinstance(expr, CallExpr) and _name(expr.callee, "recv")
                     and len(expr.arguments) == 1 and _name(expr.arguments[0], stage.params[0].name))
            received += 1
            if value is not None:
                return value
            return replace(expr, arguments=[replace(expr.arguments[0], name=params[0].name)])

        body = loop.body.statements
        _require(body)
        for stmt in body if is_sink else body[:-1]:
            if isinstance(stmt, LetStmt):
                _require(not stmt.mutable and stmt.name not in names
                         and (stmt.type_name is None or stmt.type_name.name == "Int32"))
                names[stmt.name] = bind(rewrite(stmt.initializer)).name
            else:
                _require(is_sink and isinstance(stmt, AssignStmt)
                         and any(b.name == stmt.name for b in prefix))
                statements.append(replace(stmt, value=rewrite(stmt.value)))
        if not is_sink:
            send = _call(body[-1], {"send"}, stage.params[-1].name, 2)
            output = rewrite(send.arguments[1])
            if stage is last:
                send = replace(send, arguments=[replace(send.arguments[0], name=params[-1].name), output])
                statements.append(replace(body[-1], expression=send))
            else:
                value = bind(output)
        _require(received == (0 if is_source else 1))

    merged = replace(final_loop, body=replace(final_loop.body, statements=statements))
    template = last if sink else first
    body = [merged if isinstance(stmt, ForStmt) else stmt for stmt in template.body.statements]
    return replace(template, capacity=first.capacity, body=replace(template.body, statements=body))


def _chain(edges):
    # Preserve declaration order, including the ABI order of external arguments.
    _require(len(edges) >= 2)
    names = [edges[0][0]]
    for left, right, feedback in edges:
        _require(not feedback and left == names[-1] and right not in names)
        names.append(right)
    return names


def fuse_pipeline_stages(program: Program) -> Program:
    """Fold pure maps into a reduction or a fixed generator, keeping one live edge."""
    stages = {s.name: s for s in program.stages}
    pipelines = []
    for pipe in program.pipelines:
        pipelines.append(pipe)
        try:
            names = _chain(pipe.edges)
        except _Ineligible:
            continue
        # A private declaration avoids changing another pipeline using the same stage.
        for sink in (True, False):
            group = names[1:] if sink else names[:-1]
            try:
                fused = _combine([stages[n] for n in group], sink=sink)
            except _Ineligible:
                continue
            name = f"_lf_fusion_{len(stages)}"
            while name in stages:
                name += "_"
            stages[name] = replace(fused, name=name)
            edge = (names[0], name, False) if sink else (name, names[-1], False)
            pipelines[-1] = replace(pipe, edges=[edge])
            break
    return replace(program, stages=list(stages.values()), pipelines=pipelines)
