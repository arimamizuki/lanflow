from __future__ import annotations

from collections import deque
import random
import threading
import importlib
import os
import socket
import time
from pathlib import Path
from dataclasses import dataclass

from .ast import (
    ArrayLiteral, AssignStmt, BinaryExpr, Block, BoolLiteral, BreakStmt, CallExpr,
    AsyncExpr, AwaitExpr, CastExpr, CharLiteral, ComptimeExpr, DeferStmt, FieldAssignStmt, FieldExpr, FloatLiteral, IfExpr, IndexAssignStmt, IndexExpr, LambdaExpr, MapLiteral, MatchExpr, MatchStmt, RecordLiteral, SelectStmt,
    ContinueStmt, DoWhileStmt, ExprStmt, ForStmt, IfStmt, IntLiteral, LetStmt, NameExpr, RangeExpr,
    ReturnStmt, SpawnStmt, StringLiteral, TryCatchStmt, TryExpr, TupleLiteral, UnaryExpr, WhileStmt,
    BorrowExpr, DerefExpr, DerefAssignStmt,
)
from .errors import LanFlowError
from .numeric import UINT_BITS, divide, remainder, scalar_cast
from .typesys import INT
from .fastvm import CompiledFunction, try_compile_function


class Channel:
    def __init__(self, capacity: int):
        if capacity < 0:
            raise LanFlowError("negative channel capacity")
        self._capacity = capacity
        self._received = 0
        self._items: deque = deque()
        self._closed = False
        self._cond = threading.Condition()
        self._selectors: set[threading.Event] = set()

    def register_select(self, event: threading.Event) -> None:
        with self._cond:
            self._selectors.add(event)

    def unregister_select(self, event: threading.Event) -> None:
        with self._cond:
            self._selectors.discard(event)

    def send(self, value) -> None:
        with self._cond:
            # A zero-capacity channel offers one value to receivers. The
            # sender remains blocked until that particular offer is taken.
            while len(self._items) >= (self._capacity or 1):
                if self._closed:
                    raise LanFlowError("send on closed channel")
                self._cond.wait()
            if self._closed:
                raise LanFlowError("send on closed channel")
            before = self._received
            self._items.append(value)
            self._cond.notify_all()
            for event in self._selectors:
                event.set()
            if not self._capacity:
                while self._received == before and not self._closed:
                    self._cond.wait()
                if self._received == before:
                    raise LanFlowError("send on closed channel")

    def _take_locked(self):
        value = self._items.popleft()
        self._received += 1
        self._cond.notify_all()
        return value

    def recv(self):
        with self._cond:
            while not self._items:
                if self._closed:
                    return None
                self._cond.wait()
            return self._take_locked()

    def try_recv(self):
        with self._cond:
            if not self._items:
                return False, None
            return True, self._take_locked()

    def close(self) -> None:
        with self._cond:
            self._closed = True
            if not self._capacity:
                self._items.clear()
            self._cond.notify_all()

    def recv_cancel(self, token: "CancelToken"):
        with self._cond:
            if self._items:
                return OptionValue(True, self._take_locked())
            if token.event.is_set() or self._closed:
                return OptionValue(False)
        token.register(self._cond)
        try:
            with self._cond:
                while not self._items:
                    if token.event.is_set() or self._closed:
                        return OptionValue(False)
                    self._cond.wait()
                return OptionValue(True, self._take_locked())
        finally:
            token.unregister(self._cond)


class MutexValue:
    def __init__(self, value):
        self.value = value
        self.lock = threading.RLock()


class AtomicValue:
    def __init__(self, value):
        self.value = value
        self.lock = threading.Lock()


class CancelToken:
    def __init__(self):
        self.event = threading.Event()
        self._lock = threading.Lock()
        self._waiters: list[threading.Condition] = []

    def register(self, cond: threading.Condition) -> None:
        with self._lock:
            if not self.event.is_set():
                self._waiters.append(cond)

    def unregister(self, cond: threading.Condition) -> None:
        with self._lock:
            self._waiters = [c for c in self._waiters if c is not cond]

    def trigger(self) -> None:
        with self._lock:
            self.event.set()
            waiters = list(self._waiters)
            self._waiters.clear()
        for cond in waiters:
            with cond:
                cond.notify_all()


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
            except PropagateResult as signal:
                self.value = signal.result
            except LanFlowError as error:
                self.error = error
            finally:
                self._done.set()

        interpreter._start_thread(run)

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
class RefValue:
    target: object
    field: object = None
    mutable: bool = False


@dataclass
class RecordValue:
    name: str
    fields: dict[str, object]


def _binding_value(value):
    """Record slots are values. Explicit references and container handles stay shared."""
    if isinstance(value, RecordValue):
        return RecordValue(value.name, {k: _binding_value(v) for k, v in value.fields.items()})
    return value


@dataclass(frozen=True)
class EnumValue:
    enum_name: str
    variant: str
    fields: tuple[object, ...] = ()

    @property
    def name(self) -> str:
        return self.enum_name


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
        self.values[name] = Cell(_binding_value(value))

    def capture(self, node) -> Environment:
        captured = Environment()
        for name, _ in node.captured_vars:
            cell = self.find(name)
            captured.values[name] = Cell(_binding_value(cell.value), cell.moved)
        return captured

    def find(self, name: str) -> Cell:
        if name in self.values:
            return self.values[name]
        if self.parent:
            return self.parent.find(name)
        raise LanFlowError(f"unknown binding {name}")


class Interpreter:
    def __init__(self, program, seed: int | None = None):
        self._started = time.monotonic_ns()
        self._sockets: dict[int, socket.socket] = {}
        self._next_socket = 1
        self._socket_lock = threading.Lock()
        self.program = {fn.name: fn for fn in program.functions}
        self.stages = {stage.name: stage for stage in getattr(program, "stages", [])}
        self.pipelines = {pipeline.name: pipeline for pipeline in getattr(program, "pipelines", [])}
        self._rng = random.Random(seed) if seed is not None else None
        self.externs = {ext.name: ext for ext in getattr(program, "externs", [])}
        self.enums = {enum.name: enum for enum in program.enums}
        self.methods = {
            (impl.target_type.name, method.name): method
            for impl in program.impls for method in impl.methods
        }
        self.threads: list[threading.Thread] = []
        self._thread_groups: list[list[threading.Thread]] = []
        self._select_cursors: dict[tuple[int, ...], int] = {}
        self._compiled: dict[str, CompiledFunction | None] = {}
        self._compiled_methods: dict[tuple[str, str], CompiledFunction | None] = {}
        self.py_modules = {}
        for decl in getattr(program, "py_imports", []):
            try:
                self.py_modules[decl.alias] = importlib.import_module(decl.module)
            except Exception as error:
                raise LanFlowError(f"cannot import Python module {decl.module}: {error}") from error

    def _store_socket(self, sock: socket.socket) -> int:
        with self._socket_lock:
            while len(self._sockets) < 0x7fffffff:
                handle = self._next_socket
                self._next_socket = 1 if handle == 0x7fffffff else handle + 1
                if handle not in self._sockets:
                    self._sockets[handle] = sock
                    return handle
        sock.close()
        return 0

    def _tcp_call(self, name: str, arguments: list[object]):
        sock = None
        owned = None
        try:
            if name in {"tcp_listen", "tcp_connect"}:
                host, port = arguments
                if not 0 <= port <= 65535:
                    return ResultValue(False, f"{name} failed")
                owned = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                if name == "tcp_listen":
                    option = socket.SO_EXCLUSIVEADDRUSE if os.name == "nt" else socket.SO_REUSEADDR
                    owned.setsockopt(socket.SOL_SOCKET, option, 1)
                    owned.bind((host, port))
                    owned.listen(socket.SOMAXCONN)
                else:
                    owned.connect((host, port))
                handle = self._store_socket(owned)
                owned = None
                return ResultValue(True, handle) if handle else ResultValue(False, "socket table full")
            with self._socket_lock:
                if name == "tcp_close":
                    sock = self._sockets.pop(arguments[0], None)
                else:
                    sock = self._sockets.get(arguments[0])
            if name == "tcp_close":
                if sock is not None:
                    sock.close()
                return None
            if name == "tcp_listener_port":
                return sock.getsockname()[1] if sock is not None else 0
            if name in {"tcp_read", "tcp_read_bytes"} and arguments[1] <= 0:
                return ResultValue(False, f"{name} failed")
            if sock is None:
                return ResultValue(False, f"{name} failed")
            if name == "tcp_accept":
                owned, _peer = sock.accept()
                handle = self._store_socket(owned)
                owned = None
                return ResultValue(True, handle) if handle else ResultValue(False, "socket table full")
            if name == "tcp_read_bytes":
                return ResultValue(True, sock.recv(arguments[1]))
            if name == "tcp_write_bytes":
                return ResultValue(True, sock.send(arguments[1]))
            if name == "tcp_read":
                payload = sock.recv(arguments[1])
                if b"\0" in payload:
                    return ResultValue(False, "tcp_read failed")
                try:
                    return ResultValue(True, payload.decode("utf-8"))
                except UnicodeDecodeError:
                    return ResultValue(False, "tcp_read failed")
            if name == "tcp_write":
                return ResultValue(True, sock.send(arguments[1].encode("utf-8")))
        except (OSError, OverflowError, ValueError):
            if owned is not None:
                owned.close()
            return 0 if name == "tcp_listener_port" else None if name == "tcp_close" else ResultValue(False, f"{name} failed")
        raise LanFlowError(f"unknown socket builtin {name}")

    def _poll_channels(self, channels: list[Channel]):
        if not channels:
            return False, None, None
        key = tuple(id(channel) for channel in channels)
        if self._rng is not None and key not in self._select_cursors:
            self._select_cursors[key] = self._rng.randrange(len(channels))
        start = self._select_cursors.get(key, 0) % len(channels)
        for offset in range(len(channels)):
            index = (start + offset) % len(channels)
            present, value = channels[index].try_recv()
            if present:
                self._select_cursors[key] = (index + 1) % len(channels)
                return True, value, index
        return False, None, None

    def _wait_for_select(self, channels: list[Channel]):
        event = threading.Event()
        distinct = set(channels)
        for channel in distinct:
            channel.register_select(event)
        try:
            while True:
                event.clear()
                result = self._poll_channels(channels)
                if result[0]:
                    return result
                event.wait()
        finally:
            for channel in distinct:
                channel.unregister_select(event)

    def run(self) -> int:
        if "main" not in self.program:
            raise LanFlowError("program must define fn main()")
        try:
            result = self._call("main", [])
            for thread in self.threads:
                thread.join()
            return 0 if result is None else result
        finally:
            with self._socket_lock:
                sockets, self._sockets = self._sockets, {}
            for sock in sockets.values():
                try:
                    sock.close()
                except OSError:
                    pass

    def _start_thread(self, target, args=()) -> threading.Thread:
        thread = threading.Thread(target=target, args=args, daemon=True)
        self.threads.append(thread)
        if self._thread_groups:
            self._thread_groups[-1].append(thread)
        thread.start()
        return thread

    def _run_pipeline(self, name: str, arguments: list[object]):
        pipeline = self.pipelines[name]
        incoming: dict[str, list[tuple[str, str, bool]]] = {}
        outgoing: dict[str, list[tuple[str, str, bool]]] = {}
        order: list[str] = []
        for edge in pipeline.edges:
            source, target, _feedback = edge
            outgoing.setdefault(source, []).append(edge)
            incoming.setdefault(target, []).append(edge)
            if source not in order:
                order.append(source)
            if target not in order:
                order.append(target)
        channels = [
            Channel(max(1, self.stages[target].capacity))
            for _source, target, _feedback in pipeline.edges
        ]
        external_index = 0
        stage_args: dict[str, list[object]] = {}
        for stage_name in order:
            stage = self.stages[stage_name]
            in_edges = incoming.get(stage_name, [])
            out_edges = outgoing.get(stage_name, [])
            args = [channels[pipeline.edges.index(edge)] for edge in in_edges]
            args.extend(channels[pipeline.edges.index(edge)] for edge in out_edges)
            required = len(args)
            args.extend(arguments[external_index:external_index + len(stage.params) - required])
            external_index += len(stage.params) - required
            stage_args[stage_name] = args
        errors: list[BaseException] = []
        errors_lock = threading.Lock()
        group: list[threading.Thread] = []

        def run_stage(stage_name: str) -> None:
            stage = self.stages[stage_name]
            try:
                env = Environment()
                for parameter, argument in zip(stage.params, stage_args[stage_name]):
                    env.define(parameter.name, argument)
                self._block(stage.body, env)
            except ReturnSignal:
                pass
            except BaseException as error:
                # Record the cause before waking a blocked producer. An error
                # from sending to a closed edge must not hide that cause.
                with errors_lock:
                    errors.append(error)
                for channel in channels:
                    channel.close()
            finally:
                for edge in outgoing.get(stage_name, []):
                    pipeline_edge_index = pipeline.edges.index(edge)
                    channels[pipeline_edge_index].close()

        self._thread_groups.append(group)
        try:
            for stage_name in order:
                self._start_thread(run_stage, (stage_name,))
            index = 0
            while index < len(group):
                group[index].join()
                index += 1
        finally:
            self._thread_groups.pop()
        if errors:
            raise errors[0]
        return None

    def _call(self, name: str, arguments: list[object], *, result_type=None):
        if name in self.pipelines:
            return self._run_pipeline(name, arguments)
        if name == "py_int":
            return int(arguments[0])
        if name == "py_float":
            return float(arguments[0])
        if name == "py_bool":
            return bool(arguments[0])
        if name == "py_text":
            return str(arguments[0])
        if name == "py_len":
            return len(arguments[0])
        if name == "py_from":
            return arguments[0]
        if name == "print":
            value = arguments[0]
            # C11 and LLVM use %g for Float64 and print Bool numerically.
            if isinstance(value, float):
                value = format(value, "g")
            elif isinstance(value, bool):
                value = int(value)
            print(value)
            return None
        if name == "channel":
            return Channel(int(arguments[0]))
        if name == "send":
            arguments[0].send(arguments[1])
            return None
        if name == "recv":
            value = arguments[0].recv()
            # Closed, drained Int32 channels yield the C11 zero value.
            return 0 if value is None and result_type == INT else value
        if name == "recv_cancel":
            if not isinstance(arguments[0], Channel) or not isinstance(arguments[1], CancelToken):
                raise LanFlowError("recv_cancel expects (Channel<T>, CancelToken)")
            return arguments[0].recv_cancel(arguments[1])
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
        if name == "mutex_get":
            if not isinstance(arguments[0], MutexValue):
                raise LanFlowError("mutex_get expects Mutex<T>")
            with arguments[0].lock:
                return arguments[0].value
        if name == "mutex_set":
            if not isinstance(arguments[0], MutexValue):
                raise LanFlowError("mutex_set expects Mutex<T>")
            with arguments[0].lock:
                arguments[0].value = arguments[1]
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
        if name == "atomic_add":
            if not isinstance(arguments[0], AtomicValue):
                raise LanFlowError("atomic_add expects Atomic<Int32>")
            with arguments[0].lock:
                old = arguments[0].value
                arguments[0].value = old + int(arguments[1])
                return old
        if name == "cancel_token":
            return CancelToken()
        if name == "cancel":
            if not isinstance(arguments[0], CancelToken):
                raise LanFlowError("cancel expects CancelToken")
            arguments[0].trigger()
            return None
        if name == "is_cancelled":
            if not isinstance(arguments[0], CancelToken):
                raise LanFlowError("is_cancelled expects CancelToken")
            return arguments[0].event.is_set()
        if name == "file_cap":
            return CapabilityValue("FileCap")
        if name == "now_ms":
            elapsed = (time.monotonic_ns() - self._started) // 1_000_000
            return (elapsed + 2**31) % 2**32 - 2**31
        if name == "sleep_ms":
            if arguments[0] > 0:
                time.sleep(arguments[0] / 1000)
            return None
        if name == "env_get":
            value = os.environ.get(arguments[0])
            return OptionValue(value is not None, value)
        if name.startswith("tcp_"):
            return self._tcp_call(name, arguments)
        if name == "read_file":
            if not isinstance(arguments[0], CapabilityValue) or arguments[0].name != "FileCap":
                raise LanFlowError("read_file requires FileCap")
            try:
                raw = Path(str(arguments[1])).read_bytes()
                if b"\0" in raw:
                    return ResultValue(False, "read failed")
                return ResultValue(True, raw.decode("utf-8"))
            except UnicodeDecodeError:
                return ResultValue(False, "read failed")
            except OSError as error:
                return ResultValue(False, str(error))
        if name == "write_file":
            if not isinstance(arguments[0], CapabilityValue) or arguments[0].name != "FileCap":
                raise LanFlowError("write_file requires FileCap")
            try:
                raw = str(arguments[2]).encode("utf-8")
                if Path(str(arguments[1])).write_bytes(raw) != len(raw):
                    return ResultValue(False, "write failed")
                return ResultValue(True, None)
            except UnicodeEncodeError:
                return ResultValue(False, "write failed")
            except OSError as error:
                return ResultValue(False, str(error))
        if name == "text_contains":
            return str(arguments[1]) in str(arguments[0])
        if name == "bytes_from_text":
            return arguments[0].encode("utf-8", errors="surrogateescape")
        if name == "bytes_len":
            return len(arguments[0])
        if name == "bytes_at":
            data, index = arguments
            return data[index] if 0 <= index < len(data) else -1
        if name == "bytes_slice":
            data, start, end = arguments
            return data[max(start, 0):max(end, 0)]
        if name == "text_from_utf8":
            data = arguments[0]
            if b"\0" not in data:
                try:
                    return ResultValue(True, data.decode("utf-8"))
                except UnicodeDecodeError:
                    pass
            return ResultValue(False, "invalid UTF-8 text")
        if name == "text_len":
            return len(arguments[0].encode("utf-8", errors="surrogateescape"))
        if name == "text_byte_at":
            raw = arguments[0].encode("utf-8", errors="surrogateescape")
            idx = arguments[1]
            return raw[idx] if 0 <= idx < len(raw) else -1
        if name == "text_slice":
            raw = arguments[0].encode("utf-8", errors="surrogateescape")
            start = max(0, min(len(raw), arguments[1]))
            end = max(0, min(len(raw), arguments[2]))
            return raw[start:max(start, end)].decode("utf-8", errors="surrogateescape")
        if name == "text_split":
            s = str(arguments[0])
            sep = str(arguments[1])
            return list(s) if sep == "" else s.split(sep)
        if name == "text_replace":
            return str(arguments[0]).replace(str(arguments[1]), str(arguments[2]))
        if name == "text_join":
            return str(arguments[1]).join(str(x) for x in arguments[0])
        if name == "int_to_text":
            return str(int(arguments[0]))
        if name == "program_args":
            return list(getattr(self, "cli_args", []))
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
            if name in self.externs:
                raise LanFlowError(f"extern function '{name}' requires native C11 build (use emit-c or build)")
            raise LanFlowError(f"unknown function {name}")
        if fn.is_async:
            if len(fn.params) != len(arguments):
                raise LanFlowError(f"{name} expects {len(fn.params)} arguments")
            return self._launch(fn, arguments)
        compiled = self._compiled.get(name)
        if name not in self._compiled:
            compiled = try_compile_function(fn, self.enums)
            self._compiled[name] = compiled
        if compiled is not None:
            return self._exec_compiled(compiled, arguments)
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

    def _exec_compiled(self, compiled: CompiledFunction, arguments: list[object]):
        locals_ = [None] * compiled.num_slots
        moved = [False] * compiled.num_slots
        for slot, argument in zip(compiled.param_slots, arguments):
            locals_[slot] = _binding_value(argument)
        stack: list[object] = []
        code = compiled.code
        code_len = len(code)
        pc = 0
        pop = stack.pop
        append = stack.append
        while pc < code_len:
            instr = code[pc]
            op = instr[0]
            pc += 1
            if op == "LOAD_CONST":
                append(instr[1])
            elif op == "LOAD_VAR":
                slot = instr[1]
                if moved[slot]:
                    raise LanFlowError(f"use of moved binding {instr[2]}", instr[3])
                append(locals_[slot])
            elif op == "LOAD_RAW":
                append(locals_[instr[1]])
            elif op == "STORE_LET":
                val = pop()
                limit = instr[2]
                if limit is not None and (not isinstance(val, int) or isinstance(val, bool) or not 0 <= val < limit):
                    raise LanFlowError(f"value out of range for {instr[3]}", instr[4])
                slot = instr[1]
                locals_[slot] = _binding_value(val)
                moved[slot] = False
            elif op == "STORE_ASSIGN":
                slot = instr[1]
                locals_[slot] = _binding_value(pop())
                moved[slot] = False
            elif op == "STORE_RAW":
                locals_[instr[1]] = pop()
            elif op == "BINARY":
                right = pop()
                left = pop()
                bop = instr[1]
                if instr[2] and bop in ("<<", ">>"):
                    right &= instr[2] - 1
                if bop == "+":
                    append(left + right)
                elif bop == "-":
                    append(left - right)
                elif bop == "*":
                    append(left * right)
                elif bop == "/":
                    append(divide(left, right))
                elif bop == "%":
                    append(remainder(left, right))
                elif bop == "<":
                    append(left < right)
                elif bop == "<=":
                    append(left <= right)
                elif bop == ">":
                    append(left > right)
                elif bop == ">=":
                    append(left >= right)
                elif bop == "==":
                    append(left == right)
                elif bop == "!=":
                    append(left != right)
                elif bop == "&":
                    append(left & right)
                elif bop == "|":
                    append(left | right)
                elif bop == "^":
                    append(left ^ right)
                elif bop == "<<":
                    append(left << right)
                elif bop == ">>":
                    append(left >> right)
                else:
                    append(bool(left and right) if bop == "&&" else bool(left or right))
                if instr[2]:
                    stack[-1] &= (1 << instr[2]) - 1
            elif op == "UNARY":
                val = pop()
                append(-val if instr[1] == "-" else not val)
            elif op == "JUMP":
                pc = instr[1]
            elif op == "JUMP_IF_FALSE":
                if not pop():
                    pc = instr[1]
            elif op == "JUMP_IF_TRUE":
                if pop():
                    pc = instr[1]
            elif op == "JUMP_IF_FALSE_PEEK":
                if not stack[-1]:
                    stack[-1] = False
                    pc = instr[1]
            elif op == "JUMP_IF_TRUE_PEEK":
                if stack[-1]:
                    stack[-1] = True
                    pc = instr[1]
            elif op == "BOOL_COERCE":
                stack[-1] = bool(stack[-1])
            elif op == "LOAD_LT_JUMP_FALSE":
                if not (locals_[instr[1]] < locals_[instr[2]]):
                    pc = instr[3]
            elif op == "INC_SLOT":
                locals_[instr[1]] += 1
            elif op == "FOR_ITER_NEXT":
                arr = locals_[instr[1]]
                idx = locals_[instr[2]]
                if idx >= len(arr):
                    pc = instr[4]
                else:
                    item_slot = instr[3]
                    locals_[item_slot] = _binding_value(arr[idx])
                    moved[item_slot] = False
            elif op == "POP":
                pop()
            elif op == "RET":
                return pop()
            elif op == "RET_NONE":
                return None
            elif op == "CALL_NAME":
                argc = instr[2]
                args = [pop() for _ in range(argc)][::-1] if argc else []
                append(self._call(instr[1], args, result_type=instr[4]))
            elif op == "CALL_LOCAL":
                slot, name, argc, span = instr[1], instr[2], instr[3], instr[4]
                args = [pop() for _ in range(argc)][::-1] if argc else []
                if moved[slot]:
                    raise LanFlowError(f"use of moved binding {name}", span)
                callee = locals_[slot]
                if not isinstance(callee, FunctionValue):
                    raise LanFlowError("call target is not callable", span)
                append(self._call_function_value(callee, args))
            elif op == "CALL_METHOD":
                field_name, argc, span = instr[1], instr[2], instr[3]
                args = [pop() for _ in range(argc)][::-1] if argc else []
                receiver = pop()
                type_name = receiver.name if isinstance(receiver, RecordValue) else None
                method = self.methods.get((type_name, field_name))
                if method is None:
                    raise LanFlowError(f"no method {field_name} for {type_name}", span)
                append(self._call_method(method, [receiver, *args]))
            elif op == "CALL_VALUE":
                argc, span = instr[1], instr[2]
                args = [pop() for _ in range(argc)][::-1] if argc else []
                callee = pop()
                if not isinstance(callee, FunctionValue):
                    raise LanFlowError("call target is not callable", span)
                append(self._call_function_value(callee, args))
            elif op == "MARK_MOVED":
                moved[instr[1]] = True
            elif op == "FIELD_GET":
                rec = pop()
                if isinstance(rec, RefValue):
                    rec = self._ref_get(rec, instr[2])
                if not isinstance(rec, RecordValue):
                    raise LanFlowError("field access expects a record", instr[2])
                if instr[1] not in rec.fields:
                    raise LanFlowError(f"record {rec.name} has no field {instr[1]}", instr[2])
                append(rec.fields[instr[1]])
            elif op == "FIELD_SET":
                slot, target_name, field_name, span = instr[1], instr[2], instr[3], instr[4]
                val = pop()
                if moved[slot]:
                    raise LanFlowError(f"use of moved binding {target_name}", span)
                rec = locals_[slot]
                if isinstance(rec, RefValue):
                    if not rec.mutable:
                        raise LanFlowError("cannot assign through immutable reference", span)
                    rec = self._ref_get(rec, span)
                if not isinstance(rec, RecordValue):
                    raise LanFlowError("field assignment target is not a record", span)
                if field_name not in rec.fields:
                    raise LanFlowError(f"record {rec.name} has no field {field_name}", span)
                rec.fields[field_name] = val
            elif op == "INDEX_GET":
                idx = pop()
                coll = pop()
                span = instr[1]
                if isinstance(coll, dict):
                    try:
                        append(coll[idx])
                    except KeyError as exc:
                        raise LanFlowError(f"map key not found: {idx}", span) from exc
                else:
                    if not isinstance(idx, int) or isinstance(idx, bool) or idx < 0:
                        raise LanFlowError(f"index must be a non-negative Int32: {idx}", span)
                    try:
                        append(coll[idx])
                    except (IndexError, TypeError) as exc:
                        raise LanFlowError(f"index out of bounds: {idx}", span) from exc
            elif op == "INDEX_SET":
                slot, target_name, span = instr[1], instr[2], instr[3]
                val = pop()
                idx = pop()
                if moved[slot]:
                    raise LanFlowError(f"use of moved binding {target_name}", span)
                coll = locals_[slot]
                if isinstance(coll, dict):
                    coll[idx] = val
                else:
                    if not isinstance(idx, int) or isinstance(idx, bool) or idx < 0 or idx >= len(coll):
                        raise LanFlowError(f"index out of bounds: {idx}", span)
                    coll[idx] = val
            elif op == "BUILD_LIST":
                n = instr[1]
                append([pop() for _ in range(n)][::-1] if n else [])
            elif op == "BUILD_TUPLE":
                n = instr[1]
                append(tuple([pop() for _ in range(n)][::-1]) if n else ())
            elif op == "BUILD_MAP":
                n = instr[1]
                pairs = []
                for _ in range(n):
                    v = pop()
                    k = pop()
                    pairs.append((k, v))
                append(dict(reversed(pairs)))
            elif op == "BUILD_RANGE":
                end = pop()
                start = pop()
                append(range(start, end))
            elif op == "BUILD_RECORD":
                names = instr[2]
                vals = [pop() for _ in range(len(names))][::-1]
                append(RecordValue(instr[1], dict(zip(names, vals))))
            elif op == "ENUM_CONST":
                append(EnumValue(instr[1], instr[2]))
            elif op == "MATCH_CHECK":
                val = pop()
                if not isinstance(val, EnumValue):
                    raise LanFlowError("match subject is not an enum value", instr[3])
                append(val.name == instr[1] and val.variant == instr[2])
            elif op == "CAST":
                val = pop()
                tname = instr[1]
                if instr[2] and not 0 <= val < 1 << UINT_BITS[tname]:
                    raise LanFlowError(f"value out of range for {tname}", instr[3])
                append(scalar_cast(val, tname))
            elif op == "TRY_UNWRAP":
                val = pop()
                if not isinstance(val, ResultValue):
                    raise LanFlowError("? expects Result<T, E>", instr[1])
                if not val.success:
                    return val
                append(val.value)
            elif op == "SPAWN_COMPILED":
                sub_fn, cap_slots, span = instr[1], instr[2], instr[3]
                cap_vals = []
                for slot in cap_slots:
                    if moved[slot]:
                        raise LanFlowError("use of moved binding in spawn", span)
                    cap_vals.append(locals_[slot])
                self._start_thread(self._exec_compiled, (sub_fn, cap_vals))
            elif op == "RAISE":
                raise LanFlowError(instr[1], instr[2])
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
            cell.value = _binding_value(self._expr(statement.value, env))
            cell.moved = False
        elif isinstance(statement, DerefAssignStmt):
            reference = self._expr(statement.target, env)
            if not isinstance(reference, RefValue) or not reference.mutable:
                raise LanFlowError("cannot assign through immutable reference", statement.span)
            self._ref_set(reference, self._expr(statement.value, env), statement.span)
        elif isinstance(statement, FieldAssignStmt):
            target_expr = statement.target.target
            target = self._expr(target_expr.operand, env) if isinstance(target_expr, DerefExpr) else self._expr(target_expr, env)
            if isinstance(target, RefValue):
                if not target.mutable:
                    raise LanFlowError("cannot assign through immutable reference", statement.span)
                record = self._ref_get(target, statement.span)
            elif isinstance(target_expr, NameExpr):
                cell = env.find(target_expr.name)
                if cell.moved:
                    raise LanFlowError(f"use of moved binding {target_expr.name}", statement.span)
                record = cell.value
            elif isinstance(target_expr, (FieldExpr, IndexExpr)):
                record = target
            else:
                raise LanFlowError("field assignment target must be a record binding", statement.span)
            if not isinstance(record, RecordValue):
                raise LanFlowError("field assignment target is not a record", statement.span)
            if statement.target.field_name not in record.fields:
                raise LanFlowError(f"record {record.name} has no field {statement.target.field_name}", statement.span)
            record.fields[statement.target.field_name] = _binding_value(self._expr(statement.value, env))
        elif isinstance(statement, IndexAssignStmt):
            collection = self._expr(statement.target.collection, env)
            cell = env.find(statement.target.collection.name) if isinstance(statement.target.collection, NameExpr) else None
            index = self._expr(statement.target.index, env)
            if cell is not None and cell.moved:
                raise LanFlowError(f"use of moved binding {statement.target.collection.name}", statement.span)
            if isinstance(collection, RefValue):
                if not collection.mutable:
                    raise LanFlowError("cannot assign through immutable reference", statement.span)
                container = self._ref_get(collection, statement.span)
            elif cell is not None:
                container = cell.value
            elif isinstance(collection, (dict, list)):
                container = collection
            else:
                raise LanFlowError("index assignment target must be an array or map binding", statement.span)
            if isinstance(container, dict):
                container[index] = self._expr(statement.value, env)
            else:
                if not isinstance(index, int) or isinstance(index, bool) or index < 0 or index >= len(container):
                    raise LanFlowError(f"index out of bounds: {index}", statement.span)
                container[index] = self._expr(statement.value, env)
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
                if (enum_name == "_" or variant == "_" or
                        (value.name == enum_name and value.variant == variant)):
                    arm_env = Environment(env)
                    index = statement.arms.index((enum_name, variant, body))
                    bindings = statement.arm_bindings[index] if index < len(statement.arm_bindings) else []
                    for binding, field in zip(bindings, value.fields):
                        if binding != "_":
                            arm_env.define(binding, field)
                    self._block(body, arm_env)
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
            channels = [channel for _, channel in cases]
            if channels and statement.default_block is None:
                present, value, index = self._wait_for_select(channels)
            else:
                present, value, index = self._poll_channels(channels)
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
            child = env.capture(statement)
            self._start_thread(self._block, (statement.body, child))
        elif isinstance(statement, BreakStmt):
            raise BreakSignal()
        elif isinstance(statement, ContinueStmt):
            raise ContinueSignal()

    @staticmethod
    def _ref_get(reference: RefValue, span):
        target = reference.target
        if isinstance(target, Cell):
            target = target.value
        if reference.field is None:
            return target
        if isinstance(target, RecordValue):
            if reference.field not in target.fields:
                raise LanFlowError(f"record {target.name} has no field {reference.field}", span)
            return target.fields[reference.field]
        try:
            return target[reference.field]
        except (IndexError, KeyError, TypeError) as exc:
            raise LanFlowError("invalid reference target", span) from exc

    @staticmethod
    def _ref_set(reference: RefValue, value, span):
        target = reference.target
        if isinstance(target, Cell):
            if reference.field is None:
                target.value = _binding_value(value)
                target.moved = False
                return
            target = target.value
        if isinstance(target, RecordValue):
            if reference.field not in target.fields:
                raise LanFlowError(f"record {target.name} has no field {reference.field}", span)
            target.fields[reference.field] = value
            return
        try:
            target[reference.field] = value
        except (IndexError, KeyError, TypeError) as exc:
            raise LanFlowError("invalid reference target", span) from exc

    def _expr(self, expression, env: Environment):
        if isinstance(expression, IntLiteral):
            return expression.value
        if isinstance(expression, FloatLiteral):
            return expression.value
        if isinstance(expression, StringLiteral):
            return expression.value
        if isinstance(expression, CharLiteral):
            return expression.value
        if isinstance(expression, ComptimeExpr):
            return self._expr(expression.operand, env)
        if isinstance(expression, CastExpr):
            value = self._expr(expression.operand, env)
            if expression.checked and not 0 <= value < 1 << UINT_BITS[expression.target_type.name]:
                raise LanFlowError(f"value out of range for {expression.target_type.name}", expression.span)
            return scalar_cast(value, expression.target_type.name)
        if isinstance(expression, AsyncExpr):
            return FutureValue(expression.body, env.capture(expression), self)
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
                if (enum_name == "_" or variant == "_" or
                        (value.name == enum_name and value.variant == variant)):
                    arm_env = Environment(env)
                    index = expression.arms.index((enum_name, variant, branch))
                    bindings = expression.arm_bindings[index] if index < len(expression.arm_bindings) else []
                    for binding, field in zip(bindings, value.fields):
                        if binding != "_":
                            arm_env.define(binding, field)
                    return self._expr(branch, arm_env)
            raise LanFlowError("no match expression arm selected", expression.span)
        if isinstance(expression, BoolLiteral):
            return expression.value
        if isinstance(expression, NameExpr):
            if expression.name in self.py_modules:
                return self.py_modules[expression.name]
            cell = env.find(expression.name)
            if cell.moved:
                raise LanFlowError(f"use of moved binding {expression.name}", expression.span)
            return cell.value
        if isinstance(expression, BorrowExpr):
            operand = expression.operand
            if isinstance(operand, NameExpr):
                return RefValue(env.find(operand.name), None, expression.mutable)
            if isinstance(operand, FieldExpr):
                record = self._expr(operand.target, env)
                if isinstance(record, RefValue):
                    record = self._ref_get(record, expression.span)
                return RefValue(record, operand.field_name, expression.mutable)
            if isinstance(operand, IndexExpr):
                collection = self._expr(operand.collection, env)
                if isinstance(collection, RefValue):
                    collection = self._ref_get(collection, expression.span)
                return RefValue(collection, self._expr(operand.index, env), expression.mutable)
            if isinstance(operand, DerefExpr):
                ref = self._expr(operand.operand, env)
                if not isinstance(ref, RefValue):
                    raise LanFlowError("cannot dereference a non-reference value", expression.span)
                return RefValue(ref.target, ref.field, expression.mutable)
            if not expression.mutable:
                return RefValue(Cell(self._expr(operand, env)), None, False)
            raise LanFlowError("cannot borrow a temporary value mutably", expression.span)
        if isinstance(expression, DerefExpr):
            reference = self._expr(expression.operand, env)
            if not isinstance(reference, RefValue):
                raise LanFlowError("cannot dereference a non-reference value", expression.span)
            return self._ref_get(reference, expression.span)
        if isinstance(expression, ArrayLiteral):
            return [_binding_value(self._expr(element, env)) for element in expression.elements]
        if isinstance(expression, TupleLiteral):
            return tuple(_binding_value(self._expr(element, env)) for element in expression.elements)
        if isinstance(expression, MapLiteral):
            return {
                _binding_value(self._expr(key, env)): _binding_value(self._expr(value, env))
                for key, value in expression.entries
            }
        if isinstance(expression, RangeExpr):
            return range(self._expr(expression.start, env), self._expr(expression.end, env))
        if isinstance(expression, IndexExpr):
            collection = self._expr(expression.collection, env)
            if isinstance(collection, RefValue):
                collection = self._ref_get(collection, expression.span)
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
                name: _binding_value(self._expr(value, env)) for name, value in expression.fields
            })
        if isinstance(expression, FieldExpr):
            if isinstance(expression.target, NameExpr) and expression.target.name in self.enums:
                return EnumValue(expression.target.name, expression.field_name)
            record = self._expr(expression.target, env)
            if isinstance(record, RefValue):
                record = self._ref_get(record, expression.span)
            if not isinstance(record, (RecordValue, EnumValue)) and expression.field_name and hasattr(record, expression.field_name):
                return getattr(record, expression.field_name)
            if not isinstance(record, RecordValue):
                raise LanFlowError("field access expects a record", expression.span)
            if expression.field_name not in record.fields:
                raise LanFlowError(f"record {record.name} has no field {expression.field_name}", expression.span)
            return record.fields[expression.field_name]
        if isinstance(expression, LambdaExpr):
            return FunctionValue(expression.params, expression.body, env.capture(expression))
        if isinstance(expression, UnaryExpr):
            value = self._expr(expression.operand, env)
            return -value if expression.operator == "-" else not value
        if isinstance(expression, BinaryExpr):
            bits = UINT_BITS.get(getattr(expression.inferred_type, "name", None))
            value = self._binary(expression.operator, expression.left, expression.right, env, bits)
            return value & ((1 << bits) - 1) if bits else value
        if isinstance(expression, CallExpr):
            if isinstance(expression.callee, FieldExpr):
                target = expression.callee.target
                variant = isinstance(target, NameExpr) and target.name in self.enums
                if not variant:
                    receiver = self._expr(target, env)
            args = []
            for index, argument in enumerate(expression.arguments):
                value = self._expr(argument, env)
                if (isinstance(expression.callee, NameExpr)
                        and expression.callee.name == "send"
                        and index == 1 and isinstance(argument, NameExpr)):
                    env.find(argument.name).moved = True
                args.append(value)
            if isinstance(expression.callee, FieldExpr):
                if variant:
                    return EnumValue(expression.callee.target.name, expression.callee.field_name, tuple(args))
                if not isinstance(receiver, (RecordValue, EnumValue)) and hasattr(receiver, expression.callee.field_name):
                    try:
                        return getattr(receiver, expression.callee.field_name)(*args)
                    except LanFlowError:
                        raise
                    except Exception as error:
                        raise LanFlowError(f"python call {expression.callee.field_name} failed: {error}", expression.span) from error
                type_name = receiver.name if isinstance(receiver, RecordValue) else None
                method = self.methods.get((type_name, expression.callee.field_name))
                if method is None:
                    raise LanFlowError(f"no method {expression.callee.field_name} for {type_name}", expression.span)
                return self._call_method(method, [receiver, *args])
            if isinstance(expression.callee, NameExpr):
                if (expression.callee.name in self.program or expression.callee.name in self.pipelines
                        or expression.callee.name in {"now_ms", "sleep_ms", "env_get", "tcp_listen", "tcp_listener_port", "tcp_accept", "tcp_connect", "tcp_read", "tcp_write", "tcp_read_bytes", "tcp_write_bytes", "tcp_close", "print", "channel", "send", "recv", "recv_cancel", "select", "close", "len", "some", "none", "ok", "err", "is_some", "is_ok", "unwrap", "mutex", "lock", "unlock", "mutex_get", "mutex_set", "atomic", "atomic_load", "atomic_store", "atomic_add", "cancel_token", "cancel", "is_cancelled", "file_cap", "read_file", "write_file", "text_contains", "text_len", "text_byte_at", "text_slice", "bytes_from_text", "bytes_len", "bytes_at", "bytes_slice", "text_from_utf8", "text_split", "text_replace", "text_join", "int_to_text", "program_args", "map_get", "map_contains", "py_int", "py_float", "py_bool", "py_text", "py_len", "py_from"}):
                    return self._call(expression.callee.name, args, result_type=expression.inferred_type)
                callee = self._expr(expression.callee, env)
                if isinstance(callee, FunctionValue):
                    return self._call_function_value(callee, args)
                if callable(callee):
                    return callee(*args)
                raise LanFlowError("call target is not callable", expression.span)
            callee = self._expr(expression.callee, env)
            if isinstance(callee, FunctionValue):
                return self._call_function_value(callee, args)
            if callable(callee):
                return callee(*args)
            raise LanFlowError("call target is not callable", expression.span)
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

    def _launch(self, fn, arguments):
        env = Environment()
        for parameter, argument in zip(fn.params, arguments):
            env.define(parameter.name, argument)
        return FutureValue(fn.body, env, self)

    def _call_method(self, method, arguments: list[object]):
        if len(method.params) != len(arguments):
            raise LanFlowError(f"method {method.name} expects {len(method.params) - 1} arguments")
        if method.is_async:
            return self._launch(method, arguments)
        key = (arguments[0].name if isinstance(arguments[0], RecordValue) else "", method.name)
        compiled = self._compiled_methods.get(key)
        if key not in self._compiled_methods:
            compiled = try_compile_function(method, self.enums)
            self._compiled_methods[key] = compiled
        if compiled is not None:
            return self._exec_compiled(compiled, arguments)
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

    def _binary(self, operator: str, left, right, env: Environment, bits=None):
        left_value = self._expr(left, env)
        if operator == "&&" and not left_value:
            return False
        if operator == "||" and left_value:
            return True
        right_value = self._expr(right, env)
        if bits and operator in ("<<", ">>"):
            right_value &= bits - 1
        if operator == "+":
            return left_value + right_value
        if operator == "-":
            return left_value - right_value
        if operator == "*":
            return left_value * right_value
        if operator == "/":
            return divide(left_value, right_value)
        if operator == "%":
            return remainder(left_value, right_value)
        if operator == "<":
            return left_value < right_value
        if operator == "<=":
            return left_value <= right_value
        if operator == ">":
            return left_value > right_value
        if operator == ">=":
            return left_value >= right_value
        if operator == "==":
            return left_value == right_value
        if operator == "!=":
            return left_value != right_value
        if operator == "&&":
            return bool(left_value and right_value)
        if operator == "||":
            return bool(left_value or right_value)
        if operator == "&":
            return left_value & right_value
        if operator == "|":
            return left_value | right_value
        if operator == "^":
            return left_value ^ right_value
        if operator == "<<":
            return left_value << right_value
        return left_value >> right_value
