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
host into the standard threaded runtime.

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
