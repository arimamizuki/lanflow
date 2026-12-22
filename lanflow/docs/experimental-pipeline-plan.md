# Compiling a closed pipeline (explicit experimental backend)

This builds an **entire source-derived plan**: application entry, stage steps,
ordered callback table and FIFO capacities. It does not use C translation or
handwritten stage shims. Try it from the LanFlow source directory:

    <build>/lanflow-front bootstrap/experimental_plan.lf --emit-pipeline-plan > plan.ll
    clang -O3 -pthread plan.ll bootstrap/experimental/plan_runtime.c -o plan
    ./plan

The example sends 1 through 17, maps each word to 3*x+1, and sums to **476**.
Its ordinary main returns that Int32, so its process exit status is **220**
on POSIX. On Windows omit -pthread and use the local Clang/EXE names.
The companion host test calls lf_plan_execute repeatedly and inspects all
32 bits in the resulting frame. Debugging, differential tests and timings
must label this mode separately from ordinary direct LLVM.

## Eligibility and proof

The checked whole program must contain one main and one linear pipeline of
2–64 stages, without any other declarations or external effects. The proof
reconstructs the chain from edges, not declaration order; no fan-in/out,
cycle, feedback, repetition, unconnected stage, or unmatched rate. The
downstream stage's positive decimal capacity is used on each edge. Only
literal nonnegative, equal Int32 trip counts and scalar wraparound arithmetic
are supported. Zero trips require neither a send nor a receive.

* The source takes just its private output channel. Each iteration sends
  exactly one pure word derived from its induction variable or literals. It
  may explicitly close the output after the loop, then return without a value.
* Each optional relay obeys the explicit recv/compute/send step contract in
  experimental-stage-steps.md; it retains a pending word on backpressure.
* The sink starts a local Int32 accumulator at zero. Each iteration receives
  exactly one Int32, then updates that accumulator with a total word operation.
  Only after the loop does it store the final accumulator in the sole result
  slot. A narrower binding cannot qualify even when the value goes unused.
* Main must have exactly the fresh atomic(0) binding, one pipeline call with
  the result slot as its only external argument, and the post-join load of
  that very binding. The sink is the only stage receiving it and writes once.
  No other code can observe the slot before joining. Thus replacing the
  atomic with private frame word 3 preserves its only observable value.
  Multiple calls, aliases, additional stores/loads, captures, I/O, faults,
  cancellation and hooks escape this proof; the experimental command refuses
  the **whole program** rather than emitting a partially optimized module.

On this domain each private edge has one reader and writer, positive capacity,
identical counts and FIFO order; no stage can fail under successful resource
allocation. Inductively each stage sees exactly its predecessor's stream.
A blocked stage cannot depend on an external observer. The host still honors
capacity, individual publication/consumption, explicit and automatic close.
This argument does not justify changing any ordinary pipeline's schedule.

## ABI and limits

lf_plan_execute(int32_t *out) forwards the immutable callbacks and capacities
to the separate host. The host allocates fresh zeroed 4-word frames for
**every** invocation. On success status is zero and optional out[0..3] is
the terminal sink snapshot; out[3] is the full signed LanFlow result. Status
is distinct from that result. Each callback uses the R5 event/ACK ABI. A
zero-initialized source materializes its first pending value on initial POLL;
later polls at that boundary are bitwise idempotent. SENT alone advances its
induction index; RECEIVED alone updates the sink. Frames and rings are not
kept globally. A host failure is not permission to replay; module main traps
rather than returning a stale result. Resource consumption/failure timing is
not promised identical to native threads. No automatic fallback after start.

Run bootstrap/check_pipeline_plan.py with --compiler <build>/lanflow-front
to compare emitted executables at O0/O3, verify LLVM IR, and check rejection
and checked-narrowing failure paths. General source/sink logic, variable trip
counts, observers, live aliases and non-linear topology require new proofs;
this mode intentionally does not replace the default thread backend.
