# Pipeline specialization is a representation change, not a scheduling proof

LanFlow allocates each graph edge anew inside the pipeline invocation, then
passes that handle to one parameter of each endpoint. This excludes pre-existing
aliases from other arguments, but says nothing about what the stage does next.
The direct backend checks *one parameter at a time* before allowing the bounded
Int32 SPSC representation. Every occurrence must be a synchronous typed send
(or producer close), or a synchronous typed receive, in its proper direction.
Assigning, storing in an aggregate, passing, or capturing that channel fails
the check. A same-name binder is conservatively rejected or rejected earlier
by the checker. A parameter with a shadowed builtin or unknown use fails too.

A stage can independently select on a different channel, launch a task, or
register a defer. Such a subtree is allowed **only when it does not mention
the port being proved**. The outer check already rejects creation of an alias,
including one hidden in a closure or record; an external argument cannot
already contain the freshly created edge. These facts justify changing the
queue representation, *not* moving a call across that subtree. Synchronous
try/catch is also eligible: each arm is checked and the runtime retains
catch-aware send, receive-on-closed, and stage error cleanup. The runtime
may still choose a generic queue; typed call sites must handle that fallback.

## What this does not justify

* Whole-batch progress: a producer sends one word and waits on an atomic;
  the consumer must receive that word and acknowledge before the next send.
  Waiting to receive two words before returning the first can deadlock.
* Treating a failed consumer as ordinary end-of-stream: a full queue can leave
  the producer asleep. The wrapper must close its input with the original cause.
* Stage fusion or moving output publication across an effect: deleting the
  inter-stage blocking point can reorder I/O, atomic observations, cancellation
  or faults. Being the sole reader/writer is insufficient even for a linear
  graph. Commutativity of the numeric transforms does not prove commutativity
  of the entire execution.

No graph stage, thread, queue operation, error check, capacity, or application
expression is eliminated by this proof. It only changes which existing
constructor can be selected. Reproduce with `bootstrap/check_spsc_lowering.py
--compiler <build>/lanflow-front` and `bootstrap/check_direct.py` using
`--suite codegen --cases bootstrap/pipeline_progress_cases.json` on the
matching compiler and runtime at O0 and O3. The latter tests progress across an
atomic acknowledgement, task/defer effects and failed-consumer wakeup.
