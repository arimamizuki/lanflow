# Plan ABI v2: multiple captures and delayed result publication

The host exposes a separate symbol; R6 and R7 modules retain their original
entry points and frame shapes.

    int32_t lf_plan_run_v2(stages,fns,caps,nspans,spans,
                           nscalars,scalars,nresults,out)

* counts and scalar values are i32; source loop bounds are independent of
  payload length. A negative scalar is not a malformed span length.
* Each span has the target ABI layout `{ptr,i32}`: a valid immutable byte
  backing store and its true length in bytes. A zero-length span may be
  null. Read-only spans can overlap each other. The contract does not grant
  an unchecked read: use the original language's bytes_at semantics,
  including its out-of-range return, unless a stronger range proof exists.
* Each callback receives a distinct frame `{[4 x i32],ptr,ptr,ptr}`. The
  first four words have the prior prefix semantics. Following are the span
  table, scalar table, and a pointer to zero-initialized **private** result
  words. That last pointer is null outside the sink. A compiler must not
  emit an index outside any table, retain an address, mutate captures, or
  pass a pointer to an unproven callee. Native pointers are not validated
  as memory allocations by this API.
* The caller must keep all inputs live and immutable until this synchronous
  function returns. This includes the span descriptors, their backing
  memory, scalar table, and static callback/capacity tables. The output
  buffer must be a *private plain temporary*, at least nresults i32s; it
  must not overlap any input. Two through 64 stages, at most 64 spans or
  scalars each, one through 64 output words; positive edge capacities only.
  Proof failure selects the old path before entering the host. Capacity
  zero in the raw API is rejected before any callback.
* Results are copied only after all stages have successfully finished. On a
  stall, failed send, callback error, or allocation failure, the host returns
  nonzero; no result is copied and a partially executed graph is never
  replayed. There are no cross-call caches, static buffers, or new worker
  threads. Queues still enforce single-item FIFO/backpressure and close.
* This copy is **not an atomic multi-object store**. After it, the generated
  wrapper must publish each result using the original destination and
  source store order. Replacement is valid only if the original stores
  could not be independently observed before join (including by an alias),
  and no reachable error could make a partial publish observable. A pure
  native helper may be reused only when its full transitive behavior is
  established: a helper setting a different translation unit's TLS error
  cannot be correctly handled by this host. A language stage with an
  external observer, cancellation or unproved effects must remain native.

The ABI supports multiple spans/results beyond any individual emitter
subset. An ABI test covering two spans must not be reported as automatic
compiler support for such programs.

Tests: compile `plan_v2_contract_test.c` directly (POSIX: add `-pthread`).
For a compatible whole program with the file/n/rounds/reps CLI and
two comma-separated observable results, run `check_v2_program.py --front
<front> --runtime <matching llvm_runtime.o> --clang <clang> --fixture <lf>
--out <scratch>`. It executes unchanged, separately compiled threaded and
eligible plan modules on tiny inputs, then checks the actual continuation
tables with independent concurrent invocations against the obtained
full-width answers. The test discards elapsed-time output and does not
time or rank workloads.
