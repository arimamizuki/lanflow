## 2026-12-13 Phase 18.1 - Reference lowering and stable map elements

- Added shared and mutable reference lowering to the bootstrap compiler, including parameter passing, dereferencing, writes, field projections, indexed places and returning a reference parameter. Generated references use arena cells and projected handles. Indexed handles do not point into relocatable hash buckets.
- Fixed SSA copy propagation across writes to address-taken storage. A record copied before a field loan retains its original contents.
- The host AST and SSA C11 backends now use the same map element address helper. The first borrow promotes an inline entry to a stable cell. Rehashing preserves that cell, and direct reads, option lookups, updates and Python boxing respect it. Bumped the artifact cache key to `phase18a-stable-borrows-v1`.
- Expanded native execution from 13 to 28 programs and added compiler rejection checks for immutable writes and escaping locals. Both platforms reproduced identical C bytes within each generation at GCC C11 -O2 -Wall -Werror. The emitted C SHA-256 values exclude the runtime header and native executable.
- Windows CRLF, 675570 bytes, `43d3f2c872a712e819eabced04f06c0eba30310b68f015acd0121b120fd1abed`. Ubuntu LF, 656721 bytes, `10dba050ff1940defc6855366d274b290af7ffad306f3e4781949b3d3ac6471d`.

## 2026-12-13 Phase 17.3 and 17.4 - Borrow diagnostics and self-compilation

- The existing single-file compiler `bootstrap/lanflow_front.lf` now supports `--borrow` and `--emit-c`. Loan checks follow projections, last uses, local escapes and argument conflicts. The reference is the host borrow checker on a typed tree before compile-time folding. Both Windows and Ubuntu compared 237 accepted programs and 28 first violations per host backend. A separate local Windows replay of 472 type-correct historical sources matched 436 acceptances and 36 violations per backend.
- Added a bootstrap C11 emitter with single-assignment expression values, explicit local storage, structured branches and a shared C runtime in `bootstrap/lf_boot.h`. A native compiler reads its own LanFlow source and emits the next generation. The Python code generator and its cached output format are unchanged.
- `python -m bootstrap.check_codegen --host-reference` builds AST and SSA seeds, compiles two more generations with strict GCC C11 flags, checks exact C bytes within each platform and runs 13 native programs. Windows also compared all 13 with both host C11 lowering paths. The Linux verification used prebuilt seeds and the shared header. The final C streams differ only in line endings.
- Windows CRLF, 656983 bytes, SHA-256 `74cfa18c294f0ae99e0ef00883a39c8891afacaee7aa0419d8d418a38caa33ce`. Ubuntu LF, 638598 bytes, SHA-256 `f87fb2beed6ab8ccb829ab30e00b5beee53de807f981109180a4445733d25971`. Hashes cover emitted C only. They exclude the header and executable.
- Differential execution revealed that rebinding a record aliased its field dictionary in the interpreter. Record bindings now copy the outer field dictionary in both the AST interpreter and bytecode VM. Explicit references and shared container handles retain their identity.
- The self-hosting scope is the synchronous source subset used by this compiler. It still requires a C compiler and the runtime header. Borrow diagnostics do not imply native reference lowering. The runtime frees allocation blocks on process exit, so peak memory depends on total allocation volume.

## 2026-12-13 Phase 17.2 - Native semantic checks

- Added a single-source `--check` mode to the LanFlow frontend. It indexes the frontend tree, resolves declarations and lexical bindings, checks contextual and inferred types, generic constraints and effects, and validates match coverage and branch moves.
- Exposed `TypeChecker.check_types()` for differential testing. The normal host check still runs type checking, compile-time evaluation and borrow analysis in order. Native semantic diagnostics currently omit source spans and stop before evaluation and borrow analysis.
- The repeatable corpus includes 30 pinned fixtures plus parseable examples, the frontend and test snippets. Each AST and SSA build on Windows and Ubuntu matched 249 acceptances and 78 first errors. The driver counted 24 syntax failures separately.
- A supplementary run including locally captured test inputs matched 969 comparisons per build (672 unique sources, 484 accepted and 188 rejected). The historical captures are outside the repository and overlap with the repeatable corpus.

﻿## 2026-12-13 Phase 17.1 - Native syntax frontend and differential checks

- The LanFlow frontend now parses declarations, types, statements, patterns and expressions, including Pratt precedence, postfix chains and nested generic closers. It preserves the summary interface and adds a positional --ast switch for S-expressions. Parsing does not perform type or borrow checks.
- The comparison tool checks syntax fields in host dataclass order, excluding source spans and inferred lambda parameter types. It normalizes literal spelling and checks rejection status with a positive line number. The corpus exercises all 63 concrete syntax node types. This does not prove equivalence on arbitrary input.
- Windows compileall and 234 tests passed in 166.23 s. A temporary lexer capture recorded 669 distinct inputs during that run. Both native builds matched 642 trees and 27 rejections on replay. Ubuntu WSL GCC with -std=c11 -O2 -Wall -Werror passed both builds with 424 trees and 24 rejections per build (seed 1701, 128 generated expressions).
- After the test run, added an optional mutation generator. Windows CLI verification with seed 17, 64 generated expressions and 24 attempts per example matched 385 trees and 352 rejections per build, including 353 distinct mutations. Negative counts are rejected. The inputs of the different campaigns overlap.
- Current limits include no source spans in the interchange format, byte-based recognition of non-ASCII identifiers and potentially high memory usage for very large trees assembled as Text.

## 2026-12-12 Phase 16B - LLVM Map, select and cooperative WASI

- Dense byte values share a backing allocation with the open-addressed Map index. Rehash copies the dense prefix and rebuilds slots. Text keys retain independent copies. A 2,048-key test checks three-byte payloads, updates at the growth threshold and reuse of the source key buffer.
- LLVM select now claims the message under the channel lock. Per-channel waiter links, a latched signal and a rotating scan replace timed polling. The ABI changed, so regenerate LLVM IR. Scratch slots for repeated operations are reserved at function entry. Cache prefix `phase16b-llvm-events-v1-`.
- Native builds detect the Clang target. The new Zig WASI reactor builder uses a 32-bit malloc ABI and a single-threaded queue. Waits dispatch queued jobs to completion. Schedules requiring a suspended ancestor to resume first are unsupported. See README for execution limits.
- Windows compileall and 233 tests passed in 164.51 s before the final MinGW declaration guard. After that guard, all seven targeted Windows tests passed again, the WASI README example returned 42 and the GCC Map probe passed on both hosts. Ubuntu 24.04 WSL passed six native LLVM tests. Its WASI test skipped because Zig and Wasmtime were unavailable there. Windows ran both WASI workloads with Zig 0.14.0 and Wasmtime 48.0.11. On each native platform five stress runs exercised 32 competing receivers with ten subscriptions each, including duplicate cases and unrelated sends.
- Local Clang O3 Map ABI benchmark, 100,000 integer keys inserted, updated and read back, checksum 5000650000. Allocation calls dropped from 100016 to 16. Median process time over 15 measured runs after warmup changed from 27.753 to 20.940 ms on Windows and 19.341 to 10.338 ms on Ubuntu WSL. The benchmark includes startup and allocation instrumentation. Text keys and general application workloads can differ.
- A separate local two-channel ping-pong probe verified all 200 round trips per run. Five measured runs after warmup with Clang O3 had median process times of 4390.011 / 18.785 ms on Windows and 264.985 / 7.540 ms on WSL (old timed polling / new subscriptions). This scheduling-sensitive probe does not measure per-message tail latency.

## 2026-12-12 Phase 16A - SSA record arrays, scoped loops and LLVM references

- SSA C11 follows local copies of record elements and retains bounds checks. Above 256 elements, live columns share one naturally aligned Arena allocation. Non-escaping storage can be reused across iterations when no rewind invalidates it. Large AoS literals initialize their destination directly. Short repeating SSA operand sequences use a compact fill loop. Runtime-sized incoming arrays are unchanged.
- Both range endpoints now evaluate before binding the induction variable in AST C11 and FastVM. A shadowing loop does not inherit the outer bounds proof. SSA assigns distinct registers to reused local names, avoids parameter collisions and excludes branch-only bindings from joins. This fixes invalid LLVM phi inputs in a nested mutable-array sort.
- LLVM emits conservative readonly and noalias attributes for checked, directly accessed reference parameters. Aliased or forwarded mutable inputs do not receive noalias. Existing deref and checked index instructions handle both explicit and implicit mutable indexing. Cache prefix `phase16a-column-layout-v1-`.
- Windows compileall and 228 tests passed in 154.14 s. The nested sort returned 42 under native LLVM O0/O2/O3 and Wasmtime. AST and SSA C11 passed GCC -std=c11 -O2 -Wall -Werror on Windows and Ubuntu 24.04 WSL for the 257-element mixed-alignment, pipeline and TCP cases.
- W5_soa_large_100k_O3 used 100,000 records, 16 Int32 fields, two hot columns, 128 scans, 15 interleaved runs after warmup, checksum 140800000. SSA O2 and GCC O3 were held constant. Median process times include startup. Windows AoS/SoA 17.997/15.890 ms (1.133x). Ubuntu WSL 4.105/2.147 ms (1.912x). These are local measurements of a repeating 16-record pattern. See README for reproduction.

## 2026-12-12 Phase 15C - Pipeline fusion and validation

- Before SSA task lifting, eligible Int32 map chains join the downstream reduction or a fixed upstream generator. The pass preserves one channel, external argument order, input capacity and one evaluation per message. It uses private stage declarations for each pipeline. See README for the supported subset and opt-out. Cache key `phase15c-stage-fusion-v1-<os.name>`.
- Closed, drained Int32 channels now yield 0 for ordinary interpreter recv, matching both C11 backends. The short-source regression consumes the whole fixed range. Cancellation and select semantics are unchanged.
- W7 at 10,000 messages, 15 measured process runs after warmup. Median elapsed milliseconds include startup. Each direction counted 20,000 messages without fusion and 10,000 with fusion. All builds printed 150025000.

| Host | Capacity | AST | SSA separate | SSA fused |
| --- | ---: | ---: | ---: | ---: |
| Windows | 1 | 34.097 | 22.827 | 22.115 |
| Windows | 64 | 28.695 | 21.165 | 18.979 |
| Windows | 256 | 28.011 | 21.595 | 21.767 |
| Ubuntu 24.04 WSL | 64 | 191.337 | 1.778 | 2.549 |

- Ubuntu WSL at 32,000 messages and capacity 64, 31 runs, confirmed the regression (4.293 ms separate, 5.422 ms fused). Fusion defaults on for Windows hosts only. A final WSL run with the revised default confirmed three stages by default and two with explicit opt-in. Host-specific timings do not imply universal speedups.
- Windows batch-send and batch-receive variants passed at 8,000 messages with checksum 96020000. Both C11 backends compiled with GCC -std=c11 -O2 -Wall -Werror and ran the pure, multi-map and TCP loopback cases on Windows and Ubuntu WSL. The pure case emitted no pthread, Winsock, Python or LLVM runtime dependencies.
- Windows compileall succeeded. Full regression suite: 222 passed in 127.66s (0:02:07). The worker saturation test runs both the fixed chain and an eight-stage runtime-bound chain. Both passed 12 consecutive runs each on Windows and Ubuntu WSL.

## 2026-12-12 Phase 15C - Fewer frame stores in SSA batch receives

- Successful Int32 batch receives skip the temporary frame store when the following move is the only reader. Other readers including phi inputs retain the slot. Scalar resumption is unchanged. Cache key `phase15c-recv-frame-v1`.
- The alias regression reduces generated fast-path assignments from four to two. Interpreter, AST C11 and SSA C11 return 43 at capacities 1 and 4. Windows passed 218 tests in 140.36 s. Ubuntu 24.04 GCC with -Wall -Werror passed six runs each with batching enabled and disabled at capacity 4.

## 2026-12-12 Phase 15C - Channel-specific select notifications

- C11 blocking select subscribes to each channel before scanning. Scalar and batch sends notify their channel's subscribers. Notification removes all links for that selection, including duplicate cases, before waking its condition waiter or coroutine. A send between scanning and parking is recorded in the selection state.
- Each channel keeps its own subscriber list and atomic count. Sends to an unsubscribed channel skip the select lock. A shared lock still protects registration and unlinking across channels. Coroutine frames reuse one selection state and reserve links for the maximum number of cases in any of their blocking selects.
- Windows compileall succeeded and 217 tests passed in 167.17 s. The 384-selector and batch-sender programs compiled with GCC -Wall -Werror and each passed 12 runs on Windows and on Ubuntu WSL.
- A deterministic native test verifies that an unrelated send leaves another selection armed. It also checks that a matching send removes every link for a selection with a duplicated channel. Cache key `phase15c-select-channels-v1`.

## 2026-12-12 Phase 15C - Event-driven blocking select

- A select statement without a default now waits for a channel send event. C11 blocking calls use a condition variable, and eligible SSA tasks park and release their workers. A send wakes native selectors so they can repeat their rotating scan. A generation counter detects sends between the scan and parking. Both scalar and batched sends publish their messages before notifying.
- Native notifications are shared across channels. Unrelated sends can cause selectors to rescan. Programs without blocking selects omit the notification path at C preprocessing time. The interpreter subscribes only to channels in the current select.
- Default clauses and the select expression retain their one-scan behavior. Empty closed channels provide no selectable message.
- A single-case pipeline regression verifies that the coroutine initializes its selection state on every resume. With and without batched sends, the generated Windows program passed eight iterations each. The Ubuntu build passed 12 iterations with batching enabled.
- Windows compileall succeeded and all 216 tests passed in 160.98 seconds.
- Strict GCC builds on Windows and Ubuntu WSL passed 25 runs each for AST and SSA C11. The Windows SSA stress case also passed ten runs with 384 pending selectors. The regression exercises mixed channel element types, an unrelated send and immediate default dispatch. Cache key `phase15c-select-events-v1`.

## 2026-12-12 Phase 15C - Stackless recv_cancel

- SSA stackless tasks park on both the channel and cancellation token. Registration takes the token lock before the channel lock. A sender, closer or canceller must remove the receive waiter under the channel lock before requeueing the frame. A resumed frame unlinks its token registration before retrying.
- Ready messages retain priority over a cancelled token. Empty cancelled or closed channels return None. Blocking calls continue using the existing condition-variable path. The new regression uses two tokens on one channel and checks repeated cancellation, message delivery and close.
- The receiver unlinks from the token list in constant time. Cancellation searches the channel's receive queue for that waiter. Cache key `phase15c-cancel-coro-v1`.
- Windows compileall succeeded and all 214 tests passed in 166.80 seconds.
- GCC `-std=c11 -O3 -Wall -Werror` built the SSA race test on both Windows and Ubuntu WSL. Each platform passed 20 runs of 600 cancel-versus-send and 600 cancel-versus-close iterations. The send race checks that the value is delivered once across the cancellable receiver and a subsequent drain.

## 2026-12-12 Phase 15C - Adjacent Int32 receives

- Stackless SSA stages can claim 2 to 16 ready messages from the same channel with one dequeue CAS. Only adjacent receives and their direct local bindings qualify. A partial group, a failed reservation or a short closed tail uses the original scalar receive path. The compiler keeps scalar resume points for this path.
- Windows enables the optimization by default. Other targets can opt in with `-DLF_ENABLE_STAGE_RECV_BATCH`. Debug generation uses scalar operations. `-DLF_DISABLE_STAGE_BATCH` overrides both send and receive batching.
- Reproduce with `python benchmarks/measure_pipeline.py --batch-recvs --messages 32000 --capacity 64 256 --runs 15`. Compare `ssa_no_batch` and `ssa_recv_enabled`. Windows median process times in ms with batching off/on were 33.239/31.633 at capacity 64 and 35.391/31.690 at 256. Ubuntu WSL medians were 5.863/7.002 and 5.008/5.885, motivating opt-in on POSIX. Each build produced 1536080000. Timings include process startup.
- Windows compileall succeeded and all 213 tests passed in 146.85 s. The regression covers capacities 1, 3, 8 and 64, wraparound, discarded values and a short closed tail. A separate 32-receive chain at capacity 37 passed 12 runs each in default, disabled and debug modes. Cache key `phase15c-stage-batch-v3`.

## 2026-12-12 Phase 15C - Batch adjacent Int32 sends

- SSA stackless stages can reserve a run of 2 to 16 adjacent Int32 sends to the same channel in one enqueue CAS. Slot publication keeps FIFO order. If the batch cannot reserve every slot, execution continues through the scalar send and park operations. Debug builds emit the scalar path. Compile generated C with `-DLF_DISABLE_STAGE_BATCH` to disable batching.
- Windows regression passed 212 tests in 166.08 seconds. Debug and disabled-batch builds also passed the capacity test.
- The capacity test verifies order and backpressure at capacities 1, 4 and 64. The benchmark keeps retry settings fixed when comparing with and without batching. Use `python benchmarks/measure_pipeline.py --batch-sends --capacity 64 256 --messages 32000 --runs 15`. Every variant produced checksum 1536080000. Windows medians with batching disabled and enabled were 38.280 and 33.517 ms at capacity 64, and 33.373 and 29.241 ms at capacity 256. Ubuntu WSL medians were 6.226 and 6.227 ms at 64, and 5.171 and 5.404 ms at 256.
- Batch receive, automatic grouping across loop iterations, and stage fusion are outside this change. Cache key `phase15c-stage-batch-v1`.

## 2026-12-12 Phase 15C - Bounded channel retries in SSA stages

- After a failed send or receive, a stackless pipeline stage tries up to 64 processor pauses and retries before entering the existing locked recheck and wait queue. Other coroutines pass zero. Compile generated C with `-DLF_STAGE_RETRIES=0` to disable the retries. Cache key `phase15c-stage-retry-v1`.
- Run `python benchmarks/measure_pipeline.py --capacity 64 1 256 --runs 15`. Separate instrumented builds check that each park corresponds to a requeue and that 10000 inputs produce 20000 sends, 20000 receives and checksum 150025000. Timings include process launch and exclude counters. Each variant gets one warmup. The reported requeue counts are medians of five traced runs.

| Platform | Capacity | AST ms | SSA zero ms | SSA default ms | Requeues zero | Requeues default |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Windows | 64 | 44.211 | 100.941 | 30.671 | 14073 | 7 |
| Windows | 1 | 47.310 | 114.552 | 30.790 | 20410 | 37 |
| Windows | 256 | 43.465 | 78.939 | 28.549 | 11349 | 6 |
| Ubuntu WSL | 64 | 324.081 | 14.462 | 2.915 | 502 | 78 |
| Ubuntu WSL | 1 | 803.741 | 292.499 | 6.441 | 29213 | 106 |
| Ubuntu WSL | 256 | 228.370 | 4.813 | 2.731 | 104 | 9 |

- An eight-stage chain with four initial workers passed 25 runs each at capacities 1, 3 and 64 on Windows. A separate 30000-message W7 run produced checksum 1350075000. Short retries trade worker CPU time for fewer handoffs. These measurements cover this local workload.

## 2026-12-12 Phase 15B - SSA pipeline stages

- C11 SSA lowers each called pipeline's stage instances into IR. Stages with supported suspension points share the coroutine scheduler and Reactor. Stages using `recv_cancel` or `select` use the blocking task runtime. Both close their internal output channels on exit and release the pipeline wait group. The existing C11 topology code still owns channel creation and destruction.
- Source and file entry points now use SSA for supported pipelines. Unsupported SSA syntax can still fall back to AST C11. Cache key `phase15b-stages-v1`.
- Windows compileall succeeded and 210 tests passed in 166.83 s. The new pipeline test checks Reactor parking and automatic closure of the internal output channel. W7 also produced the expected checksum via the native build entry point at optimization levels 0, 1 and 3.
- W7 generates three SSA coroutines and prints `150025000` on both backends. Three Windows batches of seven timed runs measured AST medians of 42.24, 48.58 and 35.32 ms and SSA medians of 56.12, 60.87 and 52.58 ms. These include process launch. Ubuntu 24.04 GCC compiled and ran both generated programs with `-std=c11 -O3 -Wall -Werror -pthread`.

## 2026-12-12 Phase 15B - Socket handles and Reactor

- The interpreter and both C11 paths allocate positive Int32 handles on demand. Native buckets grow under the table lock and are released on last close. IDs advance across closes and wrap at INT32_MAX. The cache key is `phase15b-reactor-v2`.
- SSA stackless connect suspends during the handshake and validates SO_ERROR and the peer on resume. DNS resolution still runs synchronously. Timers use a min-heap, poll arrays are reused, and a wake signal interrupts waits on new watches, earlier deadlines and watched socket closes.
- Windows compileall and 209 tests passed in the final run (pytest 134.02 s). The four new tests cover growth and stale closes, connection refusal and retries, an earlier deadline, and a parked read during close. Ubuntu 24.04 GCC 13.3 ran the last three and the eight-client echo case with `-std=c11 -O2 -Wall -Werror -pthread`. Explicit receive length validation resolved a GCC array bounds warning for a one-byte read.
- Separate Windows checks ran Phase15NetworkTests.GROW with 4100 loop iterations (4101 simultaneous listeners, one client and one accepted socket) on all three paths. Both C11 paths also passed a forced ID wrap. SSA echo and close-wakeup executables each passed 40 runs.
- In temporary instrumented Windows SSA builds, a single spawned 500 ms timer followed by a channel send returned from lf_poll 31, 32, 30, 31, 32 times before this change and twice in each of five runs afterwards. An atomic counter immediately after the call was read on main return. This measures completed waits only. CPU use and wake latency were not measured.

## 2026-12-12 Phase 15 · Nested channel messages and mutable array references

- AST and SSA C11 channels now snapshot nested Text and Bytes fields in records, tuples, enums, Option and Result when all fields are supported. Only active branches are inspected. All non-inline fields share a single allocation. Mixed mutable containers and references keep their previous lifetime. Cache key `phase15a-messages-v3`.
- Six new channel cases passed in the 200-test run. The five supported shapes ran on both C11 paths under AddressSanitizer. At one million messages the Windows peak working set in `benchmarks/measure_buffers.py --case packet` changed from 112.11 MiB on each backend to 4.93 MiB on AST and 4.82 MiB on SSA. See README for methodology and limits.
- The type checker accepts explicit and implicit indexing of mutable array references and rejects writes through immutable references. Both forms use the existing dereference and index instructions. LLVM checks array bounds before checked reads, writes and element borrows using a freestanding trap. Final cache key `phase15a-mut-array-v4`.
- Added five tests covering reference updates, shadowed induction variables, immutable writes, bounds and LLVM/WASM execution. Compileall succeeded. All 205 tests passed in 111.95 s on Windows. A separate in-place sort with duplicate and negative values matched the interpreter in AST C11, SSA C11 and native LLVM at optimization levels 0, 2 and 3.

## 2026-12-12 Phase 15A · Buffer lifetimes and loop exits

- C11 channels snapshot direct Text and Bytes payloads after reserving a slot. The receiver takes ownership on dequeue. Local arenas can release these buffers at safe loop back edges or task completion. Escaping channel payloads, remaining queued messages and ordinary channels are released after the final task join. Pipeline channels keep their existing scoped teardown.
- SSA now finds nested loops using CFG predecessors, stores marks in resumable frames, preserves the initial value on zero-trip for loops and repairs forward uses after copy propagation. The cache version is `phase15a-buffers-v2`.
- Added six regressions. The cancellation test still applies its five-second bound to the combined interpreter and native runs, excluding four compiler invocations. On Windows, compileall succeeded and all 194 pytest cases passed in 322.36 s. All 12 C11 lifetime variants passed GCC syntax checks with `-Wall -Werror` and ran under Clang AddressSanitizer without memory access errors. Clang reported redundant comparison parentheses in generated AST C11.
- Added `benchmarks/measure_buffers.py` and recorded both sizes and both backends in the README. In one million iterations the SSA peak working set fell from 105.51 to 4.63 MiB for slices and from 112.11 to 4.93 MiB for cross-task bytes. The 96 MB loopback receive dropped from 106.97 to 5.93 MiB. These results cover specific workloads. General reclamation for nested payloads, long-lived escaping allocations and LLVM remains open.

## 2026-12-12 Phase 15A · Bytes and binary TCP

- Added immutable `Bytes`, byte offsets and slices, checked `text_from_utf8`, and binary TCP reads and writes in the interpreter and both C11 paths. SSA can park and resume these socket calls. Existing `text_slice` semantics are unchanged.
- In C11, values up to 16 bytes are inline. Longer views share storage. Eligible read and decode buffers use function or coroutine arenas. Fixed arena cleanup when a spawned AST task falls through. Bumped native cache keys to `phase15a-bytes-v1`.
- Native LLVM and freestanding WASM support encoding, slicing, indexing, length, and comparisons. Decoding and binary TCP currently require C11 or the interpreter. Escaping buffers still lack general reclamation.
- The baseline run passed 180 of 181 tests. The MPMC test could sample the completion counter before the final producer increment. It now waits for both producers and retains the count, total and latency checks.
- Added seven tests. On Windows, compileall succeeded and pytest passed all 188 tests in 113.09 s. Clang and Wasmtime executed the byte-view case. GCC `-std=c11 -O2 -Wall -Werror` compiled both C11 paths for byte conversions, channels, Reactor echo and a million-slice checksum. Both channel executables passed 20 runs each. These checks did not measure RSS or prove leak freedom.

## 2026-12-04 Phase 6D Part 1
- Updated token, AST, parser, module loading, type metadata, interpreter Python imports and CPython link discovery. Validation pending.

## 2026-12-05 Phase 7A 鍘熺敓澶氭牳骞跺彂杩愯鏃朵笌鏃犻攣 MPMC Channel

- Files: `lanflow/typesys.py`, `lanflow/interpreter.py`, `lanflow/fastvm.py`, `lanflow/monomorph.py`, `lanflow/backend.py`, `lanflow/ir.py`, `lanflow/ssa_backend.py`, `lanflow/compiler.py`, `benchmarks/run_benchmarks.py`, `tests/test_lanflow.py`, `docs/IMPLEMENTATION.md`, `reports/lanflow/lanflow_phase7a_update.md`.
- Behavior: added native C11 and SSA concurrency support across `Channel<T>` (cache-line-aligned lock-free Vyukov bounded MPMC ring buffer with `SeqCst` wakeup safety and strict non-power-of-two capacity enforcement), `SpawnStmt`, `AsyncExpr`/`AwaitExpr` (`Future<T>` with bidirectional `return` type inference), `select(...)`, `SelectStmt` (fair rotating poll loop + SSA CFG lowering), `Mutex<T>` (`mutex_get`/`mutex_set`), `Atomic<T>` (`atomic_add`), `CancelToken` (`cancel_token`/`cancel`/`is_cancelled` atomic polling cancellation), and deterministic `run_source(..., seed=...)` replay, with thread-safe one-time runtime init (`InitOnceExecuteOnce`/`PTHREAD_MUTEX_INITIALIZER`), locked spawn handle registration, join-before-free across all `return`/`?`/fallthrough exit paths, and heap safety (disabling per-function `LFArena` when concurrency is active), while preserving zero thread/atomic headers for non-concurrent programs via `_program_uses_concurrency()`.
- Reason: deliver Go/Erlang-class multi-core concurrency natively compiled to ISO C11 alongside deterministic interpreter replay under three-way equivalence (`Interpreter 鈮?AST C11 鈮?SSA鈫扖11`).
- Validation: `pytest tests/test_lanflow.py -q` passed 140 tests (31.36s), `unittest discover -s tests -q` passed 140 tests (30.240s), `compileall -q lanflow tests benchmarks` exit 0, `-std=c11 -O2 -Wall` zero warnings (incl. `test_captured_heap_arrays_maps_text_and_try_early_exit_lifetime` and 4-producer `channel(1)`/`channel(3)` contention stress); `benchmarks/run_benchmarks.py` measured `W3_c11_channel_50k_O3` at 29.279 ms and `W3_ssa_c11_channel_50k_O3` at 28.423 ms for 50,000 MPMC messages.
- Limits: MPSC/MPMC worker scheduling uses OS threads (`_beginthreadex`/`pthread`) rather than a user-space M:N coroutine scheduler; `CancelToken` provides low-latency atomic polling rather than preempting blocked channel/select waits; engineering toolchain (`pkg`/`IncrementalCache`/`fmt`/`LspServer`/`WASM`) belongs to Phase 7B.

## 2026-12-05 Phase 7B 鐜颁唬宸ョ▼鍖栧伐鍏烽摼锛坧kg / 澧為噺缂撳瓨 / fmt / LSP / Release & WASM锛?
- Files: `lanflow/pkg.py`, `lanflow/cache.py`, `lanflow/formatter.py`, `lanflow/lsp.py`, `lanflow/compiler.py`, `lanflow/cli.py`, `lanflow/llvm_backend.py`, `tests/test_lanflow.py`, `docs/IMPLEMENTATION.md`, `reports/lanflow/lanflow_phase7b_update.md`.
- Behavior: added `PackageManifest`/`PackageGraph`/`lanflow.lock` dependency graph & cycle checking wired into `load_file`; added SHA-256 transitive `IncrementalCache` & `--release` (`-O3 -DNDEBUG -s`) native builds; added idempotent 4-space AST formatter (`format_source`/`lanflow fmt [--check]`); added JSON-RPC 2.0 `LspServer` (diagnostics incl. `Borrowck`, hover, definition, completion, documentSymbol, formatting, stdio `Content-Length` framing via `lanflow lsp`); extended `llvm_backend.py` & `cli.py` with `wasm32-unknown-unknown` target layout/exports and aggregate/cast/array/record IR lowering.
- Reason: complete the Phase 7B developer toolchain and multi-target LLVM/WASM ergonomics atop the native concurrent runtime.
- Validation: `pytest tests/test_lanflow.py -q` passed 145 tests (32.54s), `unittest discover -s tests -q` passed 145 tests (31.286s), `compileall -q lanflow tests benchmarks` exit 0.
- Limits: `llc`/`wasm-ld` are not installed on this machine, so `wasm32-unknown-unknown` execution from `.ll` is unverified locally; formatting preserves standalone `//` comments and normalizes trailing inline comments away.

## 2026-12-05 Phase 8A & Phase 8B 运行时寿命加固 / 一等闭包 / Split-Struct 借用 / LLVM 降级扩展（含 GPT 协同修复与验收）

- Files: `lanflow/typesys.py`, `lanflow/interpreter.py`, `lanflow/borrowck.py`, `lanflow/backend.py`, `lanflow/ir.py`, `lanflow/ssa_backend.py`, `lanflow/llvm_backend.py`, `tests/test_lanflow.py`, `docs/IMPLEMENTATION.md`, `reports/lanflow/lanflow_phase8_update.md`.
- Behavior:
  - **Phase 8A**: replaced monotonic `LFThreadNode` tracking with self-reaping detached OS threads (`lf_rt_active` + `lf_rt_mu` + `lf_rt_cv`, Win32 `CloseHandle` / POSIX `PTHREAD_CREATE_DETACHED`); added loop-scoped `LFArenaMark` / `lf_arena_rewind` across `WhileStmt`/`DoWhileStmt`/`ForStmt` (`continue`/`break`, outer heap safety, `any_arena_used` monomorph fix); added deterministic CPython `PyValue` RAII `Py_XDECREF` across AST C11 and SSA→C11; added wakeable `recv_cancel(ch, tok) -> Option<T>` across Interpreter/AST C11/SSA→C11 with strict `tok->mu -> ch->mu` lock ordering and `SelectStmt` `lf_thread_yield_backoff`.
  - **Phase 8B**: implemented first-class closures (`LambdaExpr` / `Fn<...>` `{ env, call }`) across AST C11 and SSA→C11 (`env=NULL` zero-alloc when uncaptured, arena/heap escape separation, DCE-safe `closure.call`); upgraded `borrowck.py` to `(owner, path)` split-struct disjoint field borrowing with recursive in-place SSA `_emit_borrow_place` and `(*p).x = ...` deref field assignment; expanded `llvm_backend.py` with `%enum.*`, `tuple.make`, `borrow.*`, `deref.*`, `field.set`, and GPT-collaborative entry-block `alloca` storage slots, `deferred_phi_stores` ordering, and unified `load_val` reloading for mutable value-type records.
- Reason: eliminate LanFlow's primary runtime lifetime/refcount/cancellation bottlenecks while completing closures, fine-grained struct field borrowing, and valid aggregate LLVM IR lowering.
- Validation: `D:\anaconda\python.exe -m compileall -q lanflow tests benchmarks` exit 0; `D:\anaconda\python.exe -m pytest tests/test_lanflow.py -q` passed **157 tests in 36.73s**; `D:\anaconda\python.exe -m unittest discover -s tests -q` passed **157 tests in 34.770s**; `benchmarks/run_benchmarks.py` measured `W3_c11_channel_50k_O3` 25.926 ms and `W3_ssa_c11_channel_50k_O3` 24.926 ms; independent GPT (`sol`) final read-only audit returned `最终结论：通过` (`5 passed, 152 deselected`).
- Limits: LLVM CLI tools (`opt`, `llc`, `clang`, `wasm-ld`) are unavailable locally, so LLVM IR and WASM targets are validated structurally via generated-IR assertions.

## 2026-12-05 Phase 9A / 9B / 10 pipeline 流式并发 / 逃逸感知 Arena & 标准库 / SSA 无栈协程 / LLVM·WASM 实机执行

- Files: `lanflow/typesys.py`, `lanflow/interpreter.py`, `lanflow/monomorph.py`, `lanflow/ir.py`, `lanflow/backend.py`, `lanflow/ssa_backend.py`, `lanflow/llvm_backend.py`, `benchmarks/run_benchmarks.py`, `tests/test_lanflow.py`, `docs/IMPLEMENTATION.md`, `reports/lanflow/lanflow_phase9_update.md`.
- Behavior:
  - **Phase 9A**: completed native `stage`/`pipeline` execution across AST C11 and SSA→C11 (fixing `monomorph.py` stage specialization ordering, `_run_pipeline` `ReturnSignal`, `LFWaitGroup` teardown, and `_lf_args`/`_lf_raw` parameter isolation); upgraded pool scheduling to blocking-aware elastic growth (`_Thread_local int _lf_rt_worker`, `LF_RT_MAX_WORKERS = 256u`, `_lf_rt_enter_block`/`_lf_rt_exit_block`).
  - **Phase 9B**: added escape-aware local `LFArena` preservation for non-escaping concurrent functions/stages/tasks; added native stdlib builtins (`write_file`, `text_contains`, `text_split`, `text_replace`, `text_join`, `int_to_text`, `program_args`); fixed `&&`/`||` SSA short-circuit CFG lowering in `ir.py` and producer-join ordering in `Phase7A` stress test.
  - **Phase 10**: implemented SSA CFG Stackless Coroutines (`_LFCoro_<fn>`, `_state` `switch` dispatch, `LFCoroWaiter`, `lf_runtime_spawn_coro`, `_lf_rt_requeue_coro`, `lf_chan_park_recv/send`, `lf_future_park`) decoupling suspended waiters from OS worker threads; expanded `llvm_backend.py` with `Fn<...>` closures/captures (`@malloc` / `@_lf_wasm_alloc`) and fixed `%enum.<name>` return typing + exhaustive `match` `phi` predecessor edges in `ir.py`; added `W7`/`W8` macro benchmarks and local Clang 23.1.7 + Zig 0.14.0 + Wasmtime 48.0.11 end-to-end execution tests.
- Reason: close remaining runtime, stdlib, concurrency scalability, and real LLVM/WASM execution gaps.
- Validation: `D:\anaconda\python.exe -m compileall -q lanflow tests benchmarks` exit 0; `pytest tests/test_lanflow.py -q` **168 passed in 54.77s**; `unittest discover -s tests -q` **Ran 168 tests in 53.060s — OK**; `clang.exe` (23.1.7) and `zig build-exe` (0.14.0) + `wasmtime.exe` (48.0.11) compiled and executed closure+ADT binaries (`111`); `benchmarks/run_benchmarks.py` recorded `W7_pipeline_c11_O3` 22.382 ms / `W7_pipeline_ssa_O3` 31.853 ms and `W8_coro_pool_O3` 23.658 ms / `W8_ssa_stackless_coro_O3` 27.964 ms.
- Limits: stackless coroutines target single-frame `spawn`/`async` tasks suspending on `recv`/`send`/`await` rather than multi-level nested `async fn` call stacks; LLVM lowering of `conc.*`/`map.*` remains out of scope for this phase; Codex CLI audit timed out on `workspace routing discovery` so verification relied on local real toolchains (`gcc -Wall`, `clang`, `zig`, `wasmtime`) and full 168-test equivalence suite.

## 2026-12-05 Phase 11 (Wave 1A & Wave 1B) 跨函数嵌套 `async fn` 协程链与源码级 `#line` / DWARF 调试映射（GPT 协同开发）

- Files: `lanflow/ast.py`, `lanflow/parser.py`, `lanflow/formatter.py`, `lanflow/typesys.py`, `lanflow/monomorph.py`, `lanflow/interpreter.py`, `lanflow/ir.py`, `lanflow/backend.py`, `lanflow/ssa_backend.py`, `lanflow/compiler.py`, `lanflow/cli.py`, `tests/test_lanflow.py`, `docs/IMPLEMENTATION.md`, `reports/lanflow/lanflow_phase11_update.md`.
- Behavior:
  - **Wave 1A**: added `async fn` (`FunctionDecl.is_async`) across top-level functions and `impl` methods (preserving `async { ... }` expressions), returning `Future<T>` externally with `{concurrency}` effect enforcement, `monomorph.py` generic specialization, `interpreter.py` async dispatch, AST C11 wrapper workers (`_LFAsyncArgs_*`), and SSA CFG lowering (`ir.py` `conc.async` + `_LFCoro_*` + `lf_future_park_*`) enabling multi-layer nested async coroutine waiter chains without blocking OS worker threads.
  - **Wave 1B**: added optional `IRInstruction.span` attachment in `ir.py`, `debug_info`/`source_name` line-directive emission (`#line <n> "<file>"` deduplicated per source line) in AST C11 and SSA→C11, `-g` non-stripped GCC compilation in `compiler.py`, and `--debug`/`-g` CLI flags for `emit-c`/`build` while keeping default output (`debug_info=False`) unchanged.
- Reason: resolve multi-depth async composition and source-level native DWARF debugging gaps identified against production toolchains.
- Validation: `D:\anaconda\python.exe -m compileall -q lanflow tests benchmarks` exit 0; `pytest tests/test_lanflow.py -k Phase11 -v` **3 passed in 2.63s** (incl. 500 3-layer nested `async fn` chains on 4 OS workers and `objdump -Wl` DWARF `.debug_line` check for `demo_sort.lf`); `pytest tests/test_lanflow.py -q` **171 passed in 54.68s**; `unittest discover -s tests -q` **Ran 171 tests in 53.111s — OK**.
- Limits: stopped after Wave 1 per user request; Wave 2–4 (async socket/Reactor, full LLVM `map.*`/`conc.*` alignment, self-hosted bootstrap frontend) remain future milestones.

## 2026-12-07 LanFlow Wave 2: Native stdlib and nonblocking Reactor

- Files: `lanflow/typesys.py`, `lanflow/interpreter.py`, `lanflow/backend.py`, `lanflow/native_stdlib.py`, `lanflow/ssa_backend.py`, `lanflow/compiler.py`, `tests/test_lanflow.py`, `docs/PHASE12_REACTOR.md`.
- Behavior: added typed/effect-checked `now_ms`, `sleep_ms`, `env_get`, and eight TCP primitives to all three execution paths. C11 uses a locked 4095-slot socket table, heap-owned Text values, conditional Winsock/POSIX headers, and conditional Windows `-lws2_32`. SSA stackless tasks park positive timers and would-block accept/read/write calls; a dedicated `WSAPoll`/`poll` Reactor requeues ready frames. Worker growth in Reactor programs occurs only when a worker actually blocks. Invalid UTF-8 or embedded NUL from a socket read returns `err("tcp_read failed")` on all paths.
- Reason: provide timer and socket I/O while preserving Interpreter = AST C11 = SSA-to-C11 behavior, zero-warning GCC output, and pure-computation header/link isolation.
- Validation: `D:\anaconda\python.exe -m compileall -q lanflow tests` exited 0; `D:\anaconda\python.exe -m pytest tests/test_lanflow.py -k "Phase11 or Phase12" -v` passed 6 tests in 7.49s; `D:\anaconda\python.exe -m pytest tests/test_lanflow.py -q` passed 174 tests in 59.36s. Phase 12 directly checked Windows GCC `-std=c11 -O2 -Wall -fsyntax-only` with empty diagnostics. Ubuntu 24.04 GCC 13.3 compiled generated AST and SSA loopback programs and the SSA 500-timer program with `-std=c11 -O2 -Wall` and empty diagnostics; loopback returned 8, timer returned 500 (POSIX exit status 244). Details: `docs/PHASE12_REACTOR.md`.
- Limits: `tcp_connect` is synchronously blocking until connection completes, then its socket becomes nonblocking. Socket handles are process-local and capped at 4095 live slots. TCP reads and writes are single operations, so applications must loop for complete messages. Native Text reads require valid NUL-free UTF-8; heap-owned Text values currently remain allocated for process lifetime.
## 2026-12-07 LanFlow Wave 3: LLVM Map and native concurrency ABI

- Files: `lanflow/ir.py` (verified exact existing SSA op/argument shapes; no edit), `lanflow/llvm_backend.py`, `lanflow/llvm_rt.py`, `lanflow/compiler.py`, `lanflow/typesys.py`, `lanflow/backend.py`, `lanflow/ssa_backend.py`, `tests/test_lanflow.py`.
- Behavior: LLVM now lowers `Map<Text|Int32, V>` through byte-value C ABI calls, `Option<T>` through `{ i1, T }`, and channel, spawn, async task, await, select, atomic, and mutex operations through conditional runtime declarations. Missing direct Map index reads and `unwrap(None)` abort. Lifted tasks unpack heap argument records and complete futures; only the real `main` initializes and joins the runtime. `build_llvm_native_source` writes `.ll`, adds `llvm_rt.c` only when an `@lf_llvm_` symbol is used, and builds a native executable with Clang. The type checker accepts `len(Map<K,V>)`, and both existing C11 emitters read the Map state length.
- Reason: align LLVM with the existing SSA Map and concurrency IR and validate actual native execution while preserving independent pure LLVM/WASM output.
- Validation: `D:\anaconda\python.exe -m compileall -q lanflow tests benchmarks` exit 0; `pytest tests/test_lanflow.py -k "Phase10 or Phase11 or Phase12 or Phase13" -v` 12 passed, 164 deselected; `pytest tests/test_lanflow.py -q` 176 passed; Phase 13 built and ran native Clang executables for Text/Int32 maps and concurrent aggregation, matching `run_source`. Clang used `-std=c11 -O2 -Wall -Werror` with no diagnostics. The existing native LLVM and independent `wasm32` `-nostdlib` execution tests passed. A pure Array program emitted no `@lf_llvm_` symbols for either target, and an Option-only program built without `llvm_rt.c`.
- Limits: the native select implementation polls ready channels at 1 ms intervals; the runtime grows to at most 256 worker threads and allocates Map, channel, future, mutex, and atomic objects for process lifetime. Native Map and concurrency execution was validated on Windows with llvm-mingw Clang; their POSIX C11 branch and WASM concurrency linking were not executed in this run.

## 2026-12-07 LanFlow Wave 4: self-hosted lexical and structural frontend

- Files: `lanflow/typesys.py`, `lanflow/interpreter.py`, `lanflow/backend.py`, `lanflow/ssa_backend.py`, `lanflow/ir.py`, `bootstrap/lanflow_front.lf`, `bootstrap/lanflow_front.exe`, `bootstrap/lanflow_front_ast.exe`, `tests/test_lanflow.py`, `benchmarks/run_benchmarks.py`, `benchmarks/wave4-2026-12-07.json`.
- Behavior: added pure `text_len`, `text_byte_at`, and `text_slice` with UTF-8 byte semantics, bounds clamping, and C11 Arena or heap allocation. The LanFlow-written frontend reads its input using `program_args` and `read_file`, scans comments, literals, names, keywords and operators, recursively checks declaration and delimiter structure, and reports token and declaration counts or an error line. Both AST C11 and SSA release builds parse all 15 `examples/*.lf` files and the frontend itself; the SSA executable reports `ok tokens=2931 fns=15 records=2 enums=0 pipelines=0` for its own source. Fixed SSA loop invariant code motion to use control-flow loop membership, and excluded dead phi chains from emitted C11 temporaries.
- Reason: enable the first native, LanFlow-written frontend milestone while maintaining Interpreter/AST C11/SSA parity and zero-warning GCC output.
- Validation: `D:\anaconda\python.exe -m compileall -q lanflow tests benchmarks` exited 0; `pytest tests/test_lanflow.py -k "Phase13 or Phase14" -v` passed 5; `pytest tests/test_lanflow.py -q` passed 179 (the prior 176 remain passing). Phase 14 additionally checked both generated frontends and byte primitive programs under `gcc -std=c11 -O2 -Wall -fsyntax-only` with empty diagnostics, native parsing of all examples and self, malformed inputs, and `text_slice` in a concurrent SSA worker. W9 on the 10,549-byte frontend source measured Python `parse_source` at 16.301 ms median (5 runs) and one native process execution at 19.856 ms; full benchmark output: `benchmarks/wave4-2026-12-07.json`.
- Limits: the native frontend validates lexical and structural syntax and does not perform the Python host parser's full expression grammar, AST construction, type checking, or semantic analysis. W9 compares different validation depth and includes native process startup, so its timings are descriptive rather than a parser-only speedup claim. `text_slice` without a local Arena uses persistent heap storage; returned slices may contain partial UTF-8 sequences, represented by surrogate escape characters in the Interpreter.

## 2026-12-07 LanFlow Phase 14 polish and release readiness

- Files: `lanflow/cache.py`, `lanflow/compiler.py`, `lanflow/formatter.py`, `tests/test_lanflow.py`, `benchmarks/run_benchmarks.py`, `README.md`, `docs/ROADMAP_TO_BEST.md`, `benchmarks/BENCHMARK_PLAN.md`, `ACF_CHANGELOG.md`.
- Behavior: bumped the incremental cache version to `phase14-v2` and included link libraries, debug mode, and the effective debug source name in native build keys; preserved trailing `//` comments while rejecting block comments or any unpreserved line comment before `fmt` rewrites a file. Retained the existing AST C11 fallback for stage/pipeline topology under `--via-ssa` and renamed future W7 benchmark output to `W7_pipeline_via_ssa_fallback_O3`. Refreshed current capabilities and Phase 15+ limits in the documentation. Historical benchmark JSON and earlier changelog entries remain intact.
- Reason: prevent stale binary cache hits and silent comment loss, and make release documentation and benchmark labels accurately describe implemented paths.
- Validation: `D:\anaconda\python.exe -m compileall -q lanflow tests benchmarks` exited 0; `D:\anaconda\python.exe -m pytest tests/test_lanflow.py -q` passed 181 tests (including two new regression tests); `D:\anaconda\python.exe -m unittest discover -s tests -q` passed 181 tests. GCC `-std=c11 -O2 -Wall -fsyntax-only` produced no warnings for AST and SSA C11 output of `examples/hello.lf`, `bootstrap/lanflow_front.lf`, and W7 pipeline. Focused cache/formatter tests passed 4/4 after the final assertion edit. Related historical benchmark artifact: `benchmarks/wave4-2026-12-07.json`.
- Limits: the formatter deliberately refuses block comments and any trailing comment it cannot safely retain; the W7 `--via-ssa` topology path remains an AST C11 fallback. The new W7 report name will appear on the next benchmark run; no new performance numbers were claimed here.
