# Closed pipeline host (opt in)

For a whole program the experimental front end can prove closed, use
`lanflow-front program.lf --emit-pipeline-plan > plan.ll`, then link
`clang -O2 plan.ll experimental/plan_runtime.c -o plan` (add
`-pthread` on POSIX). Unlike the relay-only R5 probe, this object contains
**all** stage bodies and the actual source-language result path.
The host does not implement any source, transformation or sink.

Normal `--emit-llvm` is unchanged. Unsupported graphs are rejected by the
explicit plan emitter **before execution** and should use that normal route.
No native replay is safe once a plan has started. Do not link the experimental
host into ordinary programs merely because their source contains a pipeline.

**ABI.** `lf_plan_run(n, fns, caps, out)` takes `n` event callback pointers
in chain order and exactly `n-1` positive i32 capacities. The destination
stage's capacity is used, just as on the native path. Each invocation owns
`n` disjoint four-word zero-initialized frames and one bounded FIFO per
edge. Frame fields are count, pending/closed phase, pending value, and
private sink accumulator. On success (status zero) the optional four-word
output buffer receives the sink frame. The emitted program returns the
accumulator, corresponding to reading its private atomic after joining;
the host does not publish intermediate values.

The scheduler commits and acknowledges single queue operations. Blocked
offers remain in the frame, an explicit close is acknowledged once, and
wrapper close is idempotent; buffered words drain before a zero-valued
closed receive. Joining follows chain order only because successful plans
admit no stage errors: any future extension that admits stage failures
must retain *source join order* even for topologically reordered declarations.
Callback failures and stalls are **diagnostics**, never successful outputs.
Existing scheduler probes exercise cause propagation/TLS/close interleavings in the
model separately. Generated callbacks may not use native TLS, observe thread
identity, depend on outside events, or call arbitrary native code. The C ABI
by itself proves neither those conditions nor that the callback arrays match
the source program. Source-level cancellation or shared observable effects
are not implemented here. Partial or malformed graphs are not admissible.

**Reproduce the paired test** (paths may be absolute):

```
cmake -DFRONT=<selfhost front> -DCLANG=<clang> -DRUNTIME=<llvm_runtime.o> \
  -DOUT=<scratch directory> -P experimental/check_pipeline_plan.cmake
```

The script uses the same LanFlow input for normal threaded and plan modules,
compares real process exits at -O0 and -O3, and runs the compiled plan
concurrently (4 independent callers, 24 repetitions each). On Windows the
example's exit is 476; POSIX exposes 220 through the process exit, so the
probe also checks the full 32-bit result (476) and receive count (17).
It checks malformed descriptors, stalls, callbacks failing, untouched output
on failure, and restoration of outer TLS with separate, intentionally invalid
host inputs. Those tests do not make exceptions a supported source feature.
Override FIXTURE, COUNT and SUM to test another admitted program. For example, 'experimental/plan_two_relays.lf' takes 31 inputs through two transformations with capacity one on every edge; COUNT=31 and SUM=1581. No performance
claim follows from these functional tests.

## Dynamic Bytes capture

An admitted graph can consume an immutable byte span supplied by its original
LanFlow caller. Its generated host module retains normal program arguments,
runtime calls, and result handling; link **both** the matching ordinary
llvm_runtime.o and experimental/plan_runtime.c for this kind of artifact.
The explicit dynamic ABI is

    i32 lf_plan_run_bytes(i32 stages, ptr callbacks, ptr capacities,
                          ptr immutable_bytes, i32 byte_length, ptr out4)

No byte-to-word array conversion is involved. Pointers refer to initialized
storage of at least byte_length bytes. Null is legal for an empty span;
negative lengths, null nonempty spans and overlap with the optional four-i32
output are rejected before callbacks. The ABI cannot prove a C pointer's
allocation extent or immutability: the compiler/owning caller proves the
byte pointer and length belong to the *same* live value, no concurrent writer
exists, and the synchronous join ends before releasing it. The callback
frame is { [4 x i32], ptr, i32 }; only its own count/pending/value/accumulator
are mutable. All stage and queue state is fresh per call. Existing scheduling,
backpressure, close/drain and fail-stop rules apply without shared input
cursors. Even when a sink finishes early, no result leaves the host before
all stages join successfully. A single private result slot is supported;
multiple mutable outputs, external observers, cancellation, arbitrary helper
effects and unproven input strides are not admitted by this ABI alone.

Check using python experimental/check_plan_bytes_host.py --front <compiler>
--runtime <same-build-llvm_runtime.o> --clang <clang> --out <scratch-dir>.
This runs O0/O3 real CLI/native comparisons and 220 invocations per level of
the actual generated callbacks with distinct inputs including empty spans,
embedded zero, nonaligned starts and 255. Only the separate concurrency probe
exports an extra descriptor wrapper; that wrapper is not used by the CLI tests.
