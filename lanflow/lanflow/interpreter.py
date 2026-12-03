from __future__ import annotations

import queue
import threading
from pathlib import Path
from dataclasses import dataclass

from .ast import (
    ArrayLiteral, AssignStmt, BinaryExpr, Block, BoolLiteral, BreakStmt, CallExpr,
    AsyncExpr, AwaitExpr, CastExpr, CharLiteral, DeferStmt, FieldAssignStmt, FieldExpr, FloatLiteral, IfExpr, IndexAssignStmt, IndexExpr, LambdaExpr, MapLiteral, MatchExpr, MatchStmt, RecordLiteral, SelectStmt,
    ContinueStmt, DoWhileStmt, ExprStmt, ForStmt, IfStmt, IntLiteral, LetStmt, NameExpr, RangeExpr,
    ReturnStmt, SpawnStmt, StringLiteral, TryCatchStmt, TryExpr, TupleLiteral, UnaryExpr, WhileStmt,
)
from .errors import LanFlowError


class Channel:
    def __init__(self, capacity: int):
        if capacity <= 0:
            raise LanFlowError("channel capacity must be positive")
        self._queue: queue.Queue = queue.Queue(maxsize=capacity)
        self._closed = False
        self._lock = threading.Lock()

    def send(self, value) -> None:
        with self._lock:
            if self._closed:
                raise LanFlowError("send on closed channel")
        self._queue.put(value)

    def recv(self):
        while True:
            with self._lock:
                closed = self._closed
            if closed and self._queue.empty():
                return None
            try:
                return self._queue.get(timeout=0.05)
            except queue.Empty:
                continue

    def try_recv(self):
        try:
            return True, self._queue.get_nowait()
        except queue.Empty:
            return False, None

    def close(self) -> None:
        with self._lock:
            self._closed = True


class MutexValue:
    def __init__(self, value):
        self.value = value
        self.lock = threading.RLock()


class AtomicValue:
    def __init__(self, value):
        self.value = value
        self.lock = threading.Lock()


@dataclass(frozen=True)
class CapabilityValue:
    name: str


class FutureValue:
    def __init__(self, body, env, interpreter):
        self._done = threading.Event()
        self.value = None
        self.error = None

        def run():
            try:
                interpreter._block(body, Environment(env))
            except ReturnSignal as signal:
                self.value = signal.value
            except LanFlowError as error:
                self.error = error
            finally:
                self._done.set()

        threading.Thread(target=run, daemon=True).start()

    def await_value(self):
        self._done.wait()
        if self.error:
            raise self.error
        return self.value


@dataclass
class Cell:
    value: object
    moved: bool = False


@dataclass
class RecordValue:
    name: str
    fields: dict[str, object]


@dataclass(frozen=True)
class EnumValue:
    name: str
    variant: str


@dataclass(frozen=True)
class OptionValue:
    present: bool
    value: object = None


@dataclass(frozen=True)
class ResultValue:
    success: bool
    value: object


@dataclass
class FunctionValue:
    params: list
    body: Block
    closure: "Environment"


class ReturnSignal(Exception):
    def __init__(self, value):
        self.value = value


class PropagateResult(Exception):
    """Internal control signal used by the ``?`` operator."""

    def __init__(self, result: ResultValue):
        self.result = result


class BreakSignal(Exception):
    pass


class ContinueSignal(Exception):
    pass


class Environment:
    def __init__(self, parent: Environment | None = None):
        self.parent = parent
        self.values: dict[str, Cell] = {}

    def define(self, name: str, value) -> None:
        self.values[name] = Cell(value)

    def find(self, name: str) -> Cell:
        if name in self.values:
            return self.values[name]
        if self.parent:
            return self.parent.find(name)
        raise LanFlowError(f"unknown binding {name}")


class Interpreter:
    def __init__(self, program):
        self.program = {fn.name: fn for fn in program.functions}
        self.enums = {enum.name: enum for enum in program.enums}
        self.methods = {
            (impl.target_type.name, method.name): method
            for impl in program.impls for method in impl.methods
        }
        self.threads: list[threading.Thread] = []
        self._select_cursors: dict[tuple[int, ...], int] = {}

    def _poll_channels(self, channels: list[Channel]):
        if not channels:
            return False, None, None
        key = tuple(id(channel) for channel in channels)
        start = self._select_cursors.get(key, 0) % len(channels)
        for offset in range(len(channels)):
            index = (start + offset) % len(channels)
            present, value = channels[index].try_recv()
            if present:
                self._select_cursors[key] = (index + 1) % len(channels)
                return True, value, index
        return False, None, None

    def run(self) -> int:
        if "main" not in self.program:
            raise LanFlowError("program must define fn main()")
        result = self._call("main", [])
        for thread in self.threads:
            thread.join()
        return 0 if result is None else result

    def _call(self, name: str, arguments: list[object]):
        if name == "print":
            print(arguments[0])
            return None
        if name == "channel":
            return Channel(int(arguments[0]))
        if name == "send":
            arguments[0].send(arguments[1])
            return None
        if name == "recv":
            return arguments[0].recv()
        if name == "select":
            channels = arguments[0] if isinstance(arguments[0], list) else [arguments[0]]
            if not channels or any(not isinstance(channel, Channel) for channel in channels):
                raise LanFlowError("select expects Channel<T> or Array<Channel<T>>")
            present, value, _ = self._poll_channels(channels)
            if present:
                return OptionValue(True, value)
            return OptionValue(False)
        if name == "close":
            arguments[0].close()
            return None
        if name == "len":
            return len(arguments[0])
        if name == "some":
            return OptionValue(True, arguments[0])
        if name == "none":
            return OptionValue(False)
        if name == "ok":
            return ResultValue(True, arguments[0])
        if name == "err":
            return ResultValue(False, arguments[0])
        if name == "is_some":
            return isinstance(arguments[0], OptionValue) and arguments[0].present
        if name == "is_ok":
            return isinstance(arguments[0], ResultValue) and arguments[0].success
        if name == "unwrap":
            value = arguments[0]
            if isinstance(value, OptionValue):
                if value.present:
                    return value.value
                raise LanFlowError("unwrap called on none")
            if isinstance(value, ResultValue):
                if value.success:
                    return value.value
                raise LanFlowError(f"unwrap called on err: {value.value}")
            raise LanFlowError("unwrap expects Option<T> or Result<T, E>")
        if name == "mutex":
            return MutexValue(arguments[0])
        if name == "lock":
            if not isinstance(arguments[0], MutexValue):
                raise LanFlowError("lock expects Mutex<T>")
            arguments[0].lock.acquire()
            return None
        if name == "unlock":
            if not isinstance(arguments[0], MutexValue):
                raise LanFlowError("unlock expects Mutex<T>")
            arguments[0].lock.release()
            return None
        if name == "atomic":
            return AtomicValue(arguments[0])
        if name == "atomic_load":
            if not isinstance(arguments[0], AtomicValue):
                raise LanFlowError("atomic_load expects Atomic<T>")
            with arguments[0].lock:
                return arguments[0].value
        if name == "atomic_store":
            if not isinstance(arguments[0], AtomicValue):
                raise LanFlowError("atomic_store expects Atomic<T>")
            with arguments[0].lock:
                arguments[0].value = arguments[1]
            return None
        if name == "file_cap":
            return CapabilityValue("FileCap")
        if name == "read_file":
            if not isinstance(arguments[0], CapabilityValue) or arguments[0].name != "FileCap":
                raise LanFlowError("read_file requires FileCap")
            try:
                return ResultValue(True, Path(str(arguments[1])).read_text(encoding="utf-8"))
            except OSError as error:
                return ResultValue(False, str(error))
        if name == "map_get":
            if not isinstance(arguments[0], dict):
                raise LanFlowError("map_get expects Map<K,V>")
            return OptionValue(True, arguments[0][arguments[1]]) if arguments[1] in arguments[0] else OptionValue(False)
        if name == "map_contains":
            if not isinstance(arguments[0], dict):
                raise LanFlowError("map_contains expects Map<K,V>")
            return arguments[1] in arguments[0]
        fn = self.program.get(name)
        if fn is None:
            raise LanFlowError(f"unknown function {name}")
        env = Environment()
        for parameter, argument in zip(fn.params, arguments):
            env.define(parameter.name, argument)
        try:
            self._block(fn.body, env)
        except ReturnSignal as signal:
            return signal.value
        except PropagateResult as signal:
            return signal.result
        return None

    def _block(self, block: Block, env: Environment) -> None:
        deferred: list[Block] = []
        try:
            for statement in block.statements:
                if isinstance(statement, DeferStmt):
                    deferred.append(statement.body)
                else:
                    self._statement(statement, env)
        finally:
            for body in reversed(deferred):
                self._block(body, env)

    def _statement(self, statement, env: Environment) -> None:
        if isinstance(statement, LetStmt):
            value = self._expr(statement.initializer, env)
            if statement.type_name and statement.type_name.name.startswith("UInt"):
                limits = {"UInt8": 2**8, "UInt16": 2**16, "UInt32": 2**32, "UInt64": 2**64}
                limit = limits.get(statement.type_name.name)
                if limit is None or not isinstance(value, int) or not 0 <= value < limit:
                    raise LanFlowError(f"value out of range for {statement.type_name.name}", statement.span)
            env.define(statement.name, value)
        elif isinstance(statement, AssignStmt):
            cell = env.find(statement.name)
            if cell.moved:
                raise LanFlowError(f"use of moved binding {statement.name}", statement.span)
            cell.value = self._expr(statement.value, env)
        elif isinstance(statement, FieldAssignStmt):
            if not isinstance(statement.target.target, NameExpr):
                raise LanFlowError("field assignment target must be a record binding", statement.span)
            cell = env.find(statement.target.target.name)
            if cell.moved:
                raise LanFlowError(f"use of moved binding {statement.target.target.name}", statement.span)
            record = cell.value
            if not isinstance(record, RecordValue):
                raise LanFlowError("field assignment target is not a record", statement.span)
            if statement.target.field_name not in record.fields:
                raise LanFlowError(f"record {record.name} has no field {statement.target.field_name}", statement.span)
            record.fields[statement.target.field_name] = self._expr(statement.value, env)
        elif isinstance(statement, IndexAssignStmt):
            if not isinstance(statement.target.collection, NameExpr):
                raise LanFlowError("index assignment target must be an array or map binding", statement.span)
            cell = env.find(statement.target.collection.name)
            index = self._expr(statement.target.index, env)
            if cell.moved:
                raise LanFlowError(f"use of moved binding {statement.target.collection.name}", statement.span)
            if isinstance(cell.value, dict):
                cell.value[index] = self._expr(statement.value, env)
            else:
                if not isinstance(index, int) or isinstance(index, bool) or index < 0 or index >= len(cell.value):
                    raise LanFlowError(f"index out of bounds: {index}", statement.span)
                cell.value[index] = self._expr(statement.value, env)
        elif isinstance(statement, ExprStmt):
            self._expr(statement.expression, env)
        elif isinstance(statement, ReturnStmt):
            raise ReturnSignal(None if statement.value is None else self._expr(statement.value, env))
        elif isinstance(statement, IfStmt):
            if self._expr(statement.condition, env):
                self._block(statement.then_block, Environment(env))
            elif statement.else_block:
                self._block(statement.else_block, Environment(env))
        elif isinstance(statement, WhileStmt):
            while self._expr(statement.condition, env):
                try:
                    self._block(statement.body, Environment(env))
                except BreakSignal:
                    break
                except ContinueSignal:
                    continue
        elif isinstance(statement, DoWhileStmt):
            while True:
                try:
                    self._block(statement.body, Environment(env))
                except BreakSignal:
                    break
                except ContinueSignal:
                    pass
                if not self._expr(statement.condition, env):
                    break
        elif isinstance(statement, MatchStmt):
            value = self._expr(statement.subject, env)
            if not isinstance(value, EnumValue):
                raise LanFlowError("match subject is not an enum value", statement.span)
            for enum_name, variant, body in statement.arms:
                if value.name == enum_name and value.variant == variant:
                    self._block(body, Environment(env))
                    break
        elif isinstance(statement, SelectStmt):
            cases = []
            for case in statement.cases:
                operation = case.operation
                if (not isinstance(operation, CallExpr)
                        or not isinstance(operation.callee, NameExpr)
                        or operation.callee.name != "recv"
                        or len(operation.arguments) != 1):
                    raise LanFlowError("select case must receive with recv(channel)", statement.span)
                channel = self._expr(operation.arguments[0], env)
                if not isinstance(channel, Channel):
                    raise LanFlowError("select case recv expects Channel<T>", statement.span)
                cases.append((case, channel))
            present, value, index = self._poll_channels([channel for _, channel in cases])
            if present:
                case = cases[index][0]
                case_env = Environment(env)
                if case.binding:
                    case_env.define(case.binding, value)
                self._block(case.body, case_env)
                return
            if statement.default_block:
                self._block(statement.default_block, Environment(env))
        elif isinstance(statement, TryCatchStmt):
            try:
                self._block(statement.try_block, Environment(env))
            except LanFlowError as error:
                catch_env = Environment(env)
                catch_env.define(statement.error_name, str(error))
                self._block(statement.catch_block, catch_env)
        elif isinstance(statement, ForStmt):
            for value in self._expr(statement.iterable, env):
                child = Environment(env)
                child.define(statement.name, value)
                try:
                    self._block(statement.body, child)
                except BreakSignal:
                    break
                except ContinueSignal:
                    continue
        elif isinstance(statement, SpawnStmt):
            child = Environment(env)
            thread = threading.Thread(target=self._block, args=(statement.body, child), daemon=True)
            self.threads.append(thread)
            thread.start()
        elif isinstance(statement, BreakStmt):
            raise BreakSignal()
        elif isinstance(statement, ContinueStmt):
            raise ContinueSignal()

    def _expr(self, expression, env: Environment):
        if isinstance(expression, IntLiteral):
            return expression.value
        if isinstance(expression, FloatLiteral):
            return expression.value
        if isinstance(expression, StringLiteral):
            return expression.value
        if isinstance(expression, CharLiteral):
            return expression.value
        if isinstance(expression, CastExpr):
            value = self._expr(expression.operand, env)
            if expression.target_type.name == "Float64":
                return float(value)
            if expression.target_type.name == "Int32":
                return int(value)
            return value
        if isinstance(expression, AsyncExpr):
            return FutureValue(expression.body, env, self)
        if isinstance(expression, AwaitExpr):
            future = self._expr(expression.operand, env)
            if not isinstance(future, FutureValue):
                raise LanFlowError("await expects Future<T>", expression.span)
            return future.await_value()
        if isinstance(expression, TryExpr):
            result = self._expr(expression.operand, env)
            if not isinstance(result, ResultValue):
                raise LanFlowError("? expects Result<T, E>", expression.span)
            if not result.success:
                raise PropagateResult(result)
            return result.value
        if isinstance(expression, IfExpr):
            branch = expression.then_expr if self._expr(expression.condition, env) else expression.else_expr
            return self._expr(branch, Environment(env))
        if isinstance(expression, MatchExpr):
            value = self._expr(expression.subject, env)
            if not isinstance(value, EnumValue):
                raise LanFlowError("match expression subject is not an enum value", expression.span)
            for enum_name, variant, branch in expression.arms:
                if value.name == enum_name and value.variant == variant:
                    return self._expr(branch, Environment(env))
            raise LanFlowError("no match expression arm selected", expression.span)
        if isinstance(expression, BoolLiteral):
            return expression.value
        if isinstance(expression, NameExpr):
            cell = env.find(expression.name)
            if cell.moved:
                raise LanFlowError(f"use of moved binding {expression.name}", expression.span)
            return cell.value
        if isinstance(expression, ArrayLiteral):
            return [self._expr(element, env) for element in expression.elements]
        if isinstance(expression, TupleLiteral):
            return tuple(self._expr(element, env) for element in expression.elements)
        if isinstance(expression, MapLiteral):
            return {
                self._expr(key, env): self._expr(value, env)
                for key, value in expression.entries
            }
        if isinstance(expression, RangeExpr):
            return range(self._expr(expression.start, env), self._expr(expression.end, env))
        if isinstance(expression, IndexExpr):
            collection = self._expr(expression.collection, env)
            index = self._expr(expression.index, env)
            if isinstance(collection, dict):
                try:
                    return collection[index]
                except KeyError as exc:
                    raise LanFlowError(f"map key not found: {index}", expression.span) from exc
            if not isinstance(index, int) or isinstance(index, bool) or index < 0:
                raise LanFlowError(f"index must be a non-negative Int32: {index}", expression.span)
            try:
                return collection[index]
            except (IndexError, TypeError) as exc:
                raise LanFlowError(f"index out of bounds: {index}", expression.span) from exc
        if isinstance(expression, RecordLiteral):
            return RecordValue(expression.record_name, {
                name: self._expr(value, env) for name, value in expression.fields
            })
        if isinstance(expression, FieldExpr):
            if isinstance(expression.target, NameExpr) and expression.target.name in self.enums:
                return EnumValue(expression.target.name, expression.field_name)
            record = self._expr(expression.target, env)
            if not isinstance(record, RecordValue):
                raise LanFlowError("field access expects a record", expression.span)
            if expression.field_name not in record.fields:
                raise LanFlowError(f"record {record.name} has no field {expression.field_name}", expression.span)
            return record.fields[expression.field_name]
        if isinstance(expression, LambdaExpr):
            return FunctionValue(expression.params, expression.body, env)
        if isinstance(expression, UnaryExpr):
            value = self._expr(expression.operand, env)
            return -value if expression.operator == "-" else not value
        if isinstance(expression, BinaryExpr):
            return self._binary(expression.operator, expression.left, expression.right, env)
        if isinstance(expression, CallExpr):
            args = []
            for index, argument in enumerate(expression.arguments):
                value = self._expr(argument, env)
                if (isinstance(expression.callee, NameExpr)
                        and expression.callee.name == "send"
                        and index == 1 and isinstance(argument, NameExpr)):
                    env.find(argument.name).moved = True
                args.append(value)
            if isinstance(expression.callee, FieldExpr):
                receiver = self._expr(expression.callee.target, env)
                type_name = receiver.name if isinstance(receiver, RecordValue) else None
                method = self.methods.get((type_name, expression.callee.field_name))
                if method is None:
                    raise LanFlowError(f"no method {expression.callee.field_name} for {type_name}", expression.span)
                return self._call_method(method, [receiver, *args])
            if isinstance(expression.callee, NameExpr):
                if (expression.callee.name in self.program
                        or expression.callee.name in {"print", "channel", "send", "recv", "select", "close", "len", "some", "none", "ok", "err", "is_some", "is_ok", "unwrap", "mutex", "lock", "unlock", "atomic", "atomic_load", "atomic_store", "file_cap", "read_file", "map_get", "map_contains"}):
                    return self._call(expression.callee.name, args)
                callee = self._expr(expression.callee, env)
                if isinstance(callee, FunctionValue):
                    return self._call_function_value(callee, args)
                raise LanFlowError("call target is not callable", expression.span)
            callee = self._expr(expression.callee, env)
            if not isinstance(callee, FunctionValue):
                raise LanFlowError("call target is not callable", expression.span)
            return self._call_function_value(callee, args)
        raise LanFlowError("unsupported expression", expression.span)

    def _call_function_value(self, function: FunctionValue, arguments: list[object]):
        if len(function.params) != len(arguments):
            raise LanFlowError(f"function expects {len(function.params)} arguments")
        env = Environment(function.closure)
        for parameter, argument in zip(function.params, arguments):
            env.define(parameter.name, argument)
        try:
            self._block(function.body, env)
        except ReturnSignal as signal:
            return signal.value
        except PropagateResult as signal:
            return signal.result
        return None

    def _call_method(self, method, arguments: list[object]):
        if len(method.params) != len(arguments):
            raise LanFlowError(f"method {method.name} expects {len(method.params) - 1} arguments")
        env = Environment()
        for parameter, argument in zip(method.params, arguments):
            env.define(parameter.name, argument)
        try:
            self._block(method.body, env)
        except ReturnSignal as signal:
            return signal.value
        except PropagateResult as signal:
            return signal.result
        return None

    def _binary(self, operator: str, left, right, env: Environment):
        left_value = self._expr(left, env)
        if operator == "&&" and not left_value:
            return False
        if operator == "||" and left_value:
            return True
        right_value = self._expr(right, env)
        return {
            "+": lambda: left_value + right_value,
            "-": lambda: left_value - right_value,
            "*": lambda: left_value * right_value,
            "/": lambda: left_value // right_value if isinstance(left_value, int) and isinstance(right_value, int) else left_value / right_value,
            "%": lambda: left_value % right_value,
            "<": lambda: left_value < right_value,
            "<=": lambda: left_value <= right_value,
            ">": lambda: left_value > right_value,
            ">=": lambda: left_value >= right_value,
            "==": lambda: left_value == right_value,
            "!=": lambda: left_value != right_value,
            "&&": lambda: bool(left_value and right_value),
            "||": lambda: bool(left_value or right_value),
            "&": lambda: left_value & right_value,
            "|": lambda: left_value | right_value,
            "^": lambda: left_value ^ right_value,
            "<<": lambda: left_value << right_value,
            ">>": lambda: left_value >> right_value,
        }[operator]()
