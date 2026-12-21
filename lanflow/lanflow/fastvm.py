from __future__ import annotations

from .numeric import UINT_BITS

from dataclasses import dataclass
from typing import Any

from .ast import (
    ArrayLiteral, AssignStmt, BinaryExpr, Block, BoolLiteral, BreakStmt,
    CallExpr, CastExpr, CharLiteral, ContinueStmt, DoWhileStmt, ExprStmt,
    FieldAssignStmt, FieldExpr, FloatLiteral, ForStmt, FunctionDecl, IfExpr,
    IfStmt, IndexAssignStmt, IndexExpr, IntLiteral, LetStmt, MapLiteral,
    MatchExpr, MatchStmt, NameExpr, RangeExpr, RecordLiteral, ReturnStmt,
    SpawnStmt, StringLiteral, TryExpr, TupleLiteral, UnaryExpr, WhileStmt,
)
from .errors import LanFlowError


class UnsupportedFastVM(Exception):
    """Raised during compilation when a function uses features handled by the tree-walker."""


@dataclass
class CompiledFunction:
    name: str
    param_slots: tuple[int, ...]
    num_slots: int
    code: list[tuple]


class _Compiler:
    def __init__(self, enums: dict[str, Any]):
        self.enums = enums
        self.code: list[tuple] = []
        self.scopes: list[dict[str, int]] = [{}]
        self.num_slots = 0
        self.loop_stack: list[tuple[list[int], list[int]]] = []

    def _alloc(self, name: str) -> int:
        slot = self.num_slots
        self.num_slots += 1
        self.scopes[-1][name] = slot
        return slot

    def _lookup(self, name: str, span) -> int:
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        raise UnsupportedFastVM(f"outer or dynamic name {name} at {span}")

    def _emit(self, *op) -> int:
        idx = len(self.code)
        self.code.append(op)
        return idx

    def _patch(self, idx: int, target: int) -> None:
        op = self.code[idx]
        self.code[idx] = (*op[:-1], target)

    def compile(self, fn: FunctionDecl) -> CompiledFunction:
        if any(p.type_name and p.type_name.name in {"Ref", "MutRef", "PyValue", "Channel", "Mutex", "Atomic", "CancelToken", "Future"} for p in fn.params):
            raise UnsupportedFastVM("reference parameter requires interpreter")
        param_slots = tuple(self._alloc(p.name) for p in fn.params)
        self._block(fn.body, push_scope=False)
        self._emit("RET_NONE")
        return CompiledFunction(fn.name, param_slots, self.num_slots, self.code)

    def _block(self, block: Block, push_scope: bool = True) -> None:
        if push_scope:
            self.scopes.append({})
        try:
            for stmt in block.statements:
                self._stmt(stmt)
        finally:
            if push_scope:
                self.scopes.pop()

    def _stmt(self, stmt) -> None:
        if isinstance(stmt, LetStmt):
            self._expr(stmt.initializer)
            slot = self._alloc(stmt.name)
            limit = None
            if stmt.type_name and stmt.type_name.name.startswith("UInt"):
                limits = {"UInt8": 2**8, "UInt16": 2**16, "UInt32": 2**32, "UInt64": 2**64}
                limit = limits.get(stmt.type_name.name)
                if limit is None:
                    raise UnsupportedFastVM("unknown uint type")
            self._emit("STORE_LET", slot, limit, stmt.type_name.name if stmt.type_name else None, stmt.span)
        elif isinstance(stmt, AssignStmt):
            slot = self._lookup(stmt.name, stmt.span)
            self._expr(stmt.value)
            self._emit("STORE_ASSIGN", slot, stmt.name, stmt.span)
        elif isinstance(stmt, FieldAssignStmt):
            if not isinstance(stmt.target.target, NameExpr):
                raise UnsupportedFastVM("non-name field assign")
            slot = self._lookup(stmt.target.target.name, stmt.span)
            self._expr(stmt.value)
            self._emit("FIELD_SET", slot, stmt.target.target.name, stmt.target.field_name, stmt.span)
        elif isinstance(stmt, IndexAssignStmt):
            if not isinstance(stmt.target.collection, NameExpr):
                raise UnsupportedFastVM("non-name index assign")
            slot = self._lookup(stmt.target.collection.name, stmt.span)
            self._expr(stmt.target.index)
            self._expr(stmt.value)
            self._emit("INDEX_SET", slot, stmt.target.collection.name, stmt.span)
        elif isinstance(stmt, ExprStmt):
            self._expr(stmt.expression)
            self._emit("POP")
        elif isinstance(stmt, ReturnStmt):
            if stmt.value is None:
                self._emit("RET_NONE")
            else:
                self._expr(stmt.value)
                self._emit("RET")
        elif isinstance(stmt, IfStmt):
            self._expr(stmt.condition)
            jmp_else = self._emit("JUMP_IF_FALSE", 0)
            self._block(stmt.then_block)
            if stmt.else_block is None:
                self._patch(jmp_else, len(self.code))
            else:
                jmp_end = self._emit("JUMP", 0)
                self._patch(jmp_else, len(self.code))
                self._block(stmt.else_block)
                self._patch(jmp_end, len(self.code))
        elif isinstance(stmt, WhileStmt):
            breaks: list[int] = []
            continues: list[int] = []
            self.loop_stack.append((breaks, continues))
            loop_start = len(self.code)
            self._expr(stmt.condition)
            jmp_exit = self._emit("JUMP_IF_FALSE", 0)
            self._block(stmt.body)
            self._emit("JUMP", loop_start)
            loop_end = len(self.code)
            self._patch(jmp_exit, loop_end)
            for idx in breaks:
                self._patch(idx, loop_end)
            for idx in continues:
                self._patch(idx, loop_start)
            self.loop_stack.pop()
        elif isinstance(stmt, DoWhileStmt):
            breaks = []
            continues = []
            self.loop_stack.append((breaks, continues))
            loop_start = len(self.code)
            self._block(stmt.body)
            cond_start = len(self.code)
            self._expr(stmt.condition)
            self._emit("JUMP_IF_TRUE", loop_start)
            loop_end = len(self.code)
            for idx in breaks:
                self._patch(idx, loop_end)
            for idx in continues:
                self._patch(idx, cond_start)
            self.loop_stack.pop()
        elif isinstance(stmt, ForStmt):
            breaks = []
            continues = []
            self.loop_stack.append((breaks, continues))
            self.scopes.append({})
            if isinstance(stmt.iterable, RangeExpr):
                self._expr(stmt.iterable.start)
                # Both bounds are expressions in the enclosing scope.
                self._expr(stmt.iterable.end)
                end_slot = self._alloc(f"__end_{self.num_slots}")
                self._emit("STORE_RAW", end_slot)
                iter_slot = self._alloc(stmt.name)
                self._emit("STORE_RAW", iter_slot)
                loop_cond = len(self.code)
                self._emit("LOAD_LT_JUMP_FALSE", iter_slot, end_slot, 0)
                jmp_exit = len(self.code) - 1
                self._block(stmt.body, push_scope=True)
                step_pos = len(self.code)
                self._emit("INC_SLOT", iter_slot)
                self._emit("JUMP", loop_cond)
                loop_end = len(self.code)
                self._patch(jmp_exit, loop_end)
                for idx in breaks:
                    self._patch(idx, loop_end)
                for idx in continues:
                    self._patch(idx, step_pos)
            else:
                self._expr(stmt.iterable)
                arr_slot = self._alloc(f"__arr_{self.num_slots}")
                self._emit("STORE_RAW", arr_slot)
                idx_slot = self._alloc(f"__idx_{self.num_slots}")
                self._emit("LOAD_CONST", 0)
                self._emit("STORE_RAW", idx_slot)
                item_slot = self._alloc(stmt.name)
                loop_cond = len(self.code)
                jmp_exit = self._emit("FOR_ITER_NEXT", arr_slot, idx_slot, item_slot, 0)
                self._block(stmt.body, push_scope=True)
                step_pos = len(self.code)
                self._emit("INC_SLOT", idx_slot)
                self._emit("JUMP", loop_cond)
                loop_end = len(self.code)
                self._patch(jmp_exit, loop_end)
                for idx in breaks:
                    self._patch(idx, loop_end)
                for idx in continues:
                    self._patch(idx, step_pos)
            self.scopes.pop()
            self.loop_stack.pop()
        elif isinstance(stmt, MatchStmt):
            if any(enum_name == "_" or variant == "_" or bindings
                   for (enum_name, variant, _), bindings in zip(stmt.arms, stmt.arm_bindings or [[] for _ in stmt.arms])):
                raise UnsupportedFastVM("match wildcard or bindings")
            for enum_name, variant, _ in stmt.arms:
                enum = self.enums.get(enum_name)
                if enum is not None and any(v.name == variant and v.payload_types for v in enum.variants):
                    raise UnsupportedFastVM("payload enum match")
            self._expr(stmt.subject)
            subj_slot = self.num_slots
            self.num_slots += 1
            self._emit("STORE_RAW", subj_slot)
            end_jumps: list[int] = []
            for enum_name, variant, body in stmt.arms:
                self._emit("LOAD_RAW", subj_slot)
                self._emit("MATCH_CHECK", enum_name, variant, stmt.span)
                jmp_next = self._emit("JUMP_IF_FALSE", 0)
                self._block(body)
                end_jumps.append(self._emit("JUMP", 0))
                self._patch(jmp_next, len(self.code))
            end_pos = len(self.code)
            for idx in end_jumps:
                self._patch(idx, end_pos)
        elif isinstance(stmt, BreakStmt):
            if not self.loop_stack:
                raise UnsupportedFastVM("break outside loop")
            self.loop_stack[-1][0].append(self._emit("JUMP", 0))
        elif isinstance(stmt, ContinueStmt):
            if not self.loop_stack:
                raise UnsupportedFastVM("continue outside loop")
            self.loop_stack[-1][1].append(self._emit("JUMP", 0))
        elif isinstance(stmt, SpawnStmt):
            captures = self._captured_names(stmt.body)
            cap_names = [name for name in captures if any(name in s for s in self.scopes)]
            cap_slots = tuple(self._lookup(name, stmt.span) for name in cap_names)
            sub_compiler = _Compiler(self.enums)
            sub_param_slots = tuple(sub_compiler._alloc(name) for name in cap_names)
            sub_compiler._block(stmt.body, push_scope=False)
            sub_compiler._emit("RET_NONE")
            sub_fn = CompiledFunction("<spawn>", sub_param_slots, sub_compiler.num_slots, sub_compiler.code)
            self._emit("SPAWN_COMPILED", sub_fn, cap_slots, stmt.span)
        else:
            raise UnsupportedFastVM(f"unsupported stmt {type(stmt).__name__}")

    @staticmethod
    def _captured_names(block: Block) -> list[str]:
        from dataclasses import fields, is_dataclass

        seen: list[str] = []
        seen_set: set[str] = set()
        locals_: set[str] = set()

        def visit(node) -> None:
            if isinstance(node, NameExpr):
                if node.name not in locals_ and node.name not in seen_set:
                    seen.append(node.name)
                    seen_set.add(node.name)
                return
            if isinstance(node, AssignStmt):
                if node.name not in locals_ and node.name not in seen_set:
                    seen.append(node.name)
                    seen_set.add(node.name)
                visit(node.value)
                return
            if isinstance(node, LetStmt):
                visit(node.initializer)
                locals_.add(node.name)
                return
            if isinstance(node, ForStmt):
                visit(node.iterable)
                locals_.add(node.name)
                visit(node.body)
                return
            if isinstance(node, (list, tuple)):
                for item in node:
                    visit(item)
                return
            if is_dataclass(node):
                for f in fields(node):
                    if f.name != "span":
                        visit(getattr(node, f.name))

        visit(block)
        return seen

    def _expr(self, expr) -> None:
        if isinstance(expr, (IntLiteral, FloatLiteral, StringLiteral, CharLiteral, BoolLiteral)):
            self._emit("LOAD_CONST", expr.value)
        elif isinstance(expr, NameExpr):
            slot = self._lookup(expr.name, expr.span)
            self._emit("LOAD_VAR", slot, expr.name, expr.span)
        elif isinstance(expr, CastExpr):
            self._expr(expr.operand)
            self._emit("CAST", expr.target_type.name, expr.checked, expr.span)
        elif isinstance(expr, TryExpr):
            self._expr(expr.operand)
            self._emit("TRY_UNWRAP", expr.span)
        elif isinstance(expr, IfExpr):
            self._expr(expr.condition)
            jmp_else = self._emit("JUMP_IF_FALSE", 0)
            self._expr(expr.then_expr)
            jmp_end = self._emit("JUMP", 0)
            self._patch(jmp_else, len(self.code))
            self._expr(expr.else_expr)
            self._patch(jmp_end, len(self.code))
        elif isinstance(expr, MatchExpr):
            if any(enum_name == "_" or variant == "_" or bindings
                   for (enum_name, variant, _), bindings in zip(expr.arms, expr.arm_bindings or [[] for _ in expr.arms])):
                raise UnsupportedFastVM("match wildcard or bindings")
            for enum_name, variant, _ in expr.arms:
                enum = self.enums.get(enum_name)
                if enum is not None and any(v.name == variant and v.payload_types for v in enum.variants):
                    raise UnsupportedFastVM("payload enum match")
            self._expr(expr.subject)
            subj_slot = self.num_slots
            self.num_slots += 1
            self._emit("STORE_RAW", subj_slot)
            end_jumps: list[int] = []
            for enum_name, variant, branch in expr.arms:
                self._emit("LOAD_RAW", subj_slot)
                self._emit("MATCH_CHECK", enum_name, variant, expr.span)
                jmp_next = self._emit("JUMP_IF_FALSE", 0)
                self._expr(branch)
                end_jumps.append(self._emit("JUMP", 0))
                self._patch(jmp_next, len(self.code))
            self._emit("RAISE", "no match expression arm selected", expr.span)
            end_pos = len(self.code)
            for idx in end_jumps:
                self._patch(idx, end_pos)
        elif isinstance(expr, ArrayLiteral):
            for el in expr.elements:
                self._expr(el)
            self._emit("BUILD_LIST", len(expr.elements))
        elif isinstance(expr, TupleLiteral):
            for el in expr.elements:
                self._expr(el)
            self._emit("BUILD_TUPLE", len(expr.elements))
        elif isinstance(expr, MapLiteral):
            for k, v in expr.entries:
                self._expr(k)
                self._expr(v)
            self._emit("BUILD_MAP", len(expr.entries))
        elif isinstance(expr, RangeExpr):
            self._expr(expr.start)
            self._expr(expr.end)
            self._emit("BUILD_RANGE")
        elif isinstance(expr, IndexExpr):
            self._expr(expr.collection)
            self._expr(expr.index)
            self._emit("INDEX_GET", expr.span)
        elif isinstance(expr, RecordLiteral):
            names = tuple(name for name, _ in expr.fields)
            for _, val in expr.fields:
                self._expr(val)
            self._emit("BUILD_RECORD", expr.record_name, names)
        elif isinstance(expr, FieldExpr):
            if isinstance(expr.target, NameExpr) and expr.target.name in self.enums:
                self._emit("ENUM_CONST", expr.target.name, expr.field_name)
            else:
                self._expr(expr.target)
                self._emit("FIELD_GET", expr.field_name, expr.span)
        elif isinstance(expr, UnaryExpr):
            self._expr(expr.operand)
            self._emit("UNARY", expr.operator)
        elif isinstance(expr, BinaryExpr):
            if expr.operator == "&&":
                self._expr(expr.left)
                jmp_false = self._emit("JUMP_IF_FALSE_PEEK", 0)
                self._emit("POP")
                self._expr(expr.right)
                self._emit("BOOL_COERCE")
                self._patch(jmp_false, len(self.code))
            elif expr.operator == "||":
                self._expr(expr.left)
                jmp_true = self._emit("JUMP_IF_TRUE_PEEK", 0)
                self._emit("POP")
                self._expr(expr.right)
                self._emit("BOOL_COERCE")
                self._patch(jmp_true, len(self.code))
            else:
                self._expr(expr.left)
                self._expr(expr.right)
                self._emit("BINARY", expr.operator, UINT_BITS.get(getattr(expr.inferred_type, "name", None)))
        elif isinstance(expr, CallExpr):
            if isinstance(expr.callee, FieldExpr):
                if isinstance(expr.callee.target, NameExpr) and expr.callee.target.name in self.enums:
                    raise UnsupportedFastVM("payload enum constructor")
                self._expr(expr.callee.target)
                for arg in expr.arguments:
                    self._expr(arg)
                self._emit("CALL_METHOD", expr.callee.field_name, len(expr.arguments), expr.span)
            elif isinstance(expr.callee, NameExpr):
                move_slot = None
                for idx, arg in enumerate(expr.arguments):
                    self._expr(arg)
                    if expr.callee.name == "send" and idx == 1 and isinstance(arg, NameExpr):
                        move_slot = self._lookup(arg.name, arg.span)
                if move_slot is not None:
                    self._emit("MARK_MOVED", move_slot)
                in_scope = any(expr.callee.name in s for s in self.scopes)
                if in_scope:
                    slot = self._lookup(expr.callee.name, expr.span)
                    self._emit("CALL_LOCAL", slot, expr.callee.name, len(expr.arguments), expr.span)
                else:
                    self._emit("CALL_NAME", expr.callee.name, len(expr.arguments), expr.span, expr.inferred_type)
            else:
                self._expr(expr.callee)
                for arg in expr.arguments:
                    self._expr(arg)
                self._emit("CALL_VALUE", len(expr.arguments), expr.span)
        else:
            raise UnsupportedFastVM(f"unsupported expr {type(expr).__name__}")


def try_compile_function(fn: FunctionDecl, enums: dict[str, Any]) -> CompiledFunction | None:
    try:
        return _Compiler(enums).compile(fn)
    except UnsupportedFastVM:
        return None
