from dataclasses import dataclass, fields, is_dataclass

from .ast import (
    ArrayLiteral, AssignStmt, BinaryExpr, Block, BoolLiteral, BreakStmt, CallExpr,
    AsyncExpr, AwaitExpr, CastExpr, CharLiteral, DeferStmt, EnumDecl, FieldAssignStmt, FieldExpr, FloatLiteral, IfExpr, ImplDecl, IndexAssignStmt, IndexExpr, InterfaceDecl, LambdaExpr, MatchExpr, SelectStmt,
    ContinueStmt, DoWhileStmt, Expr, ExprStmt, ForStmt, FunctionDecl, IfStmt, IntLiteral,
    LetStmt, MapLiteral, MatchStmt, NameExpr, PipelineDecl, Program, RangeExpr, RecordDecl, RecordLiteral, ReturnStmt, SpawnStmt, StageDecl, StringLiteral, TupleLiteral,
    TryCatchStmt, TryExpr, TypeName,
    UnaryExpr, WhileStmt,
)
from .errors import LanFlowError


@dataclass(frozen=True)
class Type:
    name: str
    args: tuple["Type", ...] = ()

    def __str__(self) -> str:
        return self.name if not self.args else f"{self.name}<" + ", ".join(map(str, self.args)) + ">"


INT = Type("Int32")
UINT_TYPES = {Type("UInt8"), Type("UInt16"), Type("UInt32"), Type("UInt64")}
FLOAT = Type("Float64")
BOOL = Type("Bool")
TEXT = Type("Text")
CHAR = Type("Char")
UNIT = Type("Unit")
ANY = Type("Any")


def convert_type(type_name: TypeName) -> Type:
    return Type(type_name.name, tuple(convert_type(arg) for arg in type_name.args))


@dataclass
class Symbol:
    type: Type
    mutable: bool
    moved: bool = False


@dataclass
class FunctionType:
    params: tuple[Type, ...]
    result: Type


class TypeChecker:
    def __init__(self, program: Program):
        self.program = program
        self.functions: dict[str, FunctionDecl] = {fn.name: fn for fn in program.functions}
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

    def check(self) -> None:
        if "main" not in self.functions:
            self.errors.append(LanFlowError("program must define fn main()"))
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
        for fn in self.program.functions:
            for parameter, interface in fn.constraints:
                if parameter not in fn.type_params:
                    self.errors.append(LanFlowError(f"constraint uses unknown generic parameter {parameter}", fn.span))
                if interface not in self.interfaces:
                    self.errors.append(LanFlowError(f"constraint uses unknown interface {interface}", fn.span))
            self._function(fn)
        for impl in self.impls:
            for method in impl.methods:
                self._function(method)
        for stage in self.program.stages:
            self._stage(stage)
        if self.errors:
            raise self.errors[0]

    def _stage(self, stage: StageDecl) -> None:
        previous_return = self.current_return
        previous_effects = self.current_effects
        previous_loop_depth = self.loop_depth
        self.current_return = UNIT
        self.current_effects = set(stage.effects) if stage.effects else None
        self.loop_depth = 0
        env = {param.name: Symbol(self._convert_type(param.type_name), mutable=False) for param in stage.params}
        self._block(stage.body, env)
        self.current_return = previous_return
        self.current_effects = previous_effects
        self.loop_depth = previous_loop_depth

    def _function(self, fn: FunctionDecl) -> None:
        previous_effects = self.current_effects
        previous_loop_depth = self.loop_depth
        self.current_return = self._convert_type(fn.return_type)
        self.current_effects = set(fn.effects) if fn.effects else None
        self.loop_depth = 0
        env = {param.name: Symbol(self._convert_type(param.type_name), mutable=False) for param in fn.params}
        self._block(fn.body, env)
        self.current_effects = previous_effects
        self.loop_depth = previous_loop_depth

    def _block(self, block: Block, env: dict[str, Symbol]) -> None:
        for statement in block.statements:
            self._statement(statement, env)

    def _statement(self, statement, env: dict[str, Symbol]) -> None:
        if isinstance(statement, LetStmt):
            value_type = self._expr(statement.initializer, env)
            declared = self._convert_type(statement.type_name) if statement.type_name else value_type
            if declared in UINT_TYPES and value_type == INT:
                value = statement.initializer.value if isinstance(statement.initializer, IntLiteral) else None
                limit = {"UInt8": 2**8, "UInt16": 2**16, "UInt32": 2**32, "UInt64": 2**64}[declared.name]
                if value is not None and not 0 <= value < limit:
                    raise LanFlowError(f"integer literal out of range for {declared.name}", statement.span)
                value_type = declared
            self._require_same(declared, value_type, statement.span)
            if statement.name in env:
                raise LanFlowError(f"duplicate binding {statement.name}", statement.span)
            env[statement.name] = Symbol(declared, statement.mutable)
        elif isinstance(statement, AssignStmt):
            symbol = self._symbol(statement.name, env, statement.span)
            if not symbol.mutable:
                raise LanFlowError(f"cannot assign to immutable binding {statement.name}", statement.span)
            self._require_same(symbol.type, self._expr(statement.value, env), statement.span)
        elif isinstance(statement, FieldAssignStmt):
            if not isinstance(statement.target.target, NameExpr):
                raise LanFlowError("field assignment target must be a record binding", statement.span)
            symbol = self._symbol(statement.target.target.name, env, statement.span)
            if not symbol.mutable:
                raise LanFlowError(f"cannot assign to field of immutable binding {statement.target.target.name}", statement.span)
            field_type = self._expr(statement.target, env)
            self._require_same(field_type, self._expr(statement.value, env), statement.span)
        elif isinstance(statement, IndexAssignStmt):
            if not isinstance(statement.target.collection, NameExpr):
                raise LanFlowError("index assignment target must be an array or map binding", statement.span)
            symbol = self._symbol(statement.target.collection.name, env, statement.span)
            if not symbol.mutable:
                raise LanFlowError(f"cannot assign through immutable binding {statement.target.collection.name}", statement.span)
            element_type = self._expr(statement.target, env)
            self._require_same(element_type, self._expr(statement.value, env), statement.span)
        elif isinstance(statement, ExprStmt):
            self._expr(statement.expression, env)
        elif isinstance(statement, ReturnStmt):
            actual = UNIT if statement.value is None else self._expr(statement.value, env)
            self._require_same(self.current_return, actual, statement.span)
        elif isinstance(statement, IfStmt):
            self._require_same(BOOL, self._expr(statement.condition, env), statement.condition.span)
            self._block(statement.then_block, dict(env))
            if statement.else_block:
                self._block(statement.else_block, dict(env))
        elif isinstance(statement, WhileStmt):
            self._require_same(BOOL, self._expr(statement.condition, env), statement.condition.span)
            self.loop_depth += 1
            try:
                self._block(statement.body, dict(env))
            finally:
                self.loop_depth -= 1
        elif isinstance(statement, DoWhileStmt):
            self.loop_depth += 1
            try:
                self._block(statement.body, dict(env))
            finally:
                self.loop_depth -= 1
            self._require_same(BOOL, self._expr(statement.condition, env), statement.condition.span)
        elif isinstance(statement, MatchStmt):
            subject_type = self._expr(statement.subject, env)
            enum = self.enums.get(subject_type.name)
            if enum is None:
                raise LanFlowError("match subject must have an enum type", statement.subject.span)
            expected = {variant.name for variant in enum.variants}
            seen: set[str] = set()
            for enum_name, variant, body in statement.arms:
                if enum_name != enum.name:
                    raise LanFlowError(f"match arm uses {enum_name}, expected {enum.name}", statement.span)
                if variant not in expected:
                    raise LanFlowError(f"unknown variant {enum.name}.{variant}", statement.span)
                if variant in seen:
                    raise LanFlowError(f"duplicate match arm {enum.name}.{variant}", statement.span)
                seen.add(variant)
                self._block(body, dict(env))
            if seen != expected:
                missing = sorted(expected - seen)
                raise LanFlowError(f"non-exhaustive match, missing {missing}", statement.span)
        elif isinstance(statement, SelectStmt):
            self._require_effect("concurrency", statement.span)
            for case in statement.cases:
                value_type = self._select_receive_type(case.operation, env)
                case_env = dict(env)
                if case.binding:
                    case_env[case.binding] = Symbol(value_type, mutable=False)
                self._block(case.body, case_env)
            if statement.default_block:
                self._block(statement.default_block, dict(env))
        elif isinstance(statement, TryCatchStmt):
            self._block(statement.try_block, dict(env))
            catch_env = dict(env)
            catch_env[statement.error_name] = Symbol(TEXT, mutable=False)
            self._block(statement.catch_block, catch_env)
        elif isinstance(statement, DeferStmt):
            self._block(statement.body, dict(env))
        elif isinstance(statement, ForStmt):
            iterable = self._expr(statement.iterable, env)
            if iterable.name not in {"Array", "Range"} or len(iterable.args) != 1:
                raise LanFlowError("for-in expects Array<T> or Range<Int32>", statement.iterable.span)
            loop_env = dict(env)
            loop_env[statement.name] = Symbol(iterable.args[0], mutable=False)
            self.loop_depth += 1
            try:
                self._block(statement.body, loop_env)
            finally:
                self.loop_depth -= 1
        elif isinstance(statement, SpawnStmt):
            self._require_effect("concurrency", statement.span)
            for name in self._spawn_captures(statement.body):
                if name not in env:
                    continue
                symbol = self._symbol(name, env, statement.span)
                if symbol.mutable and symbol.type.name not in {"Channel", "Mutex", "Atomic"}:
                    raise LanFlowError(
                        f"spawn cannot capture mutable {name}: use Channel, Mutex, or Atomic",
                        statement.span,
                    )
            self._block(statement.body, dict(env))
        elif isinstance(statement, (BreakStmt, ContinueStmt)):
            if self.loop_depth == 0:
                keyword = "break" if isinstance(statement, BreakStmt) else "continue"
                raise LanFlowError(f"{keyword} is only valid inside a loop", statement.span)

    def _expr(self, expression: Expr, env: dict[str, Symbol]) -> Type:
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
        if isinstance(expression, CastExpr):
            source = self._expr(expression.operand, env)
            target = self._convert_type(expression.target_type)
            if source != target and {source, target} - {INT, FLOAT}:
                raise LanFlowError(f"unsupported cast from {source} to {target}", expression.span)
            return target
        if isinstance(expression, AsyncExpr):
            previous_return = self.current_return
            previous_effects = self.current_effects
            self.current_return = UNIT
            self.current_effects = None
            self._block(expression.body, dict(env))
            self.current_return = previous_return
            self.current_effects = previous_effects
            return Type("Future", (UNIT,))
        if isinstance(expression, AwaitExpr):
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
            then_type = self._expr(expression.then_expr, dict(env))
            else_type = self._expr(expression.else_expr, dict(env))
            self._require_same(then_type, else_type, expression.span)
            return then_type
        if isinstance(expression, MatchExpr):
            subject_type = self._expr(expression.subject, env)
            enum = self.enums.get(subject_type.name)
            if enum is None:
                raise LanFlowError("match expression subject must have an enum type", expression.subject.span)
            expected = {variant.name for variant in enum.variants}
            seen: set[str] = set()
            result_type = None
            for enum_name, variant, branch in expression.arms:
                if enum_name != enum.name or variant not in expected or variant in seen:
                    raise LanFlowError(f"invalid match expression arm {enum_name}.{variant}", expression.span)
                seen.add(variant)
                branch_type = self._expr(branch, dict(env))
                if result_type is None:
                    result_type = branch_type
                else:
                    self._require_same(result_type, branch_type, branch.span)
            if seen != expected:
                raise LanFlowError(f"non-exhaustive match expression, missing {sorted(expected - seen)}", expression.span)
            return result_type or UNIT
        if isinstance(expression, NameExpr):
            symbol = self._symbol(expression.name, env, expression.span)
            if symbol.moved:
                raise LanFlowError(f"use of moved binding {expression.name}", expression.span)
            return symbol.type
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
                self._require_same(collection.args[0], self._expr(expression.index, env), expression.index.span)
                return collection.args[1]
            raise LanFlowError("indexing expects Array<T>, Tuple<...>, or Map<K,V>", expression.collection.span)
        if isinstance(expression, RecordLiteral):
            record = self.records.get(expression.record_name)
            if record is None:
                raise LanFlowError(f"unknown record {expression.record_name}", expression.span)
            expected = {field.name: self._convert_type(field.type_name) for field in record.fields}
            provided = {name: value for name, value in expression.fields}
            if len(provided) != len(expression.fields):
                raise LanFlowError(f"duplicate field in {expression.record_name} literal", expression.span)
            if set(provided) != set(expected):
                missing = sorted(set(expected) - set(provided))
                extra = sorted(set(provided) - set(expected))
                detail = f"missing {missing}" if missing else f"unknown {extra}"
                raise LanFlowError(f"invalid fields for {expression.record_name}: {detail}", expression.span)
            for name, value in expression.fields:
                self._require_same(expected[name], self._expr(value, env), value.span)
            return Type(expression.record_name)
        if isinstance(expression, FieldExpr):
            if isinstance(expression.target, NameExpr) and expression.target.name in self.enums:
                enum = self.enums[expression.target.name]
                if expression.field_name not in {variant.name for variant in enum.variants}:
                    raise LanFlowError(f"enum {enum.name} has no variant {expression.field_name}", expression.span)
                return Type(enum.name)
            record_type = self._expr(expression.target, env)
            record = self.records.get(record_type.name)
            if record is None:
                raise LanFlowError(f"field access expects a record, got {record_type}", expression.span)
            for field in record.fields:
                if field.name == expression.field_name:
                    return self._convert_type(field.type_name)
            raise LanFlowError(f"record {record_type.name} has no field {expression.field_name}", expression.span)
        if isinstance(expression, LambdaExpr):
            previous_return = self.current_return
            previous_loop_depth = self.loop_depth
            result = self._convert_type(expression.return_type)
            self.current_return = result
            self.loop_depth = 0
            lambda_env = dict(env)
            param_types: list[Type] = []
            for param in expression.params:
                param_type = self._convert_type(param.type_name)
                param_types.append(param_type)
                if param.name in lambda_env:
                    raise LanFlowError(f"duplicate lambda parameter {param.name}", param.span)
                lambda_env[param.name] = Symbol(param_type, mutable=False)
            self._block(expression.body, lambda_env)
            self.current_return = previous_return
            self.loop_depth = previous_loop_depth
            return Type("Fn", tuple(param_types) + (result,))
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
                right = left
            if right in UINT_TYPES and left == INT and isinstance(expression.left, IntLiteral) and expression.left.value >= 0:
                left = right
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

    def _call(self, expression: CallExpr, env: dict[str, Symbol]) -> Type:
        if isinstance(expression.callee, FieldExpr):
            receiver_type = self._expr(expression.callee.target, env)
            method = self.methods.get((receiver_type.name, expression.callee.field_name))
            if method is None:
                raise LanFlowError(f"no method {expression.callee.field_name} for {receiver_type}", expression.span)
            actuals = [receiver_type] + [self._expr(argument, env) for argument in expression.arguments]
            if len(actuals) != len(method.params):
                raise LanFlowError(f"{expression.callee.field_name} expects {len(method.params) - 1} arguments", expression.span)
            for param, actual in zip(method.params, actuals):
                self._require_same(self._convert_type(param.type_name), actual, expression.span)
            return self._convert_type(method.return_type)
        if not isinstance(expression.callee, NameExpr):
            callee_type = self._expr(expression.callee, env)
            if callee_type.name != "Fn" or len(callee_type.args) < 1:
                raise LanFlowError("call target must have a function type", expression.span)
            params, result = callee_type.args[:-1], callee_type.args[-1]
            if len(expression.arguments) != len(params):
                raise LanFlowError(f"function expects {len(params)} arguments", expression.span)
            for expected, argument in zip(params, expression.arguments):
                self._require_same(expected, self._expr(argument, env), argument.span)
            return result
        name = expression.callee.name
        builtin = {
            "print": FunctionType((ANY,), UNIT),
            "channel": FunctionType((INT,), Type("Channel", (ANY,))),
            "send": FunctionType((Type("Channel", (ANY,)), ANY), UNIT),
            "recv": FunctionType((Type("Channel", (ANY,)),), ANY),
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
            "atomic": FunctionType((ANY,), Type("Atomic", (ANY,))),
            "atomic_load": FunctionType((Type("Atomic", (ANY,)),), ANY),
            "atomic_store": FunctionType((Type("Atomic", (ANY,)), ANY), UNIT),
            "file_cap": FunctionType((), Type("FileCap")),
            "read_file": FunctionType((Type("FileCap"), TEXT), Type("Result", (TEXT, TEXT))),
            "map_get": FunctionType((Type("Map", (ANY, ANY)), ANY), Type("Option", (ANY,))),
            "map_contains": FunctionType((Type("Map", (ANY, ANY)), ANY), BOOL),
        }
        if name in builtin:
            builtin_effects = {
                "print": "io",
                "channel": "concurrency",
                "send": "concurrency",
                "recv": "concurrency",
                "select": "concurrency",
                "close": "concurrency",
                "lock": "concurrency",
                "unlock": "concurrency",
                "atomic": "concurrency",
                "atomic_load": "concurrency",
                "atomic_store": "concurrency",
                "read_file": "io",
            }
            if name in builtin_effects:
                self._require_effect(builtin_effects[name], expression.span)
            signature = builtin[name]
            if len(expression.arguments) != len(signature.params):
                raise LanFlowError(f"{name} expects {len(signature.params)} arguments", expression.span)
            actuals = [self._expr(arg, env) for arg in expression.arguments]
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
            if name == "send" and isinstance(expression.arguments[1], NameExpr):
                symbol = self._symbol(expression.arguments[1].name, env, expression.arguments[1].span)
                if not symbol.mutable and symbol.type.name not in {"Array", "Text"}:
                    pass
                symbol.moved = True
            return signature.result
        fn = self.functions.get(name)
        if fn is None and name in env:
            callable_type = env[name].type
            if callable_type.name != "Fn" or len(callable_type.args) < 1:
                raise LanFlowError(f"binding {name} is not callable", expression.span)
            params, result = callable_type.args[:-1], callable_type.args[-1]
            if len(expression.arguments) != len(params):
                raise LanFlowError(f"function expects {len(params)} arguments", expression.span)
            for expected, argument in zip(params, expression.arguments):
                self._require_same(expected, self._expr(argument, env), argument.span)
            return result
        if fn is None:
            raise LanFlowError(f"unknown function {name}", expression.span)
        for effect in fn.effects:
            self._require_effect(effect, expression.span)
        if len(expression.arguments) != len(fn.params):
            raise LanFlowError(f"{name} expects {len(fn.params)} arguments", expression.span)
        actuals = [self._expr(argument, env) for argument in expression.arguments]
        substitutions: dict[str, Type] = {}
        for param, actual in zip(fn.params, actuals):
            self._match_generic(self._convert_type(param.type_name), actual, substitutions, fn.type_params, expression.span)
        for param, actual in zip(fn.params, actuals):
            expected = self._substitute(self._convert_type(param.type_name), substitutions)
            self._require_same(expected, actual, expression.span)
        for parameter, interface in fn.constraints:
            actual = substitutions.get(parameter)
            if actual is None:
                raise LanFlowError(f"cannot infer constrained generic parameter {parameter}", expression.span)
            if not self._implements(actual, interface):
                raise LanFlowError(f"type {actual} does not implement {interface}", expression.span)
        return self._substitute(self._convert_type(fn.return_type), substitutions)

    def _select_receive_type(self, operation: Expr, env: dict[str, Symbol]) -> Type:
        if not isinstance(operation, CallExpr) or not isinstance(operation.callee, NameExpr):
            raise LanFlowError("select case must receive with recv(channel)", operation.span)
        if operation.callee.name != "recv" or len(operation.arguments) != 1:
            raise LanFlowError("select case must use recv(channel)", operation.span)
        channel_type = self._expr(operation.arguments[0], env)
        if channel_type.name != "Channel" or len(channel_type.args) != 1:
            raise LanFlowError("select case recv expects Channel<T>", operation.span)
        return channel_type.args[0]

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

    def _require_effect(self, effect: str, span) -> None:
        if self.current_effects is not None and effect not in self.current_effects:
            raise LanFlowError(f"effect {effect} is not declared by the current function", span)
