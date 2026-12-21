from dataclasses import dataclass, fields, is_dataclass

from .ast import (
    ArrayLiteral, AssignStmt, BinaryExpr, Block, BoolLiteral, BreakStmt, CallExpr,
    AsyncExpr, AwaitExpr, CastExpr, CharLiteral, DeferStmt, EnumDecl, FieldAssignStmt, FieldExpr, FloatLiteral, IfExpr, ImplDecl, IndexAssignStmt, IndexExpr, InterfaceDecl, LambdaExpr, MatchExpr, SelectStmt,
    ContinueStmt, DoWhileStmt, Expr, ExprStmt, ForStmt, FunctionDecl, IfStmt, IntLiteral,
    LetStmt, MapLiteral, MatchStmt, NameExpr, PipelineDecl, Program, RangeExpr, RecordDecl, RecordLiteral, ReturnStmt, SpawnStmt, StageDecl, StringLiteral, TupleLiteral,
    TryCatchStmt, TryExpr, TypeName,
    UnaryExpr, WhileStmt, ComptimeExpr, ExternDecl, SelectStmt as _SelectStmt,
    BorrowExpr, DerefExpr, DerefAssignStmt, block_falls_through,
)
from .errors import LanFlowError, enrich_error
from .c_abi import integer_record
from .numeric import UINT_BITS
from .token import Span


@dataclass(frozen=True)
class ExhaustivenessReport:
    exhaustive: bool
    missing: list[str]
    duplicate: list[str]


class PatternChecker:
    def check(self, arms, bindings, enum_decl, span=None):
        names = [v.name for v in enum_decl.variants]
        seen = set(); duplicate = []; wildcard = False
        for i, arm in enumerate(arms):
            enum_name, variant, _ = arm
            if variant == "_" or enum_name == "_":
                if wildcard: duplicate.append("_")
                wildcard = True
                continue
            if variant not in names:
                raise LanFlowError(f"unknown enum variant {variant}", span)
            if variant in seen or wildcard: duplicate.append(variant)
            seen.add(variant)
            payload = next(v for v in enum_decl.variants if v.name == variant).payload_types
            b = bindings[i] if i < len(bindings) else []
            if len(b) != len(payload):
                raise LanFlowError(f"pattern {variant} expects {len(payload)} bindings, got {len(b)}", span)
        missing = [] if wildcard else [n for n in names if n not in seen]
        if missing: raise LanFlowError("non-exhaustive match, missing: " + ", ".join(missing), span)
        if duplicate: raise LanFlowError("duplicate or unreachable match arm: " + ", ".join(duplicate), span)
        return ExhaustivenessReport(True, missing, duplicate)


@dataclass(frozen=True)
class Type:
    name: str
    args: tuple["Type", ...] = ()

    def __str__(self) -> str:
        return self.name if not self.args else f"{self.name}<" + ", ".join(map(str, self.args)) + ">"


INT = Type("Int32")
UINT_TYPES = {Type(name) for name in UINT_BITS}
FLOAT = Type("Float64")
BOOL = Type("Bool")
TEXT = Type("Text")
BYTES = Type("Bytes")
CHAR = Type("Char")
UNIT = Type("Unit")
ANY = Type("Any")
PY_VALUE = Type("PyValue")
CANCEL_TOKEN = Type("CancelToken")

FFI_TYPES = {INT, FLOAT, BOOL, CHAR, TEXT, BYTES, UNIT, PY_VALUE} | UINT_TYPES
COMPTIME_RESULT_TYPES = {INT, FLOAT, BOOL, CHAR, TEXT} | UINT_TYPES
COMPTIME_IMPURE_BUILTINS = {
    "now_ms", "sleep_ms", "env_get", "tcp_listen", "tcp_listener_port", "tcp_accept",
    "tcp_connect", "tcp_read", "tcp_write", "tcp_read_bytes", "tcp_write_bytes", "tcp_close",
    "print", "channel", "send", "recv", "recv_cancel", "select", "close", "mutex", "lock", "unlock",
    "mutex_get", "mutex_set", "atomic", "atomic_load", "atomic_store", "atomic_add",
    "cancel_token", "cancel", "is_cancelled", "file_cap", "read_file", "write_file", "program_args",
}
COMPTIME_TIMEOUT_SECONDS = 5


def convert_type(type_name: TypeName) -> Type:
    return Type(type_name.name, tuple(convert_type(arg) for arg in type_name.args))


@dataclass
class Symbol:
    type: Type
    mutable: bool
    moved: bool = False
    moved_fields: frozenset[str] = frozenset()


@dataclass
class FunctionType:
    params: tuple[Type, ...]
    result: Type


class TypeChecker:
    def __init__(self, program: Program, strict_effects: bool = False):
        self.program = program
        self.functions: dict[str, FunctionDecl] = {fn.name: fn for fn in program.functions}
        self.py_imports = {d.alias: d for d in getattr(program, "py_imports", [])}
        self.externs: dict[str, ExternDecl] = {ext.name: ext for ext in getattr(program, "externs", [])}
        for ext_name, ext in self.externs.items():
            self.functions.setdefault(ext_name, ext)
        self.records: dict[str, RecordDecl] = {record.name: record for record in program.records}
        self.enums: dict[str, EnumDecl] = {enum.name: enum for enum in program.enums}
        self.aliases: dict[str, TypeName] = {alias.name: alias.target for alias in program.type_aliases}
        self.interfaces: dict[str, InterfaceDecl] = {interface.name: interface for interface in program.interfaces}
        self.impls: list[ImplDecl] = program.impls
        self.stages: dict[str, StageDecl] = {stage.name: stage for stage in program.stages}
        self.pipelines: dict[str, PipelineDecl] = {pipeline.name: pipeline for pipeline in program.pipelines}
        self.methods: dict[tuple[str, str], FunctionDecl] = {
            (impl.target_type.name, method.name): method
            for impl in program.impls for method in impl.methods
        }
        self.errors: list[LanFlowError] = []
        self.current_return = UNIT
        self.current_effects: set[str] | None = None
        self.loop_depth = 0
        self._loop_moves = []
        self._move_handlers = []

        self.strict_effects = strict_effects
        self.declarations: list[tuple[str, FunctionDecl | StageDecl]] = [
            *((fn.name, fn) for fn in program.functions),
            *((f"{impl.target_type.name}.{m.name}", m) for impl in self.impls for m in impl.methods),
            *((stage.name, stage) for stage in program.stages),
        ]
        self.inferred_effects: dict[int, set[str]] = {}
        self._calls: list[tuple[int, int, Span, set[str] | None]] = []
        self.effect_violations: set[int] = set()
        self._owner = 0
        self.borrow_facts = None

    def check(self) -> None:
        errors = self.collect_errors()
        if errors:
            raise errors[0]

    def collect_errors(self) -> list[LanFlowError]:
        from .borrowck import Borrowck

        try:
            self.check_types()
            self._fold_comptime()
        except LanFlowError as error:
            if error not in self.errors:
                self.errors.append(error)
        self.borrow_facts = Borrowck().check(self.program)
        self.errors.extend(self.borrow_facts.violations)
        return list(map(enrich_error, self.errors))

    def check_types(self) -> None:
        """Resolve call targets while checking each body, then close the effect graph."""
        self.errors.clear()
        self._calls.clear()
        self.effect_violations.clear()
        self.inferred_effects = {id(node): set() for _, node in self.declarations}
        for alias in self.py_imports:
            if alias in self.functions:
                self.errors.append(LanFlowError(f"Python import alias {alias} conflicts with function name"))
        if len(self.py_imports) != len(getattr(self.program, "py_imports", [])):
            self.errors.append(LanFlowError("duplicate Python import alias"))
        if "main" not in self.functions:
            self.errors.append(LanFlowError("program must define fn main()"))
        if len({fn.name for fn in self.program.functions}) != len(self.program.functions):
            self.errors.append(LanFlowError("duplicate function declaration"))
        if len(self.records) != len(self.program.records):
            self.errors.append(LanFlowError("duplicate record declaration"))
        if len(self.enums) != len(self.program.enums):
            self.errors.append(LanFlowError("duplicate enum declaration"))
        if len(self.aliases) != len(self.program.type_aliases):
            self.errors.append(LanFlowError("duplicate type alias"))
        if len(self.interfaces) != len(self.program.interfaces):
            self.errors.append(LanFlowError("duplicate interface declaration"))
        if len(self.methods) != sum(len(impl.methods) for impl in self.impls):
            self.errors.append(LanFlowError("duplicate method implementation"))
        if len(self.stages) != len(self.program.stages):
            self.errors.append(LanFlowError("duplicate stage declaration"))
        if len(self.pipelines) != len(self.program.pipelines):
            self.errors.append(LanFlowError("duplicate pipeline declaration"))
        for stage in self.program.stages:
            if stage.capacity <= 0:
                self.errors.append(LanFlowError(f"stage {stage.name} capacity must be positive", stage.span))
        for pipeline in self.program.pipelines:
            graph: dict[str, list[str]] = {}
            seen_edges: set[tuple[str, str]] = set()
            for source, target, feedback in pipeline.edges:
                if source not in self.stages or target not in self.stages:
                    self.errors.append(LanFlowError(f"pipeline edge {source} -> {target} references unknown stage", pipeline.span))
                    continue
                if (source, target) in seen_edges:
                    self.errors.append(LanFlowError(f"pipeline {pipeline.name} repeats edge {source} -> {target}", pipeline.span))
                    continue
                seen_edges.add((source, target))
                if not feedback:
                    graph.setdefault(source, []).append(target)
            colors: dict[str, int] = {}

            def visit(stage_name: str) -> bool:
                color = colors.get(stage_name, 0)
                if color == 1:
                    return True
                if color == 2:
                    return False
                colors[stage_name] = 1
                if any(visit(target) for target in graph.get(stage_name, [])):
                    return True
                colors[stage_name] = 2
                return False

            if any(visit(stage_name) for stage_name in graph):
                self.errors.append(LanFlowError(f"pipeline {pipeline.name} contains a cycle; declare feedback before enabling it", pipeline.span))
        for impl in self.impls:
            if impl.interface_name is None:
                continue
            interface = self.interfaces.get(impl.interface_name)
            if interface is None:
                self.errors.append(LanFlowError(f"unknown interface {impl.interface_name}", impl.span))
                continue
            actual = {method.name: method for method in impl.methods}
            expected = {method.name: method for method in interface.methods}
            missing = sorted(set(expected) - set(actual))
            extra = sorted(set(actual) - set(expected))
            if missing:
                self.errors.append(LanFlowError(f"impl {impl.interface_name} for {impl.target_type.name} misses {missing}", impl.span))
            if extra:
                self.errors.append(LanFlowError(f"impl has methods not in {impl.interface_name}: {extra}", impl.span))
            for name in set(expected) & set(actual):
                expected_method = expected[name]
                actual_method = actual[name]
                if expected_method.is_async != actual_method.is_async:
                    self.errors.append(LanFlowError(f"method async mismatch for {name}", actual_method.span))
                if len(expected_method.params) != len(actual_method.params):
                    self.errors.append(LanFlowError(f"method signature mismatch for {name}", actual_method.span))
                    continue
                for expected_param, actual_param in zip(expected_method.params, actual_method.params):
                    if self._convert_type(expected_param.type_name) != self._convert_type(actual_param.type_name):
                        self.errors.append(LanFlowError(f"method parameter mismatch for {name}", actual_method.span))
                if self._convert_type(expected_method.return_type) != self._convert_type(actual_method.return_type):
                    self.errors.append(LanFlowError(f"method return type mismatch for {name}", actual_method.span))
        for record in self.program.records:
            names = [field.name for field in record.fields]
            if len(names) != len(set(names)):
                self.errors.append(LanFlowError(f"duplicate field in record {record.name}", record.span))
        for enum in self.program.enums:
            variants = [variant.name for variant in enum.variants]
            if len(variants) != len(set(variants)):
                self.errors.append(LanFlowError(f"duplicate variant in enum {enum.name}", enum.span))
        self._check_externs()
        for fn in self.program.functions:
            for parameter, interface in fn.constraints:
                if parameter not in fn.type_params:
                    self.errors.append(LanFlowError(f"constraint uses unknown generic parameter {parameter}", fn.span))
                if interface not in self.interfaces:
                    self.errors.append(LanFlowError(f"constraint uses unknown interface {interface}", fn.span))
        # Body errors historically precede pending declaration diagnostics.
        pending, self.errors = self.errors, []
        for _, node in self.declarations:
            self._owner = id(node)
            try:
                self._check_body(node)
            except LanFlowError as error:
                self.errors.append(error)
        self._resolve_effects()
        self.errors.extend(pending)
        if self.errors:
            raise self.errors[0]

    def _check_externs(self) -> None:
        externs = getattr(self.program, "externs", [])
        if len(self.externs) != len(externs):
            self.errors.append(LanFlowError("duplicate extern declaration"))
        fn_names = {fn.name for fn in self.program.functions}
        for ext in externs:
            if ext.name in fn_names:
                self.errors.append(LanFlowError(f"extern {ext.name} conflicts with a LanFlow function", ext.span))
            for param in ext.params:
                ptype = self._convert_type(param.type_name)
                if ptype == UNIT or (ptype not in FFI_TYPES and not integer_record(self.records.get(ptype.name))):
                    self.errors.append(LanFlowError(f"extern {ext.name} parameter {param.name} has non-FFI type {ptype}", ext.span))
            rtype = self._convert_type(ext.return_type)
            if rtype not in FFI_TYPES and not integer_record(self.records.get(rtype.name)):
                self.errors.append(LanFlowError(f"extern {ext.name} returns non-FFI type {rtype}", ext.span))

    def _comptime_impure_reason(self, node, visiting: set[str]) -> str | None:
        if isinstance(node, (SpawnStmt, _SelectStmt, AsyncExpr, AwaitExpr)):
            return f"{type(node).__name__} is not allowed at compile time"
        if isinstance(node, NameExpr) and node.name in getattr(self, "py_imports", {}):
            return f"python import {node.name} cannot run at compile time"
        if isinstance(node, CallExpr):
            if isinstance(node.callee, NameExpr):
                name = node.callee.name
                if name in COMPTIME_IMPURE_BUILTINS or name in {"py_int", "py_float", "py_bool", "py_text", "py_len", "py_from"}:
                    return f"builtin {name} has side effects"
                if name in self.externs:
                    return f"extern function {name} cannot run at compile time"
                fn = self.functions.get(name)
                if isinstance(fn, FunctionDecl) and name not in visiting:
                    reason = self._comptime_impure_reason(fn.body, visiting | {name})
                    if reason:
                        return f"{name}: {reason}"
            elif isinstance(node.callee, FieldExpr):
                for (_, mname), method in self.methods.items():
                    key = f"method:{mname}"
                    if mname == node.callee.field_name and key not in visiting:
                        reason = self._comptime_impure_reason(method.body, visiting | {key})
                        if reason:
                            return f"{mname}: {reason}"
        if isinstance(node, (list, tuple)):
            for item in node:
                reason = self._comptime_impure_reason(item, visiting)
                if reason:
                    return reason
            return None
        if is_dataclass(node) and not isinstance(node, Type):
            for item in fields(node):
                if item.name in {"span", "inferred_type"}:
                    continue
                reason = self._comptime_impure_reason(getattr(node, item.name), visiting)
                if reason:
                    return reason
        return None

    def _fold_comptime(self) -> None:
        targets: list[ComptimeExpr] = []

        def collect(node) -> None:
            if isinstance(node, (list, tuple)):
                for item in node:
                    collect(item)
            elif is_dataclass(node) and not isinstance(node, Type):
                for item in fields(node):
                    if item.name not in {"span", "inferred_type"}:
                        collect(getattr(node, item.name))
            if isinstance(node, ComptimeExpr):
                targets.append(node)

        collect(self.program.functions)
        collect([m for impl in self.impls for m in impl.methods])
        collect(self.program.stages)
        if not targets:
            return
        import threading
        from .interpreter import Environment, Interpreter

        interpreter = Interpreter(self.program)
        replacements: dict[int, Expr] = {}
        for node in targets:
            box: dict[str, object] = {}

            def evaluate(target=node) -> None:
                try:
                    box["value"] = interpreter._expr(target.operand, Environment())
                except BaseException as error:  # noqa: BLE001 - surfaced as a compile error below
                    box["error"] = error

            worker = threading.Thread(target=evaluate, daemon=True)
            worker.start()
            worker.join(COMPTIME_TIMEOUT_SECONDS)
            if worker.is_alive():
                raise LanFlowError(f"comptime evaluation exceeded {COMPTIME_TIMEOUT_SECONDS}s", node.span)
            if "error" in box:
                raise LanFlowError(f"comptime evaluation failed: {box['error']}", node.span)
            replacements[id(node)] = self._comptime_literal(node, box["value"])

        def rewrite(node):
            if isinstance(node, list):
                for index, item in enumerate(node):
                    if id(item) in replacements:
                        node[index] = replacements[id(item)]
                    else:
                        rewrite(item)
            elif isinstance(node, tuple):
                for item in node:
                    rewrite(item)
            elif is_dataclass(node) and not isinstance(node, Type):
                for item in fields(node):
                    if item.name in {"span", "inferred_type"}:
                        continue
                    value = getattr(node, item.name)
                    if id(value) in replacements:
                        setattr(node, item.name, replacements[id(value)])
                    elif isinstance(value, tuple) and any(id(v) in replacements for v in value):
                        setattr(node, item.name, tuple(replacements.get(id(v), v) for v in value))
                        for v in value:
                            rewrite(v)
                    else:
                        rewrite(value)

        rewrite(self.program.functions)
        rewrite([m for impl in self.impls for m in impl.methods])
        rewrite(self.program.stages)

    @staticmethod
    def _comptime_literal(node: ComptimeExpr, value) -> Expr:
        result_type = node.inferred_type
        if result_type == BOOL:
            literal: Expr = BoolLiteral(node.span, bool(value))
        elif result_type == INT or result_type in UINT_TYPES:
            literal = IntLiteral(node.span, int(value))
        elif result_type == FLOAT:
            literal = FloatLiteral(node.span, float(value))
        elif result_type == TEXT:
            literal = StringLiteral(node.span, str(value))
        elif result_type == CHAR:
            literal = CharLiteral(node.span, str(value))
        else:
            raise LanFlowError(f"comptime cannot materialize value of type {result_type}", node.span)
        literal.inferred_type = result_type
        return literal

    def _check_body(self, node: FunctionDecl | StageDecl) -> None:
        self.loop_depth = 0
        self.current_return = UNIT if isinstance(node, StageDecl) else self._convert_type(node.return_type)
        self.current_effects = None
        if self.strict_effects or node.effects_declared or node.effects:
            self.current_effects = set(node.effects)
            if isinstance(node, FunctionDecl) and node.is_async:
                self.current_effects.add("concurrency")
        env = {p.name: Symbol(self._convert_type(p.type_name), mutable=False) for p in node.params}
        env.update({alias: Symbol(PY_VALUE, mutable=False) for alias in self.py_imports})
        self._block(node.body, env)

    def _block(self, block: Block, env: dict[str, Symbol]) -> None:
        for statement in block.statements:
            self._statement(statement, env)
            if self._move_handlers:
                # A later store cannot undo the state observed on an
                # exceptional edge taken before that store.
                handler = self._move_handlers[-1]
                self._merge_moved(handler, [handler, env])

    @staticmethod
    def _clone_env(env: dict[str, Symbol]) -> dict[str, Symbol]:
        return {
            name: Symbol(symbol.type, symbol.mutable, symbol.moved, symbol.moved_fields)
            for name, symbol in env.items()
        }

    @staticmethod
    def _field_place(expr, env):
        """Only dotted record paths have statically distinct subfields."""
        fields = []
        while isinstance(expr, FieldExpr):
            fields.append(expr.field_name)
            expr = expr.target
        if isinstance(expr, NameExpr) and expr.name in env:
            return expr.name, ".".join(reversed(fields))
        return None, ""

    def _check_field_move(self, expr, env, *, restore=False):
        owner, path = self._field_place(expr, env)
        if owner is None:
            return
        symbol = env[owner]
        for old in sorted(symbol.moved_fields):
            if path.startswith(old + ".") or (path == old and not restore):
                raise LanFlowError(f"use of moved field {owner}.{old}", expr.span)
        if restore:
            # Replacing a parent restores the entire subtree, not its siblings.
            symbol.moved_fields = frozenset(old for old in symbol.moved_fields
                                            if old != path and not old.startswith(path + "."))
        elif any(old.startswith(path + ".") for old in symbol.moved_fields):
            raise LanFlowError(f"use of partially moved binding {owner}.{path}", expr.span)

    @staticmethod
    def _merge_moved(env: dict[str, Symbol], branch_envs: list[dict[str, Symbol]]) -> None:
        for name, symbol in env.items():
            symbol.moved = any(branch.get(name, symbol).moved for branch in branch_envs)
            symbol.moved_fields = frozenset().union(*(branch.get(name, symbol).moved_fields for branch in branch_envs))

    @staticmethod
    def _refine_expr_type(expression: Expr, expected: Type) -> None:
        current = expression.inferred_type
        if current is None or expected == ANY:
            if current is None:
                expression.inferred_type = expected
            return
        if current == ANY:
            expression.inferred_type = expected
        elif current.name == expected.name and len(current.args) == len(expected.args):
            refined_args = tuple(
                exp_arg if cur_arg == ANY else cur_arg
                for cur_arg, exp_arg in zip(current.args, expected.args)
            )
            expression.inferred_type = Type(current.name, refined_args)
        if isinstance(expression, LambdaExpr):
            # A lambda may have been checked before its target type was known.
            # Recheck it here so omitted annotations receive the expected Fn
            # signature and its body gets the corresponding return type.
            return
        if isinstance(expression, IfExpr):
            TypeChecker._refine_expr_type(expression.then_expr, expected)
            TypeChecker._refine_expr_type(expression.else_expr, expected)
        elif isinstance(expression, MatchExpr):
            for _, _, branch in expression.arms:
                TypeChecker._refine_expr_type(branch, expected)

    def _move_loop(self, stmt, env, item=None):
        # A move either generates a missing path or a store kills it. The
        # second traversal checks uses on all back edges. Locals start fresh.
        entry = self._clone_env(env)
        exits = [] if isinstance(stmt, DoWhileStmt) else [entry]
        head = self._clone_env(entry)
        self.loop_depth += 1
        try:
            for _ in range(2):
                current = self._clone_env(head)
                if item is not None:
                    current[stmt.name] = Symbol(item, mutable=False)
                back = []
                self._loop_moves.append((exits, back))
                try:
                    self._block(stmt.body, current)
                finally:
                    self._loop_moves.pop()
                if block_falls_through(stmt.body):
                    back.append(current)
                if isinstance(stmt, DoWhileStmt):
                    condition_env = self._clone_env(current)
                    if back:
                        self._merge_moved(condition_env, back)
                    self._require_same(BOOL, self._expr(stmt.condition, condition_env), stmt.condition.span)
                if not back:
                    break
                exits.extend(back)
                before = self._clone_env(head)
                self._merge_moved(head, [entry, *back])
                if head == before:
                    break
                if isinstance(stmt, WhileStmt):
                    self._require_same(BOOL, self._expr(stmt.condition, head), stmt.condition.span)
        finally:
            self.loop_depth -= 1
        if exits:
            self._merge_moved(env, exits)

    def _statement(self, statement, env: dict[str, Symbol]) -> None:
        if isinstance(statement, LetStmt):
            declared = self._convert_type(statement.type_name) if statement.type_name else None
            if declared is not None and isinstance(statement.initializer, LambdaExpr):
                value_type = self._check_lambda(statement.initializer, env, declared)
            else:
                value_type = self._expr(statement.initializer, env, declared)
            declared = declared or value_type
            if declared in UINT_TYPES and value_type == INT:
                statement.initializer = self._checked_unsigned(statement.initializer, declared)
                value_type = declared
            self._require_same(declared, value_type, statement.span)
            self._refine_expr_type(statement.initializer, declared)
            if statement.name in env:
                raise LanFlowError(f"duplicate binding {statement.name}", statement.span)
            env[statement.name] = Symbol(declared, statement.mutable)
        elif isinstance(statement, AssignStmt):
            symbol = self._symbol(statement.name, env, statement.span)
            if not symbol.mutable:
                raise LanFlowError(f"cannot assign to immutable binding {statement.name}", statement.span)
            self._require_same(symbol.type, self._expr(statement.value, env, symbol.type), statement.span)
            self._refine_expr_type(statement.value, symbol.type)
            symbol.moved = False
            symbol.moved_fields = frozenset()
        elif isinstance(statement, DerefAssignStmt):
            target_type = self._expr(statement.target, env)
            if target_type.name != "MutRef" or len(target_type.args) != 1:
                if target_type.name == "Ref":
                    raise LanFlowError("cannot assign through immutable reference", statement.span)
                raise LanFlowError("assignment target must be a mutable reference", statement.span)
            pointee = target_type.args[0]
            self._require_same(pointee, self._expr(statement.value, env, pointee), statement.span)
            self._refine_expr_type(statement.value, pointee)
        elif isinstance(statement, FieldAssignStmt):
            target_expr = statement.target.target
            target_type = self._expr(target_expr, env, projection=True)
            if target_type.name == "Ref":
                raise LanFlowError("cannot assign through immutable reference", statement.span)
            cur = target_expr
            via_mut_ref = target_type.name == "MutRef"
            while not via_mut_ref and isinstance(cur, (FieldExpr, IndexExpr)):
                cur_type = self._expr(cur, env, projection=True)
                if cur_type.name == "Ref":
                    raise LanFlowError("cannot assign through immutable reference", statement.span)
                if cur_type.name == "MutRef":
                    via_mut_ref = True
                    break
                cur = cur.target if isinstance(cur, FieldExpr) else cur.collection
            if not via_mut_ref:
                root_type = self._expr(cur, env, projection=True)
                if root_type.name == "Ref":
                    raise LanFlowError("cannot assign through immutable reference", statement.span)
                if isinstance(cur, DerefExpr):
                    reference_type = self._expr(cur.operand, env)
                    if reference_type.name == "Ref":
                        raise LanFlowError("cannot assign through immutable reference", statement.span)
                    if reference_type.name != "MutRef":
                        raise LanFlowError("field assignment target must be a mutable reference", statement.span)
                elif root_type.name != "MutRef":
                    if not isinstance(cur, NameExpr):
                        raise LanFlowError("field assignment target must be a record binding", statement.span)
                    symbol = self._symbol(cur.name, env, statement.span)
                    if not symbol.mutable:
                        raise LanFlowError(f"cannot assign to field of immutable binding {cur.name}", statement.span)
            field_type = self._expr(statement.target, env, projection=True)
            val_type = self._expr(statement.value, env, field_type)
            if field_type in UINT_TYPES and val_type == INT:
                statement.value = self._checked_unsigned(statement.value, field_type)
                val_type = field_type
            self._require_same(field_type, val_type, statement.span)
            self._refine_expr_type(statement.value, field_type)
            self._check_field_move(statement.target, env, restore=True)
        elif isinstance(statement, IndexAssignStmt):
            collection_type = self._expr(statement.target.collection, env)
            if collection_type == PY_VALUE:
                self._require_effect("ffi", statement.span)
                idx_t = self._expr(statement.target.index, env)
                if idx_t not in {INT, TEXT, PY_VALUE}:
                    raise LanFlowError("PyValue index must be Int32, Text, or PyValue", statement.target.index.span)
                statement.target.inferred_type = PY_VALUE
                val_t = self._expr(statement.value, env)
                if not self._is_py_marshalable(val_t):
                    raise LanFlowError(f"cannot marshal {val_t} to PyValue", statement.value.span)
                return
            if collection_type.name == "Ref":
                raise LanFlowError("cannot assign through immutable reference", statement.span)
            cur = statement.target.collection
            via_mut_ref = collection_type.name == "MutRef"
            while not via_mut_ref and isinstance(cur, (FieldExpr, IndexExpr)):
                cur_type = self._expr(cur, env)
                if cur_type.name == "Ref":
                    raise LanFlowError("cannot assign through immutable reference", statement.span)
                if cur_type.name == "MutRef":
                    via_mut_ref = True
                    break
                cur = cur.target if isinstance(cur, FieldExpr) else cur.collection
            if not via_mut_ref:
                root_type = self._expr(cur, env)
                if root_type.name == "Ref":
                    raise LanFlowError("cannot assign through immutable reference", statement.span)
                if isinstance(cur, DerefExpr) and (root_type.name in {"Array", "Map"} or cur is not statement.target.collection):
                    reference = cur.operand.inferred_type
                    if reference.name != "MutRef":
                        raise LanFlowError("cannot assign through immutable reference", statement.span)
                elif root_type.name != "MutRef":
                    if not isinstance(cur, NameExpr):
                        raise LanFlowError("index assignment target must be an array or map binding", statement.span)
                    symbol = self._symbol(cur.name, env, statement.span)
                    if not symbol.mutable:
                        raise LanFlowError(f"cannot assign through immutable binding {cur.name}", statement.span)
            element_type = self._expr(statement.target, env)
            val_type = self._expr(statement.value, env, element_type)
            if element_type in UINT_TYPES and val_type == INT:
                statement.value = self._checked_unsigned(statement.value, element_type)
                val_type = element_type
            self._require_same(element_type, val_type, statement.span)
            self._refine_expr_type(statement.value, element_type)
        elif isinstance(statement, ExprStmt):
            self._expr(statement.expression, env)
        elif isinstance(statement, ReturnStmt):
            actual = UNIT if statement.value is None else self._expr(statement.value, env, self.current_return)
            if self.current_return.name == "__AsyncInfer__":
                self.current_return = actual
            else:
                self._require_same(self.current_return, actual, statement.span)
            if statement.value is not None:
                self._refine_expr_type(statement.value, self.current_return)
        elif isinstance(statement, IfStmt):
            self._require_same(BOOL, self._expr(statement.condition, env), statement.condition.span)
            branch_envs = []
            then_env = self._clone_env(env)
            self._block(statement.then_block, then_env)
            if block_falls_through(statement.then_block):
                branch_envs.append(then_env)
            if statement.else_block:
                else_env = self._clone_env(env)
                self._block(statement.else_block, else_env)
                if block_falls_through(statement.else_block):
                    branch_envs.append(else_env)
            else:
                branch_envs.append(env)
            self._merge_moved(env, branch_envs)
        elif isinstance(statement, WhileStmt):
            self._require_same(BOOL, self._expr(statement.condition, env), statement.condition.span)
            self._move_loop(statement, env)
        elif isinstance(statement, DoWhileStmt):
            self._move_loop(statement, env)
        elif isinstance(statement, MatchStmt):
            subject_type = self._expr(statement.subject, env)
            enum = self.enums.get(subject_type.name)
            if enum is None:
                raise LanFlowError("match subject must have an enum type", statement.subject.span)
            pattern_enum = self._specialize_enum(enum, subject_type)
            PatternChecker().check(statement.arms, statement.arm_bindings, pattern_enum, statement.span)
            statement.binding_types = {}
            branch_envs = []
            for index, (enum_name, variant, body) in enumerate(statement.arms):
                if enum_name == "_" or variant == "_":
                    branch_env = self._clone_env(env)
                    self._block(body, branch_env)
                    if block_falls_through(body):
                        branch_envs.append(branch_env)
                    continue
                if enum_name and enum_name != enum.name:
                    raise LanFlowError(f"match arm uses {enum_name}, expected {enum.name}", statement.span)
                branch_env = self._clone_env(env)
                payload = next(v for v in pattern_enum.variants if v.name == variant).payload_types
                bindings = statement.arm_bindings[index] if index < len(statement.arm_bindings) else []
                for binding, payload_type in zip(bindings, payload):
                    if binding != "_":
                        if binding in branch_env:
                            raise LanFlowError(f"duplicate binding {binding}", statement.span)
                        branch_env[binding] = Symbol(self._convert_type(payload_type), mutable=False)
                        statement.binding_types[index, binding] = branch_env[binding].type
                self._block(body, branch_env)
                if block_falls_through(body):
                    branch_envs.append(branch_env)
            self._merge_moved(env, branch_envs)
        elif isinstance(statement, SelectStmt):
            self._require_effect("concurrency", statement.span)
            branch_envs = []
            for case in statement.cases:
                value_type = self._select_receive_type(case.operation, env)
                case_env = self._clone_env(env)
                if case.binding:
                    case_env[case.binding] = Symbol(value_type, mutable=False)
                self._block(case.body, case_env)
                if block_falls_through(case.body):
                    branch_envs.append(case_env)
            if statement.default_block:
                default_env = self._clone_env(env)
                self._block(statement.default_block, default_env)
                if block_falls_through(statement.default_block):
                    branch_envs.append(default_env)
            self._merge_moved(env, branch_envs)
        elif isinstance(statement, TryCatchStmt):
            try_env = self._clone_env(env)
            catch_env = self._clone_env(env)
            self._move_handlers.append(catch_env)
            try:
                self._block(statement.try_block, try_env)
            finally:
                self._move_handlers.pop()
            catch_env[statement.error_name] = Symbol(TEXT, mutable=False)
            self._block(statement.catch_block, catch_env)
            self._merge_moved(env, [branch for body, branch in (
                (statement.try_block, try_env), (statement.catch_block, catch_env)
            ) if block_falls_through(body)])
        elif isinstance(statement, DeferStmt):
            self._block(statement.body, dict(env))
        elif isinstance(statement, ForStmt):
            iterable = self._expr(statement.iterable, env)
            if iterable.name not in {"Array", "Range"} or len(iterable.args) != 1:
                raise LanFlowError("for-in expects Array<T> or Range<Int32>", statement.iterable.span)
            self._move_loop(statement, env, iterable.args[0])
        elif isinstance(statement, SpawnStmt):
            self._require_effect("concurrency", statement.span)
            captured: list[tuple[str, Type]] = []
            for name in sorted(self._spawn_captures(statement.body)):
                if name not in env:
                    continue
                symbol = self._symbol(name, env, statement.span)
                if symbol.mutable and symbol.type.name not in {"Channel", "Mutex", "Atomic", "CancelToken"}:
                    raise LanFlowError(
                        f"spawn cannot capture mutable {name}: use Channel, Mutex, Atomic, or CancelToken",
                        statement.span,
                    )
                captured.append((name, symbol.type))
            statement.captured_vars = captured
            self._block(statement.body, dict(env))
        elif isinstance(statement, (BreakStmt, ContinueStmt)):
            if self.loop_depth == 0:
                keyword = "break" if isinstance(statement, BreakStmt) else "continue"
                raise LanFlowError(f"{keyword} is only valid inside a loop", statement.span)
            exits, back = self._loop_moves[-1]
            (exits if isinstance(statement, BreakStmt) else back).append(self._clone_env(env))

    @staticmethod
    def _checked_unsigned(expr: Expr, target: Type) -> CastExpr:
        cast = CastExpr(expr.span, expr, TypeName(expr.span, target.name), checked=True)
        cast.inferred_type = target
        return cast

    def _expr(self, expression: Expr, env: dict[str, Symbol], expected: Type | None = None,
              *, projection: bool = False) -> Type:
        if (expected in UINT_TYPES and isinstance(expression, UnaryExpr)
                and expression.operator == "-" and isinstance(expression.operand, IntLiteral)):
            raise LanFlowError(f"integer literal out of range for {expected.name}", expression.span)
        if isinstance(expression, IntLiteral) and expected in UINT_TYPES:
            if not 0 <= expression.value < 1 << UINT_BITS[expected.name]:
                raise LanFlowError(f"integer literal out of range for {expected.name}", expression.span)
            result = expected
        elif (isinstance(expression, ArrayLiteral) and expected and expected.name == "Array"
              and len(expected.args) == 1 and expected.args[0] in UINT_TYPES):
            elem = expected.args[0]
            for item in expression.elements:
                self._require_same(elem, self._expr(item, env, elem), item.span)
            result = expected
        elif (isinstance(expression, MapLiteral) and expected and expected.name == "Map"
              and len(expected.args) == 2 and any(t in UINT_TYPES for t in expected.args)):
            for entry in expression.entries:
                for item, ty in zip(entry, expected.args):
                    self._require_same(ty, self._expr(item, env, ty), item.span)
            result = expected
        else:
            result = self._expr_inner(expression, env, projection=projection)
        expression.inferred_type = result
        return result

    def _expr_inner(self, expression: Expr, env: dict[str, Symbol], *, projection=False) -> Type:
        if isinstance(expression, IntLiteral):
            return INT
        if isinstance(expression, FloatLiteral):
            return FLOAT
        if isinstance(expression, StringLiteral):
            return TEXT
        if isinstance(expression, CharLiteral):
            return CHAR
        if isinstance(expression, BoolLiteral):
            return BOOL
        if isinstance(expression, ComptimeExpr):
            reason = self._comptime_impure_reason(expression.operand, set())
            if reason:
                raise LanFlowError(f"comptime expression must be pure: {reason}", expression.span)
            previous_effects = self.current_effects
            self.current_effects = set()
            try:
                # Only globally visible names (functions, enums) are in scope at compile time.
                result = self._expr(expression.operand, {})
            finally:
                self.current_effects = previous_effects
            if result not in COMPTIME_RESULT_TYPES:
                raise LanFlowError(f"comptime result must be a scalar or Text, got {result}", expression.span)
            return result
        if isinstance(expression, CastExpr):
            source = self._expr(expression.operand, env)
            target = self._convert_type(expression.target_type)
            if source != target and {source, target} - {INT, FLOAT} and {source, target} - (UINT_TYPES | {INT}):
                raise LanFlowError(f"unsupported cast from {source} to {target}", expression.span)
            return target
        if isinstance(expression, AsyncExpr):
            expression.captured_vars = [(name, env[name].type) for name in sorted(self._spawn_captures(expression.body)) if name in env]
            previous_return = self.current_return
            previous_effects = self.current_effects
            self.current_return = Type("__AsyncInfer__")
            self._require_effect("concurrency", expression.span)
            self._block(expression.body, dict(env))
            resolved_ret = UNIT if self.current_return.name == "__AsyncInfer__" else self.current_return
            self.current_return = previous_return
            self.current_effects = previous_effects
            return Type("Future", (resolved_ret,))
        if isinstance(expression, AwaitExpr):
            self._require_effect("concurrency", expression.span)
            future = self._expr(expression.operand, env)
            if future.name != "Future" or len(future.args) != 1:
                raise LanFlowError("await expects Future<T>", expression.span)
            return future.args[0]
        if isinstance(expression, TryExpr):
            result = self._expr(expression.operand, env)
            if result.name != "Result" or len(result.args) != 2:
                raise LanFlowError("? expects Result<T, E>", expression.span)
            if self.current_return.name != "Result" or len(self.current_return.args) != 2:
                raise LanFlowError("? can only be used in a function returning Result<T, E>", expression.span)
            self._require_same(self.current_return.args[1], result.args[1], expression.span)
            return result.args[0]
        if isinstance(expression, IfExpr):
            self._require_same(BOOL, self._expr(expression.condition, env), expression.condition.span)
            then_env = self._clone_env(env)
            else_env = self._clone_env(env)
            then_type = self._expr(expression.then_expr, then_env)
            else_type = self._expr(expression.else_expr, else_env)
            self._merge_moved(env, [then_env, else_env])
            self._require_same(then_type, else_type, expression.span)
            return then_type
        if isinstance(expression, MatchExpr):
            subject_type = self._expr(expression.subject, env)
            enum = self.enums.get(subject_type.name)
            if enum is None:
                raise LanFlowError("match expression subject must have an enum type", expression.subject.span)
            pattern_enum = self._specialize_enum(enum, subject_type)
            PatternChecker().check(expression.arms, expression.arm_bindings, pattern_enum, expression.span)
            expression.binding_types = {}
            branch_envs = []
            result_type = None
            for index, (enum_name, variant, branch) in enumerate(expression.arms):
                if enum_name == "_" or variant == "_":
                    branch_env = self._clone_env(env)
                    branch_type = self._expr(branch, branch_env)
                    branch_envs.append(branch_env)
                    result_type = branch_type if result_type is None else result_type
                    continue
                branch_env = self._clone_env(env)
                if enum_name and enum_name != enum.name:
                    raise LanFlowError(f"invalid match expression arm {enum_name}.{variant}", expression.span)
                payload = next(v for v in pattern_enum.variants if v.name == variant).payload_types
                bindings = expression.arm_bindings[index] if index < len(expression.arm_bindings) else []
                for binding, payload_type in zip(bindings, payload):
                    if binding != "_":
                        if binding in branch_env:
                            raise LanFlowError(f"duplicate binding {binding}", expression.span)
                        branch_env[binding] = Symbol(self._convert_type(payload_type), mutable=False)
                        expression.binding_types[index, binding] = branch_env[binding].type
                branch_type = self._expr(branch, branch_env)
                branch_envs.append(branch_env)
                if result_type is None:
                    result_type = branch_type
                else:
                    self._require_same(result_type, branch_type, branch.span)
            self._merge_moved(env, branch_envs)
            return result_type or UNIT
        if isinstance(expression, NameExpr):
            symbol = self._symbol(expression.name, env, expression.span)
            if symbol.moved:
                raise LanFlowError(f"use of moved binding {expression.name}", expression.span)
            if symbol.moved_fields and not projection:
                raise LanFlowError(f"use of partially moved binding {expression.name}", expression.span)
            return symbol.type
        if isinstance(expression, BorrowExpr):
            inner = self._expr(expression.operand, env)
            if expression.mutable:
                if isinstance(expression.operand, DerefExpr):
                    if expression.operand.operand.inferred_type.name != "MutRef":
                        raise LanFlowError("cannot mutably reborrow immutable reference", expression.span)
                    return Type("MutRef", (inner,))
                if not isinstance(expression.operand, (NameExpr, FieldExpr, IndexExpr)):
                    raise LanFlowError("cannot mutably borrow a temporary value", expression.span)
                root = expression.operand
                while isinstance(root, (FieldExpr, IndexExpr)):
                    root = root.target if isinstance(root, FieldExpr) else root.collection
                if isinstance(root, NameExpr):
                    symbol = self._symbol(root.name, env, root.span)
                    if symbol.moved:
                        raise LanFlowError(f"cannot borrow moved binding {root.name} as mutable", expression.span)
                    if not symbol.mutable and symbol.type.name != "MutRef":
                        raise LanFlowError(f"cannot borrow immutable binding {root.name} as mutable", expression.span)
            return Type("MutRef" if expression.mutable else "Ref", (inner,))
        if isinstance(expression, DerefExpr):
            operand = self._expr(expression.operand, env)
            if operand.name not in {"Ref", "MutRef"} or len(operand.args) != 1:
                raise LanFlowError("cannot dereference a non-reference value", expression.span)
            return operand.args[0]
        if isinstance(expression, ArrayLiteral):
            if not expression.elements:
                return Type("Array", (ANY,))
            element_type = self._expr(expression.elements[0], env)
            for element in expression.elements[1:]:
                self._require_same(element_type, self._expr(element, env), element.span)
            return Type("Array", (element_type,))
        if isinstance(expression, TupleLiteral):
            return Type("Tuple", tuple(self._expr(element, env) for element in expression.elements))
        if isinstance(expression, MapLiteral):
            if not expression.entries:
                return Type("Map", (ANY, ANY))
            key_type = self._expr(expression.entries[0][0], env)
            value_type = self._expr(expression.entries[0][1], env)
            for key, value in expression.entries[1:]:
                self._require_same(key_type, self._expr(key, env), key.span)
                self._require_same(value_type, self._expr(value, env), value.span)
            return Type("Map", (key_type, value_type))
        if isinstance(expression, RangeExpr):
            self._require_same(INT, self._expr(expression.start, env), expression.start.span)
            self._require_same(INT, self._expr(expression.end, env), expression.end.span)
            return Type("Range", (INT,))
        if isinstance(expression, IndexExpr):
            collection = self._expr(expression.collection, env)
            index_type = self._expr(expression.index, env)
            if collection.name in {"Ref", "MutRef"} and len(collection.args) == 1:
                collection = collection.args[0]
                if collection.name in {"Array", "Map"}:
                    # Normalize p[i] and (*p)[i] to the same typed place. The
                    # assignment checker above still validates write access.
                    operand = expression.collection
                    expression.collection = DerefExpr(operand.span, operand)
                    expression.collection.inferred_type = collection
            if collection == PY_VALUE:
                self._require_effect("ffi", expression.span)
                if index_type not in {INT, TEXT, PY_VALUE}:
                    raise LanFlowError("PyValue index must be Int32, Text, or PyValue", expression.index.span)
                return PY_VALUE
            if collection.name == "Array" and len(collection.args) == 1:
                self._require_same(INT, index_type, expression.index.span)
                return collection.args[0]
            if collection.name == "Tuple":
                self._require_same(INT, index_type, expression.index.span)
                if not isinstance(expression.index, IntLiteral):
                    raise LanFlowError("tuple index must be an integer literal", expression.index.span)
                index = expression.index.value
                if index < 0 or index >= len(collection.args):
                    raise LanFlowError(f"tuple index out of bounds: {index}", expression.span)
                return collection.args[index]
            if collection.name == "Map" and len(collection.args) == 2:
                key_type = collection.args[0]
                self._require_same(key_type, self._expr(expression.index, env, key_type), expression.index.span)
                return collection.args[1]
            raise LanFlowError("indexing expects Array<T>, Tuple<...>, or Map<K,V>", expression.collection.span)
        if isinstance(expression, RecordLiteral):
            record = self.records.get(expression.record_name)
            if record is None:
                raise LanFlowError(f"unknown record {expression.record_name}", expression.span)
            substitutions: dict[str, Type] = {}
            expected_type = expression.inferred_type
            if expected_type and expected_type.name == record.name:
                substitutions.update(zip(record.type_params, expected_type.args))
            expected = {field.name: self._substitute(self._convert_type(field.type_name), substitutions) for field in record.fields}
            provided = {name: value for name, value in expression.fields}
            if len(provided) != len(expression.fields):
                raise LanFlowError(f"duplicate field in {expression.record_name} literal", expression.span)
            if set(provided) != set(expected):
                missing = sorted(set(expected) - set(provided))
                extra = sorted(set(provided) - set(expected))
                detail = f"missing {missing}" if missing else f"unknown {extra}"
                raise LanFlowError(f"invalid fields for {expression.record_name}: {detail}", expression.span)
            for name, value in expression.fields:
                actual = self._expr(value, env, expected[name])
                self._match_generic(self._convert_type(record.fields[[f.name for f in record.fields].index(name)].type_name), actual, substitutions, record.type_params, value.span)
                expected[name] = self._substitute(self._convert_type(record.fields[[f.name for f in record.fields].index(name)].type_name), substitutions)
                self._require_same(expected[name], actual, value.span)
                self._refine_expr_type(value, expected[name])
            if record.type_params:
                if any(tp not in substitutions for tp in record.type_params):
                    raise LanFlowError(f"cannot infer generic parameters for record {record.name}", expression.span)
                return Type(record.name, tuple(substitutions[tp] for tp in record.type_params))
            return Type(expression.record_name)
        if isinstance(expression, FieldExpr):
            if isinstance(expression.target, NameExpr) and expression.target.name in self.enums:
                enum = self.enums[expression.target.name]
                if expression.field_name not in {variant.name for variant in enum.variants}:
                    raise LanFlowError(f"enum {enum.name} has no variant {expression.field_name}", expression.span)
                variant = next(v for v in enum.variants if v.name == expression.field_name)
                if variant.payload_types:
                    raise LanFlowError(f"enum variant {enum.name}.{variant.name} requires constructor arguments", expression.span)
                return Type(enum.name, tuple(ANY for _ in enum.type_params)) if enum.type_params else Type(enum.name)
            record_type = self._expr(expression.target, env, projection=True)
            if not projection:
                self._check_field_move(expression, env)
            if record_type.name in {"Ref", "MutRef"} and len(record_type.args) == 1:
                record_type = record_type.args[0]
            if record_type == PY_VALUE:
                self._require_effect("ffi", expression.span)
                return PY_VALUE
            record = self.records.get(record_type.name)
            if record is None:
                raise LanFlowError(f"field access expects a record, got {record_type}", expression.span)
            for field in record.fields:
                if field.name == expression.field_name:
                    substitutions = dict(zip(self.records[record.name].type_params, record_type.args))
                    return self._substitute(self._convert_type(field.type_name), substitutions)
            raise LanFlowError(f"record {record_type.name} has no field {expression.field_name}", expression.span)
        if isinstance(expression, LambdaExpr):
            return self._check_lambda(expression, env)
        if isinstance(expression, UnaryExpr):
            actual = self._expr(expression.operand, env)
            if expression.operator == "-" and actual not in {INT, FLOAT}:
                raise LanFlowError("unary - expects Int32 or Float64", expression.span)
            if expression.operator == "!" and actual != BOOL:
                raise LanFlowError("! expects Bool", expression.span)
            return actual
        if isinstance(expression, BinaryExpr):
            left = self._expr(expression.left, env)
            right = self._expr(expression.right, env)
            if left in UINT_TYPES and right == INT and isinstance(expression.right, IntLiteral) and expression.right.value >= 0:
                right = self._expr(expression.right, env, left)
            if right in UINT_TYPES and left == INT and isinstance(expression.left, IntLiteral) and expression.left.value >= 0:
                left = self._expr(expression.left, env, right)
            if expression.operator in {"+", "-", "*", "/", "%", "&", "|", "^", "<<", ">>"}:
                if expression.operator == "+" and (
                    (left == TEXT and right in {TEXT, CHAR})
                    or (left == CHAR and right == TEXT)
                ):
                    return TEXT
                if expression.operator in {"&", "|", "^", "<<", ">>"}:
                    if left != right or left != INT and left not in UINT_TYPES:
                        raise LanFlowError("bitwise operands must have the same integer type", expression.span)
                    return left
                if left not in ({INT, FLOAT} | UINT_TYPES) or right != left:
                    raise LanFlowError("arithmetic operands must have the same numeric type", expression.span)
                return left
            if expression.operator in {"<", "<=", ">", ">=", "==", "!="}:
                self._require_same(left, right, expression.span)
                return BOOL
            if expression.operator in {"&&", "||"}:
                self._require_same(BOOL, left, expression.left.span)
                self._require_same(BOOL, right, expression.right.span)
                return BOOL
        if isinstance(expression, CallExpr):
            return self._call(expression, env)
        raise LanFlowError("unsupported expression", expression.span)

    def _is_py_marshalable(self, t: Type) -> bool:
        if t in {PY_VALUE, INT, FLOAT, BOOL, CHAR, TEXT, UNIT, ANY} or t in UINT_TYPES:
            return True
        if t.name == "Array" and len(t.args) == 1:
            return self._is_py_marshalable(t.args[0])
        if t.name == "Map" and len(t.args) == 2:
            return self._is_py_marshalable(t.args[0]) and self._is_py_marshalable(t.args[1])
        return False

    def _call(self, expression: CallExpr, env: dict[str, Symbol]) -> Type:
        if isinstance(expression.callee, NameExpr) and expression.callee.name in {"py_int", "py_float", "py_bool", "py_text", "py_len"}:
            self._require_effect("ffi", expression.span)
            if len(expression.arguments) != 1 or self._expr(expression.arguments[0], env) != PY_VALUE:
                raise LanFlowError(f"{expression.callee.name} expects PyValue", expression.span)
            return {"py_int": INT, "py_float": FLOAT, "py_bool": BOOL, "py_text": TEXT, "py_len": INT}[expression.callee.name]
        if isinstance(expression.callee, NameExpr) and expression.callee.name == "py_from":
            self._require_effect("ffi", expression.span)
            if len(expression.arguments) != 1:
                raise LanFlowError("py_from expects one argument", expression.span)
            arg_t = self._expr(expression.arguments[0], env)
            if not self._is_py_marshalable(arg_t):
                raise LanFlowError(f"cannot marshal {arg_t} to PyValue", expression.arguments[0].span)
            return PY_VALUE
        if isinstance(expression.callee, FieldExpr):
            if isinstance(expression.callee.target, NameExpr) and expression.callee.target.name in self.enums:
                enum = self.enums[expression.callee.target.name]
                variant = next((v for v in enum.variants if v.name == expression.callee.field_name), None)
                if variant is None:
                    raise LanFlowError(f"enum {enum.name} has no variant {expression.callee.field_name}", expression.span)
                if len(expression.arguments) != len(variant.payload_types):
                    raise LanFlowError(f"enum variant {enum.name}.{variant.name} expects {len(variant.payload_types)} arguments", expression.span)
                substitutions: dict[str, Type] = {}
                actuals = [self._expr(argument, env) for argument in expression.arguments]
                for payload, actual in zip(variant.payload_types, actuals):
                    self._match_generic(self._convert_type(payload), actual, substitutions, enum.type_params, expression.span)
                for argument, actual in zip(expression.arguments, actuals):
                    self._refine_expr_type(argument, actual)
                if enum.type_params:
                    if any(tp not in substitutions for tp in enum.type_params):
                        raise LanFlowError(f"cannot infer generic parameters for enum {enum.name}", expression.span)
                    return Type(enum.name, tuple(substitutions[tp] for tp in enum.type_params))
                return Type(enum.name)
            receiver_type = self._expr(expression.callee.target, env)
            if receiver_type == PY_VALUE:
                self._require_effect("ffi", expression.span)
                for argument in expression.arguments:
                    at = self._expr(argument, env)
                    if not self._is_py_marshalable(at):
                        raise LanFlowError(f"cannot marshal {at} to PyValue", argument.span)
                return PY_VALUE
            method = self.methods.get((receiver_type.name, expression.callee.field_name))
            if method is None:
                raise LanFlowError(f"no method {expression.callee.field_name} for {receiver_type}", expression.span)
            self._call_effects(method, expression.span)
            expression.async_call = method.is_async
            actuals = [receiver_type] + [self._expr(argument, env) for argument in expression.arguments]
            if len(actuals) != len(method.params):
                raise LanFlowError(f"{expression.callee.field_name} expects {len(method.params) - 1} arguments", expression.span)
            for param, actual in zip(method.params, actuals):
                self._require_same(self._convert_type(param.type_name), actual, expression.span)
            result = self._convert_type(method.return_type)
            return Type("Future", (result,)) if method.is_async else result
        if not isinstance(expression.callee, NameExpr):
            callee_type = self._expr(expression.callee, env)
            if callee_type == PY_VALUE:
                self._require_effect("ffi", expression.span)
                for argument in expression.arguments:
                    at = self._expr(argument, env)
                    if not self._is_py_marshalable(at):
                        raise LanFlowError(f"cannot marshal {at} to PyValue", argument.span)
                return PY_VALUE
            if callee_type.name != "Fn" or len(callee_type.args) < 1:
                raise LanFlowError("call target must have a function type", expression.span)
            params, result = callee_type.args[:-1], callee_type.args[-1]
            if len(expression.arguments) != len(params):
                raise LanFlowError(f"function expects {len(params)} arguments", expression.span)
            for expected, argument in zip(params, expression.arguments):
                self._require_same(expected, self._expr(argument, env, expected), argument.span)
            return result
        name = expression.callee.name
        if name in self.pipelines:
            pipeline = self.pipelines[name]
            incoming: dict[str, list[tuple[str, str, bool]]] = {}
            outgoing: dict[str, list[tuple[str, str, bool]]] = {}
            order: list[str] = []
            for source, target, feedback in pipeline.edges:
                if source not in outgoing:
                    outgoing[source] = []
                if target not in incoming:
                    incoming[target] = []
                outgoing[source].append((source, target, feedback))
                incoming[target].append((source, target, feedback))
                if source not in order:
                    order.append(source)
                if target not in order:
                    order.append(target)
            external: list[tuple[str, Type]] = []
            for stage_name in order:
                if stage_name not in self.stages:
                    raise LanFlowError(f"pipeline {name} references unknown stage {stage_name}", pipeline.span)
                stage = self.stages[stage_name]
                self._call_effects(stage, expression.span)
                in_edges = incoming.get(stage_name, [])
                out_edges = outgoing.get(stage_name, [])
                required = len(in_edges) + len(out_edges)
                if len(stage.params) < required:
                    raise LanFlowError(
                        f"stage {stage_name} in pipeline {name} requires at least {required} channel parameters",
                        stage.span,
                    )
                for index, edge in enumerate(in_edges):
                    param_t = self._convert_type(stage.params[index].type_name)
                    if param_t.name != "Channel" or len(param_t.args) != 1:
                        raise LanFlowError(f"stage {stage_name} input parameter {index + 1} must be Channel<T>", stage.params[index].span)
                for index, edge in enumerate(out_edges):
                    param_index = len(in_edges) + index
                    param_t = self._convert_type(stage.params[param_index].type_name)
                    if param_t.name != "Channel" or len(param_t.args) != 1:
                        raise LanFlowError(f"stage {stage_name} output parameter {index + 1} must be Channel<T>", stage.params[param_index].span)
                external.extend((stage_name, self._convert_type(param.type_name)) for param in stage.params[required:])
            for source, target, _feedback in pipeline.edges:
                source_stage = self.stages[source]
                target_stage = self.stages[target]
                source_out_index = len(incoming.get(source, [])) + outgoing[source].index((source, target, _feedback))
                target_in_index = incoming[target].index((source, target, _feedback))
                source_t = self._convert_type(source_stage.params[source_out_index].type_name)
                target_t = self._convert_type(target_stage.params[target_in_index].type_name)
                if source_t.name != "Channel" or target_t.name != "Channel" or source_t.args != target_t.args:
                    raise LanFlowError(
                        f"pipeline {name} edge {source} -> {target} has mismatched channel element types",
                        pipeline.span,
                    )
            if len(expression.arguments) != len(external):
                raise LanFlowError(f"{name} expects {len(external)} arguments", expression.span)
            actuals = [self._expr(argument, env) for argument in expression.arguments]
            for (_, expected), actual, argument in zip(external, actuals, expression.arguments):
                self._require_same(expected, actual, argument.span)
            self._require_effect("concurrency", expression.span)
            expression.inferred_type = UNIT
            return UNIT
        builtin = {
            "print": FunctionType((ANY,), UNIT),
            "channel": FunctionType((INT,), Type("Channel", (ANY,))),
            "send": FunctionType((Type("Channel", (ANY,)), ANY), UNIT),
            "recv": FunctionType((Type("Channel", (ANY,)),), ANY),
            "recv_cancel": FunctionType((Type("Channel", (ANY,)), CANCEL_TOKEN), Type("Option", (ANY,))),
            "select": FunctionType((Type("Channel", (ANY,)),), Type("Option", (ANY,))),
            "close": FunctionType((Type("Channel", (ANY,)),), UNIT),
            "len": FunctionType((Type("Array", (ANY,)),), INT),
            "some": FunctionType((ANY,), Type("Option", (ANY,))),
            "none": FunctionType((), Type("Option", (ANY,))),
            "ok": FunctionType((ANY,), Type("Result", (ANY, ANY))),
            "err": FunctionType((ANY,), Type("Result", (ANY, ANY))),
            "is_some": FunctionType((Type("Option", (ANY,)),), BOOL),
            "is_ok": FunctionType((Type("Result", (ANY, ANY)),), BOOL),
            "unwrap": FunctionType((ANY,), ANY),
            "mutex": FunctionType((ANY,), Type("Mutex", (ANY,))),
            "lock": FunctionType((Type("Mutex", (ANY,)),), UNIT),
            "unlock": FunctionType((Type("Mutex", (ANY,)),), UNIT),
            "mutex_get": FunctionType((Type("Mutex", (ANY,)),), ANY),
            "mutex_set": FunctionType((Type("Mutex", (ANY,)), ANY), UNIT),
            "atomic": FunctionType((ANY,), Type("Atomic", (ANY,))),
            "atomic_load": FunctionType((Type("Atomic", (ANY,)),), ANY),
            "atomic_store": FunctionType((Type("Atomic", (ANY,)), ANY), UNIT),
            "atomic_add": FunctionType((Type("Atomic", (INT,)), INT), INT),
            "cancel_token": FunctionType((), CANCEL_TOKEN),
            "cancel": FunctionType((CANCEL_TOKEN,), UNIT),
            "is_cancelled": FunctionType((CANCEL_TOKEN,), BOOL),
            "file_cap": FunctionType((), Type("FileCap")),
            "read_file": FunctionType((Type("FileCap"), TEXT), Type("Result", (TEXT, TEXT))),
            "write_file": FunctionType((Type("FileCap"), TEXT, TEXT), Type("Result", (UNIT, TEXT))),
            "text_contains": FunctionType((TEXT, TEXT), BOOL),
            "bytes_from_text": FunctionType((TEXT,), BYTES),
            "bytes_slice": FunctionType((BYTES, INT, INT), BYTES),
            "bytes_len": FunctionType((BYTES,), INT),
            "bytes_at": FunctionType((BYTES, INT), INT),
            "text_from_utf8": FunctionType((BYTES,), Type("Result", (TEXT, TEXT))),
            "text_len": FunctionType((TEXT,), INT),
            "text_byte_at": FunctionType((TEXT, INT), INT),
            "text_slice": FunctionType((TEXT, INT, INT), TEXT),
            "text_split": FunctionType((TEXT, TEXT), Type("Array", (TEXT,))),
            "text_replace": FunctionType((TEXT, TEXT, TEXT), TEXT),
            "text_join": FunctionType((Type("Array", (TEXT,)), TEXT), TEXT),
            "int_to_text": FunctionType((INT,), TEXT),
            "program_args": FunctionType((), Type("Array", (TEXT,))),
            "now_ms": FunctionType((), INT),
            "sleep_ms": FunctionType((INT,), UNIT),
            "env_get": FunctionType((TEXT,), Type("Option", (TEXT,))),
            "tcp_listen": FunctionType((TEXT, INT), Type("Result", (INT, TEXT))),
            "tcp_listener_port": FunctionType((INT,), INT),
            "tcp_accept": FunctionType((INT,), Type("Result", (INT, TEXT))),
            "tcp_connect": FunctionType((TEXT, INT), Type("Result", (INT, TEXT))),
            "tcp_read_bytes": FunctionType((INT, INT), Type("Result", (BYTES, TEXT))),
            "tcp_write_bytes": FunctionType((INT, BYTES), Type("Result", (INT, TEXT))),
            "tcp_read": FunctionType((INT, INT), Type("Result", (TEXT, TEXT))),
            "tcp_write": FunctionType((INT, TEXT), Type("Result", (INT, TEXT))),
            "tcp_close": FunctionType((INT,), UNIT),
            "map_get": FunctionType((Type("Map", (ANY, ANY)), ANY), Type("Option", (ANY,))),
            "map_contains": FunctionType((Type("Map", (ANY, ANY)), ANY), BOOL),
        }
        if name in builtin:
            builtin_effects = {
                "file_cap": "io",
                "program_args": "io",
                "now_ms": "io",
                "sleep_ms": "concurrency",
                "env_get": "io",
                "tcp_listen": "io",
                "tcp_listener_port": "io",
                "tcp_accept": "io",
                "tcp_connect": "io",
                "tcp_read_bytes": "io",
                "tcp_write_bytes": "io",
                "tcp_read": "io",
                "tcp_write": "io",
                "tcp_close": "io",
                "print": "io",
                "channel": "concurrency",
                "send": "concurrency",
                "recv": "concurrency",
                "recv_cancel": "concurrency",
                "select": "concurrency",
                "close": "concurrency",
                "mutex": "concurrency",
                "lock": "concurrency",
                "unlock": "concurrency",
                "mutex_get": "concurrency",
                "mutex_set": "concurrency",
                "atomic": "concurrency",
                "atomic_load": "concurrency",
                "atomic_store": "concurrency",
                "atomic_add": "concurrency",
                "cancel_token": "concurrency",
                "cancel": "concurrency",
                "is_cancelled": "concurrency",
                "read_file": "io",
                "write_file": "io",
            }
            if name in builtin_effects:
                self._require_effect(builtin_effects[name], expression.span)
            signature = builtin[name]
            if len(expression.arguments) != len(signature.params):
                raise LanFlowError(f"{name} expects {len(signature.params)} arguments", expression.span)
            actuals = [self._expr(arg, env) for arg in expression.arguments]
            if name == "print" and actuals[0] == BYTES:
                raise LanFlowError("print expects text_from_utf8 conversion for Bytes", expression.span)
            if name == "len" and actuals[0].name == "Map":
                return INT
            if name == "select":
                actual = actuals[0]
                if actual.name == "Channel" and len(actual.args) == 1:
                    return Type("Option", (actual.args[0],))
                if (actual.name == "Array" and len(actual.args) == 1
                        and actual.args[0].name == "Channel" and len(actual.args[0].args) == 1):
                    return Type("Option", (actual.args[0].args[0],))
                raise LanFlowError("select expects Channel<T> or Array<Channel<T>>", expression.span)
            if name in {"map_get", "map_contains"}:
                actual_map = actuals[0]
                if actual_map.name != "Map" or len(actual_map.args) != 2:
                    raise LanFlowError(f"{name} expects Map<K,V> as its first argument", expression.span)
                self._require_same(actual_map.args[0], actuals[1], expression.arguments[1].span)
                if name == "map_get":
                    return Type("Option", (actual_map.args[1],))
            for expected, actual in zip(signature.params, actuals):
                if expected != ANY and actual != expected and not (expected.args and actual.name == expected.name):
                    raise LanFlowError(f"argument type {actual} does not match {expected}", expression.span)
            if name == "recv" and actuals[0].name == "Channel" and actuals[0].args:
                return actuals[0].args[0]
            if name == "recv_cancel" and actuals[0].name == "Channel" and actuals[0].args:
                return Type("Option", (actuals[0].args[0],))
            if name in {"atomic_load", "mutex_get"} and actuals[0].args:
                return actuals[0].args[0]
            if name == "atomic":
                return Type("Atomic", (actuals[0],))
            if name == "mutex":
                return Type("Mutex", (actuals[0],))
            if name in {"send", "atomic_store", "mutex_set"} and actuals[0].args:
                self._require_same(actuals[0].args[0], actuals[1], expression.arguments[1].span)
            if name == "some":
                return Type("Option", (actuals[0],))
            if name == "ok":
                return Type("Result", (actuals[0], ANY))
            if name == "err":
                return Type("Result", (ANY, actuals[0]))
            if name == "unwrap":
                inner = actuals[0]
                if inner.name in {"Option", "Result"} and inner.args:
                    return inner.args[0]
                return ANY
            if name == "send":
                sent = expression.arguments[1]
                if isinstance(sent, NameExpr):
                    self._symbol(sent.name, env, sent.span).moved = True
                elif isinstance(sent, FieldExpr):
                    owner, path = self._field_place(sent, env)
                    if owner is not None:
                        env[owner].moved_fields |= {path}
            return signature.result
        fn = self.functions.get(name)
        if fn is None and name in env:
            callable_type = env[name].type
            if callable_type == PY_VALUE:
                self._require_effect("ffi", expression.span)
                expression.callee.inferred_type = PY_VALUE
                for argument in expression.arguments:
                    at = self._expr(argument, env)
                    if not self._is_py_marshalable(at):
                        raise LanFlowError(f"cannot marshal {at} to PyValue", argument.span)
                return PY_VALUE
            if callable_type.name != "Fn" or len(callable_type.args) < 1:
                raise LanFlowError(f"binding {name} is not callable", expression.span)
            expression.callee.inferred_type = callable_type
            params, result = callable_type.args[:-1], callable_type.args[-1]
            if len(expression.arguments) != len(params):
                raise LanFlowError(f"function expects {len(params)} arguments", expression.span)
            for expected, argument in zip(params, expression.arguments):
                if isinstance(argument, LambdaExpr):
                    actual = self._check_lambda(argument, env, expected)
                    argument.inferred_type = actual
                else:
                    actual = self._expr(argument, env, expected)
                self._require_same(expected, actual, argument.span)
            return result
        if fn is None:
            raise LanFlowError(f"unknown function {name}", expression.span)
        self._call_effects(fn, expression.span)
        if len(expression.arguments) != len(fn.params):
            raise LanFlowError(f"{name} expects {len(fn.params)} arguments", expression.span)
        actuals: list[Type | None] = [None] * len(expression.arguments)
        substitutions: dict[str, Type] = {}
        for idx, (param, argument) in enumerate(zip(fn.params, expression.arguments)):
            if not isinstance(argument, LambdaExpr):
                hint = self._substitute(self._convert_type(param.type_name), substitutions)
                actual = self._expr(argument, env, hint)
                actuals[idx] = actual
                self._match_generic(self._convert_type(param.type_name), actual, substitutions, fn.type_params, expression.span)
        for idx, (param, argument) in enumerate(zip(fn.params, expression.arguments)):
            if actuals[idx] is None:
                expected_fn = self._substitute(self._convert_type(param.type_name), substitutions)
                actual = self._check_lambda(argument, env, expected_fn)
                argument.inferred_type = actual
                actuals[idx] = actual
                self._match_generic(self._convert_type(param.type_name), actual, substitutions, fn.type_params, expression.span)
        for param, actual, arg_expr in zip(fn.params, actuals, expression.arguments):
            expected = self._substitute(self._convert_type(param.type_name), substitutions)
            self._require_same(expected, actual, expression.span)
            self._refine_expr_type(arg_expr, expected)
        for parameter, interface in fn.constraints:
            actual = substitutions.get(parameter)
            if actual is None:
                raise LanFlowError(f"cannot infer constrained generic parameter {parameter}", expression.span)
            if not self._implements(actual, interface):
                raise LanFlowError(f"type {actual} does not implement {interface}", expression.span)
        result = self._substitute(self._convert_type(fn.return_type), substitutions)
        expression.async_call = getattr(fn, "is_async", False)
        return Type("Future", (result,)) if expression.async_call else result

    def _select_receive_type(self, operation: Expr, env: dict[str, Symbol]) -> Type:
        if not isinstance(operation, CallExpr) or not isinstance(operation.callee, NameExpr):
            raise LanFlowError("select case must receive with recv(channel)", operation.span)
        if operation.callee.name != "recv" or len(operation.arguments) != 1:
            raise LanFlowError("select case must use recv(channel)", operation.span)
        channel_type = self._expr(operation.arguments[0], env)
        if channel_type.name != "Channel" or len(channel_type.args) != 1:
            raise LanFlowError("select case recv expects Channel<T>", operation.span)
        return channel_type.args[0]

    def _specialize_enum(self, enum: EnumDecl, subject_type: Type) -> EnumDecl:
        if not enum.type_params or not subject_type.args:
            return enum
        substitutions = dict(zip(enum.type_params, subject_type.args))
        variants = [
            type(variant)(variant.span, variant.name, [
                TypeName(t.span, value.name, [TypeName(a.span, a.name, a.args) for a in value.args])
                for t in variant.payload_types
                for value in [self._substitute(self._convert_type(t), substitutions)]
            ])
            for variant in enum.variants
        ]
        return EnumDecl(enum.span, enum.name, variants, [])

    def _type_to_typename(self, t: Type, span) -> TypeName:
        return TypeName(span, t.name, [self._type_to_typename(a, span) for a in t.args])

    def _check_lambda(self, expression: LambdaExpr, env: dict[str, Symbol], expected_fn_type: Type | None = None) -> Type:
        if expected_fn_type is not None and (expected_fn_type.name != "Fn" or len(expected_fn_type.args) < 1):
            raise LanFlowError(f"lambda expected a function type, got {expected_fn_type}", expression.span)
        expected_params = expected_fn_type.args[:-1] if expected_fn_type is not None else ()
        if expected_fn_type is not None and len(expected_params) != len(expression.params):
            raise LanFlowError("lambda parameter count does not match expected function type", expression.span)
        param_types: list[Type] = []
        for index, param in enumerate(expression.params):
            if param.type_name is None:
                if expected_fn_type is None:
                    raise LanFlowError(f"lambda parameter {param.name} requires a type annotation or function context", param.span)
                param_type = expected_params[index]
                param.type_name = self._type_to_typename(param_type, param.span)
            else:
                param_type = self._convert_type(param.type_name)
                if expected_fn_type is not None:
                    self._require_same(expected_params[index], param_type, param.span)
            param_types.append(param_type)
        lambda_env = dict(env)
        for param, param_type in zip(expression.params, param_types):
            if param.name in lambda_env:
                raise LanFlowError(f"duplicate lambda parameter {param.name}", param.span)
            lambda_env[param.name] = Symbol(param_type, mutable=False)
        if expression.return_type is None:
            if expected_fn_type is not None:
                result = expected_fn_type.args[-1]
                expression.return_type = self._type_to_typename(result, expression.span)
            else:
                returns: list[Type] = []

                def collect(node) -> None:
                    if isinstance(node, ReturnStmt) and node.value is not None:
                        returns.append(self._expr(node.value, lambda_env))
                    elif isinstance(node, (list, tuple)):
                        for item in node:
                            collect(item)
                    elif is_dataclass(node) and not isinstance(node, Type):
                        for f in fields(node):
                            if f.name not in {"span", "inferred_type"}:
                                collect(getattr(node, f.name))

                collect(expression.body)
                result = returns[0] if returns else UNIT
                if any(value != result for value in returns[1:]):
                    raise LanFlowError("lambda return statements have inconsistent types", expression.span)
                expression.return_type = self._type_to_typename(result, expression.span)
        else:
            result = self._convert_type(expression.return_type)
            if expected_fn_type is not None:
                self._require_same(expected_fn_type.args[-1], result, expression.span)
        previous_return, previous_loop = self.current_return, self.loop_depth
        self.current_return, self.loop_depth = result, 0
        try:
            self._block(expression.body, lambda_env)
        finally:
            self.current_return, self.loop_depth = previous_return, previous_loop
        expression.resolved_param_types = [param.type_name for param in expression.params]
        cap_names = self._spawn_captures(expression.body) - {p.name for p in expression.params}
        cap_names -= set(self.functions) | set(self.records) | set(self.enums) | set(self.py_imports)
        expression.captured_vars = [(cname, env[cname].type) for cname in sorted(cap_names) if cname in env]
        fn_t = Type("Fn", tuple(param_types) + (result,))
        expression.inferred_type = fn_t
        return fn_t

    @staticmethod
    def _spawn_captures(block: Block) -> set[str]:
        names: set[str] = set()
        locals_: set[str] = set()

        def visit(value) -> None:
            if isinstance(value, NameExpr):
                names.add(value.name)
                return
            if isinstance(value, AssignStmt):
                names.add(value.name)
                visit(value.value)
                return
            if isinstance(value, LetStmt):
                locals_.add(value.name)
                visit(value.initializer)
                return
            if isinstance(value, ForStmt):
                locals_.add(value.name)
                visit(value.iterable)
                visit(value.body)
                return
            if hasattr(value, "arm_bindings"):
                for blist in value.arm_bindings:
                    locals_.update(b for b in blist if b != "_")
            if hasattr(value, "binding") and isinstance(getattr(value, "binding"), str):
                locals_.add(value.binding)
            if isinstance(value, (list, tuple)):
                for item in value:
                    visit(item)
                return
            if is_dataclass(value):
                for item in fields(value):
                    if item.name != "span":
                        visit(getattr(value, item.name))

        visit(block)
        return names - locals_

    def _symbol(self, name: str, env: dict[str, Symbol], span) -> Symbol:
        if name not in env:
            raise LanFlowError(f"unknown binding {name}", span)
        return env[name]

    @staticmethod
    def _require_same(expected: Type, actual: Type, span) -> None:
        if expected == ANY or actual == ANY:
            return
        if expected.name == "Ref" and actual.name == "MutRef" and expected.args == actual.args:
            return
        if expected.name == actual.name and expected.args and actual.args:
            if any(arg == ANY for arg in expected.args + actual.args):
                return
        if expected != actual:
            raise LanFlowError(f"expected {expected}, got {actual}", span)

    def _convert_type(self, type_name: TypeName | None, stack: tuple[str, ...] = ()) -> Type:
        if type_name is None:
            raise LanFlowError("missing type name")
        if type_name.name in self.aliases:
            if type_name.name in stack:
                raise LanFlowError(f"cyclic type alias: {' -> '.join((*stack, type_name.name))}", type_name.span)
            if type_name.args:
                raise LanFlowError(f"type alias {type_name.name} does not accept type arguments", type_name.span)
            return self._convert_type(self.aliases[type_name.name], (*stack, type_name.name))
        return Type(type_name.name, tuple(self._convert_type(arg, stack) for arg in type_name.args))

    def _match_generic(self, expected: Type, actual: Type, substitutions: dict[str, Type], parameters: list[str], span) -> None:
        if expected.name in parameters and not expected.args:
            previous = substitutions.get(expected.name)
            if previous is not None and previous != actual:
                raise LanFlowError(f"generic parameter {expected.name} inferred as both {previous} and {actual}", span)
            substitutions[expected.name] = actual
            return
        if expected.name == actual.name and len(expected.args) == len(actual.args):
            for left, right in zip(expected.args, actual.args):
                self._match_generic(left, right, substitutions, parameters, span)
            return
        self._require_same(expected, actual, span)

    def _substitute(self, type_obj: Type, substitutions: dict[str, Type]) -> Type:
        if type_obj.name in substitutions and not type_obj.args:
            return substitutions[type_obj.name]
        return Type(type_obj.name, tuple(self._substitute(arg, substitutions) for arg in type_obj.args))

    def _implements(self, type_obj: Type, interface_name: str) -> bool:
        return any(
            impl.interface_name == interface_name and impl.target_type.name == type_obj.name
            for impl in self.impls
        )

    def _require_effect(self, effect: str, span: Span) -> None:
        self.inferred_effects[self._owner].add(effect)
        self._validate_effect(self._owner, effect, self.current_effects, span)

    def _validate_effect(self, owner: int, effect: str, allowed: set[str] | None, span: Span) -> None:
        if allowed is not None and effect != "cpu" and effect not in allowed:
            self.effect_violations.add(owner)
            self.errors.append(LanFlowError(f"effect {effect} is not declared by the current function", span))

    def _call_effects(self, target: FunctionDecl | StageDecl | ExternDecl, span: Span) -> None:
        if isinstance(target, ExternDecl):
            for effect in target.effects:
                self._require_effect(effect, span)
            return
        if getattr(target, "is_async", False):
            self._require_effect("concurrency", span)
        self._calls.append((self._owner, id(target), span, self.current_effects))

    def _resolve_effects(self) -> None:
        # A callee may promise a wider contract than its implementation uses.
        # Keep those requirements separate from actual effects in the audit.
        required = {id(node): set(node.effects) | self.inferred_effects[id(node)]
                    for _, node in self.declarations}
        for graph in (self.inferred_effects, required):
            changed = True
            while changed:
                changed = False
                for caller, target, _, _ in self._calls:
                    if not graph[target] <= graph[caller]:
                        graph[caller].update(graph[target])
                        changed = True
        for caller, target, span, allowed in self._calls:
            for effect in sorted(required[target]):
                self._validate_effect(caller, effect, allowed, span)
