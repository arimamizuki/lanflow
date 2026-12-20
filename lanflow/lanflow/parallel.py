"""Lower parallel ranges to the existing checked spawn and channel primitives."""
from dataclasses import fields, is_dataclass

from . import ast as a
from .errors import LanFlowError


def _validate(node, depth=0):
    if isinstance(node, (a.ReturnStmt, a.TryExpr)):
        raise LanFlowError("parallel for cannot return or propagate errors", node.span)
    if not depth and isinstance(node, (a.BreakStmt, a.ContinueStmt)):
        raise LanFlowError("parallel for cannot break or continue", node.span)
    if isinstance(node, (a.ForStmt, a.WhileStmt, a.DoWhileStmt)):
        depth += 1
    if isinstance(node, (list, tuple)):
        for item in node:
            _validate(item, depth)
    elif is_dataclass(node):
        for field in fields(node):
            _validate(getattr(node, field.name), depth)


def lower_parallel(loop, workers, prefix):
    s = loop.span
    if not 1 <= workers <= 32:
        raise LanFlowError("parallel for expects 1..32 workers", s)
    if not isinstance(loop.iterable, a.RangeExpr):
        raise LanFlowError("parallel for requires an Int32 range", s)
    _validate(loop.body)
    lanes = max(4, workers)

    def ref(key):
        return a.NameExpr(s, prefix + key)

    def num(value):
        return a.IntLiteral(s, value)

    def call(name, *args):
        return a.CallExpr(s, a.NameExpr(s, name), list(args))

    def bind(key, expr, kind=None, mutable=False):
        return a.LetStmt(s, prefix + key, kind, expr, mutable)

    def wide(expr):
        return a.CastExpr(s, expr, a.TypeName(s, "Float64"))

    def op(left, symbol, right):
        return a.BinaryExpr(s, left, symbol, right)

    def repeat(key, count, *items):
        return a.ForStmt(s, prefix + key, a.RangeExpr(s, num(0), num(count)), a.Block(s, list(items)))

    # Each ticket belongs to exactly one consumer, including late thieves.
    # At least four lanes keep signed ticket counters safe across all Int32
    # bounds. Float64 represents these candidate indices exactly, even on
    # the final failed claim beyond INT_MAX. Narrow only inside the range.
    counters = [f"next{i}" for i in range(lanes)]
    claim = [bind("ticket", num(0), mutable=True)]
    for i, key in enumerate(counters):
        take = a.AssignStmt(s, prefix + "ticket", call("atomic_add", ref(key), num(1)))
        claim.append(a.IfStmt(s, op(ref("lane"), "==", num(i)), a.Block(s, [take]), None))
    offset = op(wide(ref("ticket")), "*", wide(num(lanes)))
    # Each ticket reserves a contiguous chunk. Compute in Float64 until
    # after the bounds check, including the final incomplete chunk.
    position = op(offset, "+", wide(ref("lane")))
    index = op(wide(ref("lo")), "+", op(position, "*", wide(ref("chunk"))))
    inner = [
        bind("item", op(ref("index"), "+", wide(ref("step")))),
        a.IfStmt(s, op(ref("item"), ">=", wide(ref("hi"))), a.Block(s, [a.BreakStmt(s)]), None),
        a.LetStmt(s, loop.name, None, a.CastExpr(s, ref("item"), a.TypeName(s, "Int32")), False),
        *loop.body.statements,
    ]
    claim.extend([
        bind("index", index),
        a.IfStmt(s, op(ref("index"), ">=", wide(ref("hi"))), a.Block(s, [a.BreakStmt(s)]), None),
        a.ForStmt(s, prefix + "step", a.RangeExpr(s, num(0), ref("chunk")), a.Block(s, inner)),
    ])
    rotate = repeat("pass", lanes,
                    bind("lane", op(op(ref("owner"), "+", ref("pass")), "%", num(lanes))),
                    a.WhileStmt(s, a.BoolLiteral(s, True), a.Block(s, claim)))
    worker = a.SpawnStmt(s, a.Block(s, [
        rotate, a.ExprStmt(s, call("send", ref("done"), num(1))),
    ]))
    join = repeat("join", workers, bind("ignored", call("recv", ref("done"))))
    # Attach ownership to the synthetic join only. Never infer it from names.
    join.parallel_owned = tuple(prefix + key for key in ["done", *counters])
    scheduler = [
        bind("length", op(wide(ref("hi")), "-", wide(ref("lo")))),
        bind("size", num(1), mutable=True),
    ]
    # Keep small loops stealable at single-iteration granularity.
    for size in (8, 64):
        enough = op(ref("length"), ">=", wide(num(lanes * size * 32)))
        scheduler.append(a.IfStmt(s, enough, a.Block(s, [
            a.AssignStmt(s, prefix + "size", num(size)),
        ]), None))
    scheduler.extend([
        bind("chunk", ref("size")),
        bind("done", call("channel", num(workers)), a.TypeName(s, "Channel", [a.TypeName(s, "Int32")])),
        *(bind(key, call("atomic", num(0))) for key in counters),
        repeat("worker", workers, bind("owner", ref("worker")), worker),
        join,
    ])
    scope = [
        bind("lo", loop.iterable.start, a.TypeName(s, "Int32")),
        bind("hi", loop.iterable.end, a.TypeName(s, "Int32")),
        a.IfStmt(s, op(ref("lo"), "<", ref("hi")), a.Block(s, scheduler), None),
    ]
    return a.IfStmt(s, a.BoolLiteral(s, True), a.Block(s, scope), None)
