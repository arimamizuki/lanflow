# Standalone resumable Int32 relay (experimental)

With a verified direct build, run:

    lanflow-front bootstrap/experimental_step_relay.lf --emit-stage-steps > relay.ll

This emits a *separate* LLVM module of eligible step functions, not an executable
pipeline. Ordinary --emit-llvm and the default native driver still use normal
stage threads. Unsupported stage shapes emit no step; use the normal lowering.
A function being present proves only its local transformation, not the safety
of putting an arbitrary pipeline on a cooperative executor.

Eligible stage: exactly two Channel<Int32> parameters in receive/send order;
one nonnegative literal-bounded loop starting at zero; each iteration binds
one direct Int32 receive (implicit or explicit **Int32** binding, never a
narrowing conversion) then sends a total wraparound expression of the value
and decimal Int32 constants via +, -, *, &, | or ^. Optional terminal explicit
close of the output and value-less return are preserved. No helper calls,
division, extra receives, conditional publication, foreign effects, captures,
shared atomics, resource acquisition, or unwinding are moved.

## ABI and ownership

    int32_t lf_step_NAME(int32_t frame[3], int32_t event, int32_t input);

Each invocation gets separate zero-initialized writable frame storage. Only
one executor may own it at a time. The fields are committed send count, phase
(0=no pending, 1=pending, 2=explicit close acknowledged), and pending word.
When SEND is requested, the host reads frame[2] without mutating any field.
POLL is event 0 and always returns the current request without changing state.

| Request | Host action | Success acknowledgement |
|---|---|---|
| 0 (receive) | Try one receive; closed+empty Int32 produces zero | 1, input = received word |
| 1 (send) | Try publishing exactly one pending word | 2 |
| 2 (explicit close) | Perform the terminal close | 3 |
| 3 (done) | Run ordinary stage completion/automatic close | none |

Each acknowledgement returns the *next* request. A mismatched event returns
-1 without writing the frame. An empty/full queue is not success: park/wake or
poll later without acknowledgement. A failed send, cancellation or host error
is not an acknowledgement either. The host must preserve the cause in the
failing invocation, handle cleanup/join ordering and not resume that frame.
The step emits no allocations or calls and never stores a host-local pointer.
It neither knows about nor modifies the thread-local runtime error slot.

## Acceptance and limits

Run python bootstrap/check_stage_steps.py --compiler <build>/lanflow-front
with a matching LLVM toolchain. The checks compare accepted and excluded
forms, exercise zero length, repeated polls, bad/duplicate ACKs, independent
interleaved frames, terminal close and wraparound. They also run a dropped-
variable narrowing example via the *normal* backend: 7 succeeds, -1 traps.

The closed-domain test driver may exercise this step with separate source and
sink shims. Those shims are not automatically extracted from the original
program. An automatic scheduler still needs per-invocation graph/alias proofs,
host-supported source/sink lowering, external synchronization and TLS/error
contracts, bounded queues with progress, and target-specific measurements.
No default throughput improvement follows merely from generating a step.
