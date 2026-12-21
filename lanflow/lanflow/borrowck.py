"""A small, AST-level borrow checker for LanFlow references.

The checker deliberately works on the already type-checked tree.  It keeps the
ownership facts useful to diagnostics and to callers that want to inspect the
borrow graph, while leaving ordinary programs untouched.
"""
from dataclasses import dataclass, fields, is_dataclass
from .ast import (BorrowExpr, DerefExpr, DerefAssignStmt, NameExpr, FieldExpr,
                  IndexExpr, LetStmt, AssignStmt, FieldAssignStmt,
                  IndexAssignStmt, ReturnStmt, ExprStmt, CallExpr, Block,
                  IfStmt, IfExpr, WhileStmt, DoWhileStmt, ForStmt, MatchStmt,
                  MatchExpr, DeferStmt, TryCatchStmt, SelectStmt, SpawnStmt, Program,
                  LambdaExpr, AsyncExpr, ArrayLiteral, TupleLiteral, RecordLiteral, MapLiteral,
                  BreakStmt, ContinueStmt, block_falls_through)
from .errors import LanFlowError


@dataclass
class OwnershipFacts:
    function_borrows: dict[str, list[tuple[str, str, bool]]]
    violations: list[LanFlowError]


# A reborrow keeps the parent handle live but reads and writes its referent.
# This segment cannot be an identifier or a dynamic index.
_DEREF = "^"


def _paths_overlap(p1: tuple[str, ...], p2: tuple[str, ...]) -> bool:
    for seg1, seg2 in zip(p1, p2):
        if _DEREF in (seg1, seg2):
            return True
        if seg1 != "*" and seg2 != "*" and seg1 != seg2:
            return False
    return True


@dataclass
class _Borrow:
    ref: str
    owner: str
    mutable: bool
    origin_local: bool
    span: object
    path: tuple[str, ...] = ()


class Borrowck:
    def check(self, program: Program) -> OwnershipFacts:
        self._aliases = {a.name: a.target for a in getattr(program, "type_aliases", [])}
        self._records = {r.name:r for r in program.records}
        self._enums = {e.name:e for e in program.enums}
        self._functions = {fn.name: fn for fn in program.functions}
        self._loan_flows = {}
        self._handlers = []
        self._loop_loans = []
        facts = OwnershipFacts({}, [])
        for fn in program.functions:
            self._function(fn, facts)
        for impl in program.impls:
            for fn in impl.methods:
                self._function(fn, facts, f"{impl.target_type.name}.{fn.name}")
        for stage in program.stages:
            facts.function_borrows[stage.name] = []
            self._block(stage.body, {}, facts.function_borrows[stage.name], facts, stage.name, None)
        return facts

    def _resolve_type_name(self, type_name, seen: set[str] | None = None) -> str | None:
        if type_name is None:
            return None
        seen = set() if seen is None else seen
        if type_name.name in self._aliases and type_name.name not in seen:
            return self._resolve_type_name(self._aliases[type_name.name], seen | {type_name.name})
        return type_name.name

    def _contains_reference(self, ty, seen=frozenset()):
        if ty is None:
            return False
        name = ty.name
        if name in {"Ref", "MutRef"}:
            return True
        if name in {"Fn","Channel","Future"}:
            return False
        if any(self._contains_reference(t,seen) for t in getattr(ty,"args",())):
            return True
        if name in seen:
            return False
        if name in self._aliases:
            return self._contains_reference(self._aliases[name],seen|{name})
        if name in self._enums:
            return any(self._contains_reference(t, seen | {name})
                       for v in self._enums[name].variants for t in v.payload_types)
        rec = self._records.get(name)
        return bool(rec and any(self._contains_reference(f.type_name,seen|{name}) for f in rec.fields))

    def _function(self, fn, facts, name=None):
        name = name or fn.name
        active: dict[str, list[_Borrow]] = {}
        facts.function_borrows[name] = []
        # Values passed by copy live in this frame. Only the referent of a
        # reference parameter can outlive the frame.
        params = {p.name for p in fn.params if self._resolve_type_name(p.type_name) in {"Ref", "MutRef"}}
        ret_resolved = self._resolve_type_name(fn.return_type)
        self._block(fn.body, active, facts.function_borrows[name], facts,
                    fn.name, ret_resolved, params)

    def _block(self, block: Block, active, records, facts, fn_name,
               return_name=None, params=None, live_out=frozenset()):
        uses = [self._names(stmt) for stmt in block.statements]
        last = {name: i for i, names in enumerate(uses) for name in names}
        retained = set(live_out)
        for index, stmt in enumerate(block.statements):
            if isinstance(stmt, DeferStmt):
                retained.update(uses[index])
            after = retained | {name for name in active if last.get(name, -1) > index}
            future = after | uses[index]
            # A reborrow keeps its parent loan alive up to the last use.
            pending = list(future & active.keys())
            while pending:
                for loan in active[pending.pop()]:
                    if loan.owner in active and loan.owner not in future:
                        future.add(loan.owner)
                        pending.append(loan.owner)
            for ref in list(active):
                if ref not in future:
                    del active[ref]
            self._call_stores(stmt, active, params or set(), records, facts)
            self._statement(stmt, active, records, facts, fn_name, return_name,
                            params or set(), after)
            # If the next operation raises, the handler may observe this
            # intermediate state even when a later assignment replaces it.
            if self._handlers:
                self._merge_loans(self._handlers[-1], [self._handlers[-1], active])

    @staticmethod
    def _merge_loans(dest, branches, live=None):
        for name in list(dest):
            if live is not None and name not in live:
                continue
            merged = []
            for branch in branches:
                for loan in branch.get(name, ()):
                    if loan not in merged:
                        merged.append(loan)
            dest[name] = merged

    def _arm_loans(self, node, index, active, params):
        branch = {k: list(v) for k, v in active.items()}
        # Pattern validation can fail before types have been attached. Keep
        # the original diagnostic when collecting additional borrow errors.
        types = getattr(node, "binding_types", {})
        if index < len(node.arm_bindings):
            for binding in node.arm_bindings[index]:
                if self._contains_reference(types.get((index, binding))):
                    branch[binding] = [
                        _Borrow(binding, owner, mutable, local, span, path)
                        for owner, path, mutable, local, span in
                        self._extract_borrow_origins(node.subject, active, params)
                    ]
        return branch

    def _register_derived_borrows(self, ref_name: str, expr, params, active, records, facts, replace: bool = False) -> bool:
        origins = self._extract_borrow_origins(expr, active, params)
        return self._register_origins(ref_name, origins, active, records, facts, replace)

    def _register_origins(self, ref_name, origins, active, records, facts, replace=False):
        if replace and ref_name in active:
            active[ref_name] = []
        if not origins:
            return False
        created: list[_Borrow] = []
        for owner, path, mutable, origin_local, span in origins:
            self._check_conflict(owner, path, mutable, span, active, facts)
            created.append(_Borrow(ref_name, owner, mutable, origin_local, span, path))
            records.append((ref_name, owner, mutable))
        active.setdefault(ref_name, []).extend(created)
        return True

    def _extract_borrow_origins(self, expr, active, params) -> list[tuple[str, tuple[str, ...], bool, bool, object]]:
        if isinstance(expr, LambdaExpr):
            # The borrow now lives until the closure's last use, even if the
            # original local reference is never mentioned again.
            return [(b.owner, b.path, b.mutable, b.origin_local, expr.span)
                    for _, b in self._captured_borrows(expr, active)]
        if isinstance(expr, BorrowExpr):
            if isinstance(expr.operand, DerefExpr) and isinstance(expr.operand.operand, NameExpr):
                ref = expr.operand.operand.name
                return [(ref, (_DEREF,), expr.mutable, ref not in params, expr.span)]
            owner, path = self._place(expr.operand, None if isinstance(expr.operand, NameExpr) else active)
            eff_owner = owner or f"<temp@{expr.span.line}:{expr.span.column}>"
            return [(eff_owner, path if owner else (), expr.mutable, (owner is None) or (owner not in params), expr.span)]
        if isinstance(expr, NameExpr) and expr.name in active:
            return [(b.owner, b.path, b.mutable, b.origin_local, expr.span) for b in active[expr.name]]
        if isinstance(expr, (ArrayLiteral, TupleLiteral, MapLiteral, RecordLiteral)):
            return [entry for value in self._direct_expr_children(expr)
                    for entry in self._extract_borrow_origins(value, active, params)]
        if isinstance(expr, (FieldExpr, IndexExpr, DerefExpr)) and self._contains_reference(getattr(expr,"inferred_type",None)):
            if isinstance(expr, DerefExpr):
                base = expr.operand
            else:
                base = expr.target if isinstance(expr, FieldExpr) else expr.collection
            # The reference loaded through a pointer belongs to the stored
            # value. Do not copy the pointer's own exclusive loan.
            if (isinstance(base, NameExpr)
                    and self._resolve_type_name(base.inferred_type) in {"Ref", "MutRef"}):
                return [(b.owner, b.path, b.mutable, b.origin_local, expr.span)
                        for b in self._stored_sources(active, base.name)]
            return self._extract_borrow_origins(base, active, params)
        if isinstance(expr, IfExpr):
            return (
                self._extract_borrow_origins(expr.then_expr, active, params)
                + self._extract_borrow_origins(expr.else_expr, active, params)
            )
        if isinstance(expr, MatchExpr):
            out: list[tuple[str, tuple[str, ...], bool, bool, object]] = []
            for i, (_, _, branch) in enumerate(expr.arms):
                arm = self._arm_loans(expr, i, active, params)
                out.extend(self._extract_borrow_origins(branch, arm, params))
            return out
        if isinstance(expr, CallExpr):
            inf = getattr(expr, "inferred_type", None)
            if self._contains_reference(inf):
                out = []
                for i, arg in enumerate(expr.arguments):
                    if len(expr.arguments) > 1 and not self._may_flow(expr.callee, -1, i):
                        continue
                    for owner, path, is_mut, origin_local, span in self._extract_borrow_origins(arg, active, params):
                        out.append((owner, path, is_mut or (inf.name == "MutRef"), origin_local, span))
                return out
        return []

    def _captured_borrows(self, node, active):
        if not active:
            return
        seen = {p.name for p in getattr(node, "params", [])}
        for use in self._walk(node.body):
            if isinstance(use, NameExpr) and use.name in active and use.name not in seen:
                seen.add(use.name)
                for borrow in active[use.name]:
                    yield use.name, borrow

    def _check_thread_captures(self, node, active, facts, kind):
        for ref, _ in self._captured_borrows(node, active):
            self._violate(facts, f"cannot capture borrowed binding {ref} in {kind}", node.span)
            break

    @staticmethod
    def _stored_sources(active, name):
        """Follow all possible reborrows when reading a stored reference."""
        pending, seen = [name], set()
        while pending:
            ref = pending.pop()
            if ref in seen:
                continue
            seen.add(ref)
            for ptr in active.get(ref, ()):
                if ptr.path[:1] == (_DEREF,):
                    pending.append(ptr.owner)
                else:
                    yield from active.get(ptr.owner, ())

    @staticmethod
    def _storage_place(active, owner, path):
        """Only a unique route permits writing back to a particular binding."""
        seen = set()
        while path[:1] == (_DEREF,):
            parents = active.get(owner, ())
            if owner in seen or len(parents) != 1 or not parents[0].mutable:
                return None
            seen.add(owner)
            parent = parents[0]
            owner, path = parent.owner, parent.path + path[1:]
        return owner, path

    def _storage_arg(self, arg):
        ty = getattr(arg, "inferred_type", None)
        return (getattr(ty, "name", None) == "MutRef" and ty.args
                and self._contains_reference(ty.args[0]))

    @staticmethod
    def _formal(fn, expr):
        """Resolve a parameter or a chain of immutable copies. Unknowns may alias."""
        if not isinstance(expr, NameExpr):
            return None
        for stmt in reversed(fn.body.statements):
            if (isinstance(stmt, LetStmt) and stmt.name == expr.name
                    and (stmt.span.line, stmt.span.column) < (expr.span.line, expr.span.column)):
                if stmt.mutable or not isinstance(stmt.initializer, NameExpr):
                    return None
                expr = stmt.initializer
        return next((i for i, p in enumerate(fn.params) if p.name == expr.name), None)

    def _may_flow(self, callee, dst, src):
        """Could source parameter src reach storage dst, or the result (-1)?"""
        if not isinstance(callee, NameExpr) or callee.name not in self._functions:
            return True
        fn = self._functions[callee.name]
        key = (fn.name, dst, src)
        if key in self._loan_flows:
            return self._loan_flows[key]
        # Recursive calls keep the loan unless we can exclude the edge.
        self._loan_flows[key] = True
        if max(dst, src) >= len(fn.params):
            return True
        for item in self._walk(fn.body):
            if dst == -1:
                if isinstance(item, ReturnStmt) and self._formal(fn, item.value) in (None, src):
                    return True
            elif isinstance(item, (FieldAssignStmt, IndexAssignStmt, DerefAssignStmt)):
                if not self._contains_reference(getattr(item.value, "inferred_type", None)):
                    continue
                target = item.target
                while isinstance(target, (FieldExpr, IndexExpr, DerefExpr)):
                    if isinstance(target, FieldExpr):
                        target = target.target
                    elif isinstance(target, IndexExpr):
                        target = target.collection
                    else:
                        target = target.operand
                if (self._formal(fn, target) in (None, dst)
                        and self._formal(fn, item.value) in (None, src)):
                    return True
            elif isinstance(item, CallExpr):
                for i, target in enumerate(item.arguments):
                    if not self._storage_arg(target) or self._formal(fn, target) not in (None, dst):
                        continue
                    for j, value in enumerate(item.arguments):
                        if (i != j and self._contains_reference(getattr(value, "inferred_type", None))
                                and self._formal(fn, value) in (None, src)
                                and self._may_flow(item.callee, i, j)):
                            return True
        self._loan_flows[key] = False
        return False

    def _call_stores(self, node, active, params, records, facts):
        # Child blocks receive their own live sets and branch merges.
        if isinstance(node, (Block, AsyncExpr, LambdaExpr)):
            return
        for child in self._direct_expr_children(node):
            self._call_stores(child, active, params, records, facts)
        if not isinstance(node, CallExpr):
            return
        for i, dst in enumerate(node.arguments):
            if not self._storage_arg(dst):
                continue
            targets = self._extract_borrow_origins(dst, active, params)
            place = (self._storage_place(active, targets[0][0], targets[0][1])
                     if len(targets) == 1 and targets[0][2] else None)
            for j, src in enumerate(node.arguments):
                if (i == j or not self._contains_reference(getattr(src, "inferred_type", None))
                        or not self._may_flow(node.callee, i, j)):
                    continue
                origins = self._extract_borrow_origins(src, active, params)
                if not origins:
                    continue
                if any(owner.startswith("<temp") for owner, *_ in origins):
                    self._violate(facts, "cannot store reference to temporary value", src.span)
                elif place is None or place[0] in params:
                    if any(local for _, _, _, local, _ in origins):
                        self._violate(facts, "cannot store borrowed value through unresolved reference", src.span)
                else:
                    # The callee may update only one member, or skip the
                    # store. Retain the other possible origins as well.
                    self._register_origins(place[0], origins, active, records, facts)

    def _store_borrows(self, target, value, params, active, records, facts, whole=False):
        """Keep stored origins until the last use of the containing binding."""
        origins = self._extract_borrow_origins(value, active, params)
        if not origins and not whole:
            return
        # A projection may leave other members intact, or alias a dynamic index.
        # Keep their possible owners. A mutable reference is a route to the
        # storage, not the binding responsible for keeping the stored loan live.
        while isinstance(target, (FieldExpr, IndexExpr, DerefExpr)):
            if self._resolve_type_name(getattr(target, "inferred_type", None)) == "MutRef":
                break
            if isinstance(target, FieldExpr):
                target = target.target
            elif isinstance(target, IndexExpr):
                target = target.collection
            else:
                target = target.operand
        if isinstance(target, NameExpr):
            name = target.name
            if self._resolve_type_name(getattr(target, "inferred_type", None)) != "MutRef":
                self._register_origins(name, origins, active, records, facts)
                return
            loans = active.get(name, ())
            if len(loans) == 1 and loans[0].mutable:
                place = self._storage_place(active, loans[0].owner, loans[0].path)
                if place is not None and place[0] not in params:
                    self._register_origins(place[0], origins, active, records, facts,
                                           replace=whole and not place[1])
                    return
        if origins:
            self._violate(facts, "cannot store borrowed value through unresolved reference", value.span)

    def _statement(self, stmt, active, records, facts, fn_name, return_name, params, live_out):
        if isinstance(stmt, (BreakStmt, ContinueStmt)):
            if self._loop_loans:
                exits, back = self._loop_loans[-1]
                target = exits if isinstance(stmt, BreakStmt) else back
                target.append({name: list(loans) for name, loans in active.items()})
            return
        if isinstance(stmt, SpawnStmt):
            self._check_thread_captures(stmt, active, facts, "spawn")
        if isinstance(stmt, LetStmt):
            self._check_expr(stmt.initializer, active, facts, allow_borrow=True)
            self._register_derived_borrows(stmt.name, stmt.initializer, params, active, records, facts)
            # A declaration survives the join even when its original
            # variant contains no references (e.g. none() or Empty).
            if self._contains_reference(stmt.type_name or getattr(stmt.initializer, "inferred_type", None)):
                active.setdefault(stmt.name, [])
            return
        if isinstance(stmt, AssignStmt):
            self._check_direct_place(stmt.name, (), active, stmt.span, facts, "write")
            self._check_expr(stmt.value, active, facts, allow_borrow=isinstance(stmt.value, BorrowExpr))
            self._register_derived_borrows(stmt.name, stmt.value, params, active, records, facts, replace=True)
            return
        if isinstance(stmt, DerefAssignStmt):
            if isinstance(stmt.target, NameExpr):
                self._check_direct_owner(stmt.target.name, active, stmt.span, facts, "write")
            self._check_expr(stmt.target, active, facts)
            if isinstance(stmt.target, NameExpr) and stmt.target.name in active:
                if any(not b.mutable for b in active[stmt.target.name]):
                    self._violate(facts, "cannot assign through immutable reference", stmt.span)
            self._check_expr(stmt.value, active, facts)
            self._store_borrows(stmt.target, stmt.value, params, active, records, facts, whole=True)
            return
        if isinstance(stmt, (FieldAssignStmt, IndexAssignStmt)):
            if isinstance(stmt, IndexAssignStmt):
                self._check_expr(stmt.target.index, active, facts)
                base = stmt.target.collection
            else:
                base = stmt.target.target
            owner, path = self._place(stmt.target)
            if owner:
                self._check_direct_place(owner, path, active, stmt.span, facts, "write")
            self._check_expr(stmt.value, active, facts)
            self._store_borrows(base, stmt.value, params, active, records, facts)
            return
        if isinstance(stmt, ReturnStmt):
            if stmt.value is not None:
                self._check_return_escape(stmt.value, active, params, return_name, facts)
                self._check_expr(stmt.value, active, facts)
            return
        if isinstance(stmt, ExprStmt):
            self._check_expr(stmt.expression, active, facts)
            self._check_call_stmt_effects(stmt.expression, active, facts)
            return
        if isinstance(stmt, CallExpr):
            self._check_expr(stmt, active, facts)
            self._check_call_stmt_effects(stmt, active, facts)
            return
        if not isinstance(stmt, DoWhileStmt):
            for cond_expr in self._stmt_header_exprs(stmt):
                self._check_expr(cond_expr, active, facts)
        if isinstance(stmt, (WhileStmt, DoWhileStmt, ForStmt)):
            live = live_out | (self._names(stmt) & active.keys())
            exits = [] if isinstance(stmt, DoWhileStmt) else [
                {key: list(entries) for key, entries in active.items()}
            ]
            # Each break bypasses later assignments and never feeds the next
            # iteration. A continue reaches the condition and the back edge.
            while True:
                branch = {key:list(entries) for key,entries in active.items()}
                back = []
                self._loop_loans.append((exits, back))
                try:
                    self._block(stmt.body, branch, records, facts, fn_name, return_name, params, live)
                finally:
                    self._loop_loans.pop()
                if block_falls_through(stmt.body):
                    back.append(branch)
                if not back:
                    break
                post = {key: list(entries) for key, entries in active.items()}
                self._merge_loans(post, back, live)
                exits.append(post)
                if isinstance(stmt, (WhileStmt, DoWhileStmt)):
                    self._check_expr(stmt.condition, post, facts)
                changed = False
                for key in active.keys() & live:
                    for loan in post.get(key, ()):
                        if loan not in active[key]:
                            active[key].append(loan)
                            changed = True
                if not changed or facts.violations:
                    break
            self._merge_loans(active, exits, live_out)
            return
        if isinstance(stmt, TryCatchStmt):
            normal = {key:list(entries) for key,entries in active.items()}
            handler = {key:list(entries) for key,entries in active.items()}
            self._handlers.append(handler)
            try:
                self._block(stmt.try_block, normal, records, facts, fn_name, return_name, params,
                            live_out | self._names(stmt.catch_block))
            finally:
                self._handlers.pop()
            self._block(stmt.catch_block, handler, records, facts, fn_name, return_name, params, live_out)
            self._merge_loans(active, [branch for body, branch in (
                (stmt.try_block, normal), (stmt.catch_block, handler)
            ) if block_falls_through(body)], live_out)
            return
        if isinstance(stmt, SelectStmt):
            for case in stmt.cases:
                self._check_expr(case.operation, active, facts)
        exits = []
        for i, child in enumerate(self._child_blocks(stmt)):
            branch = (self._arm_loans(stmt, i, active, params) if isinstance(stmt, MatchStmt)
                      else {key: list(entries) for key, entries in active.items()})
            self._block(child, branch, records, facts, fn_name, return_name, params, live_out)
            if block_falls_through(child):
                exits.append(branch)
        if isinstance(stmt, IfStmt) and not stmt.else_block:
            exits.append(active)
        if exits and isinstance(stmt, (IfStmt, MatchStmt, SelectStmt)):
            self._merge_loans(active, exits, live_out)

    def _check_return_escape(self, expr, active, params, return_name, facts):
        if isinstance(expr, MatchExpr):
            for i, (_, _, branch) in enumerate(expr.arms):
                arm = self._arm_loans(expr, i, active, params)
                self._check_return_escape(branch, arm, params, return_name, facts)
            return
        if isinstance(expr, LambdaExpr):
            for _, borrow in self._captured_borrows(expr, active):
                self._violate(facts, f"cannot return closure capturing borrowed binding {borrow.owner}", expr.span)
            return
        if isinstance(expr, DerefExpr):
            for owner, _, _, local, span in self._extract_borrow_origins(expr, active, params):
                if local:
                    message = ("cannot return reference to temporary value" if owner.startswith("<temp")
                               else f"cannot return reference to local variable {owner}")
                    self._violate(facts, message, span)
            return
        if (isinstance(expr, CallExpr) and return_name not in {"Ref", "MutRef"}
                and not self._contains_reference(getattr(expr,"inferred_type",None))):
            return
        if isinstance(expr, (FieldExpr, IndexExpr)):
            inf = getattr(expr, "inferred_type", None)
            if inf is not None and not self._contains_reference(inf) and return_name not in {"Ref", "MutRef"}:
                return
        if isinstance(expr, BorrowExpr):
            owner = self._owner(expr.operand)
            if owner is None:
                self._violate(facts, "cannot return reference to temporary value", expr.span)
            elif owner not in params:
                self._violate(facts, f"cannot return reference to local variable {owner}", expr.span)
            return
        if isinstance(expr, NameExpr):
            if expr.name in active:
                for borrow in active[expr.name]:
                    if getattr(getattr(expr, "inferred_type", None), "name", None) == "Fn":
                        self._violate(facts, f"cannot return closure capturing borrowed binding {borrow.owner}", expr.span)
                    elif borrow.origin_local:
                        msg = (
                            "cannot return reference to temporary value"
                            if borrow.owner.startswith("<temp")
                            else f"cannot return reference to local variable {borrow.owner}"
                        )
                        self._violate(facts, msg, expr.span)
            return
        for child in self._direct_expr_children(expr):
            self._check_return_escape(child, active, params, return_name, facts)

    def _stmt_header_exprs(self, stmt):
        if isinstance(stmt, (IfStmt, WhileStmt, DoWhileStmt)):
            return [stmt.condition]
        if isinstance(stmt, ForStmt):
            return [stmt.iterable]
        if isinstance(stmt, MatchStmt):
            return [stmt.subject]
        return []

    def _check_call_stmt_effects(self, expr, active, facts):
        if isinstance(expr, CallExpr) and isinstance(expr.callee, NameExpr) and expr.callee.name == "send" and len(expr.arguments) >= 2:
            if isinstance(expr.arguments[1], NameExpr):
                self._check_direct_owner(expr.arguments[1].name, active, expr.arguments[1].span, facts, "move")
            elif isinstance(expr.arguments[1], FieldExpr):
                owner, path = self._place(expr.arguments[1], active)
                self._check_direct_place(owner, path, active, expr.arguments[1].span, facts, "move")

    def _iter_active(self, active):
        for entries in active.values():
            yield from entries

    def _check_conflict(self, owner, path, mutable, span, active, facts):
        for old in self._iter_active(active):
            if old.owner == owner and _paths_overlap(old.path, path) and (mutable or old.mutable):
                self._violate(facts, "cannot borrow already borrowed binding " + owner, span)

    def _new_borrow(self, ref, owner, path, mutable, origin_local, span, active, records, facts):
        self._check_conflict(owner, path, mutable, span, active, facts)
        active.setdefault(ref, []).append(_Borrow(ref, owner, mutable, origin_local, span, path))
        records.append((ref, owner, mutable))

    def _check_direct_place(self, owner, path, active, span, facts, action):
        for old in self._iter_active(active):
            if old.owner == owner and _paths_overlap(old.path, path):
                self._violate(facts, f"cannot {action} borrowed binding {owner}", span)

    def _check_direct_owner(self, owner, active, span, facts, action):
        self._check_direct_place(owner, (), active, span, facts, action)

    def _check_expr(self, expr, active, facts, allow_borrow=False):
        if isinstance(expr, AsyncExpr):
            self._check_thread_captures(expr, active, facts, "async")
        if isinstance(expr, NameExpr):
            for old in self._iter_active(active):
                if old.owner == expr.name and old.mutable:
                    self._violate(facts, f"cannot read borrowed binding {expr.name}", expr.span)
            return
        if isinstance(expr, BorrowExpr):
            if not allow_borrow:
                self._check_expr(expr.operand, active, facts)
            return
        if isinstance(expr, DerefExpr):
            self._check_expr(expr.operand, active, facts)
            return
        if isinstance(expr, (ArrayLiteral, TupleLiteral, MapLiteral, RecordLiteral)):
            # Members coexist. Alternative branches inside one member do not.
            combined = {key:list(entries) for key,entries in active.items()}
            for value in self._direct_expr_children(expr):
                self._check_expr(value,combined,facts,allow_borrow=True)
                self._register_derived_borrows("#member",value,set(),combined,[],facts)
            return
        if isinstance(expr, FieldExpr):
            if (isinstance(expr.target, NameExpr) and expr.target.name in active
                    and self._resolve_type_name(expr.target.inferred_type) in {"Ref", "MutRef"}):
                self._check_expr(expr.target, active, facts)
                return
            owner, path = self._place(expr, active)
            if owner:
                for old in self._iter_active(active):
                    if old.owner == owner and old.mutable and _paths_overlap(old.path, path):
                        self._violate(facts, f"cannot read borrowed binding {owner}", expr.span)
                        break
                return
            self._check_expr(expr.target, active, facts)
            return
        if isinstance(expr, CallExpr):
            if not isinstance(expr.callee, (NameExpr, FieldExpr)):
                self._check_expr(expr.callee, active, facts)
            temp_active = {k: list(v) for k, v in active.items()}
            temp_records: list[tuple[str, str, bool]] = []
            for idx, arg in enumerate(expr.arguments):
                origins = self._extract_borrow_origins(arg, active, set())
                if origins or self._contains_reference(getattr(arg,"inferred_type",None)):
                    if getattr(expr, "async_call", False):
                        self._violate(facts, "cannot pass borrowed value to async call", arg.span)
                        return
                    if idx == 1 and isinstance(expr.callee, NameExpr) and expr.callee.name == "send":
                        self._violate(facts, "cannot send borrowed value", arg.span)
                        return
                if origins:
                    self._check_expr(arg, temp_active, facts, allow_borrow=True)
                    # Passing a named mutable reference reborrows it for
                    # this call. Other arguments still see the temporary.
                    if isinstance(arg, NameExpr) and self._resolve_type_name(getattr(arg, "inferred_type", None)) == "MutRef":
                        temp_active.pop(arg.name, None)
                    for owner, path, is_mut, _, span in origins:
                        if owner:
                            self._new_borrow(f"__call_{idx}", owner, path, is_mut, True, span, temp_active, temp_records, facts)
                else:
                    self._check_expr(arg, temp_active, facts)
            self._check_call_stmt_effects(expr, temp_active, facts)
            return
        if isinstance(expr, IfExpr):
            self._check_expr(expr.condition, active, facts)
            self._check_expr(expr.then_expr, active, facts, allow_borrow=allow_borrow)
            self._check_expr(expr.else_expr, active, facts, allow_borrow=allow_borrow)
            return
        if isinstance(expr, MatchExpr):
            self._check_expr(expr.subject, active, facts)
            for i, (_, _, branch) in enumerate(expr.arms):
                self._check_expr(branch, self._arm_loans(expr, i, active, set()), facts, allow_borrow=allow_borrow)
            return
        for child in self._direct_expr_children(expr):
            self._check_expr(child, active, facts)

    def _direct_expr_children(self, expr):
        if not is_dataclass(expr):
            return []
        out = []
        for item in fields(expr):
            if item.name in {"span", "inferred_type", "name"}:
                continue
            val = getattr(expr, item.name)
            if isinstance(val, (list, tuple)):
                for entry in val:
                    if is_dataclass(entry):
                        out.append(entry)
                    elif isinstance(entry, (list, tuple)):
                        out.extend(x for x in entry if is_dataclass(x))
            elif is_dataclass(val):
                out.append(val)
        return out

    def _place(self, expr, active=None) -> tuple[str | None, tuple[str, ...]]:
        if isinstance(expr, NameExpr):
            if (active and expr.name in active and len(active[expr.name]) == 1
                    and self._resolve_type_name(expr.inferred_type) in {"Ref", "MutRef"}):
                b = active[expr.name][0]
                if not b.owner.startswith("<temp"):
                    return b.owner, b.path
            return expr.name, ()
        if isinstance(expr, FieldExpr):
            root, p = self._place(expr.target, active)
            if root is None:
                return None, ()
            return root, p + (expr.field_name,)
        if isinstance(expr, IndexExpr):
            root, p = self._place(expr.collection, active)
            if root is None:
                return None, ()
            return root, p + ("*",)
        if isinstance(expr, (DerefExpr, BorrowExpr)):
            return self._place(expr.operand, active)
        return None, ()

    def _owner(self, expr):
        return self._place(expr)[0]

    def _violate(self, facts, message, span):
        facts.violations.append(LanFlowError(message, span))

    def _names(self, node):
        return {x.name for x in self._walk(node) if isinstance(x, NameExpr)}

    def _walk(self, node):
        yield node
        if isinstance(node, (tuple, list)):
            for item in node:
                yield from self._walk(item)
            return
        if is_dataclass(node):
            for item in fields(node):
                if item.name in {"span", "inferred_type", "name"}:
                    continue
                value = getattr(node, item.name)
                if isinstance(value, (list, tuple)) or is_dataclass(value):
                    yield from self._walk(value)

    def _expr_children(self, expr):
        return [x for x in self._walk(expr) if x is not expr and not isinstance(x, (NameExpr, BorrowExpr))]

    def _child_blocks(self, stmt):
        result = []
        if isinstance(stmt, IfStmt):
            result.append(stmt.then_block)
            if stmt.else_block: result.append(stmt.else_block)
        elif isinstance(stmt, (WhileStmt, DoWhileStmt, ForStmt, SpawnStmt)):
            result.append(stmt.body)
        elif isinstance(stmt, MatchStmt):
            result.extend(body for _, _, body in stmt.arms)
        elif isinstance(stmt, DeferStmt): result.append(stmt.body)
        elif isinstance(stmt, TryCatchStmt): result.extend([stmt.try_block, stmt.catch_block])
        elif isinstance(stmt, SelectStmt):
            result.extend(case.body for case in stmt.cases)
            if stmt.default_block: result.append(stmt.default_block)
        return result
