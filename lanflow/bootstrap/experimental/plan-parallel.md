# Explicit parallel execution of proven v2 stages

`lf_plan_run_v2_parallel` has the exact same argument and frame layouts as
`lf_plan_run_v2`. It is a separate symbol: ordinary v2 and the R6/R7
entries are not silently routed through it. The language compiler must
certify an entire closed region; its contract is still in plan-v2.md.
Not suitable for callbacks which depend on external events, arbitrary TLS,
thread identity, a foreign runtime's error slot, blocking, escaping captures
or cancellation. Only total, nonallocating leaf computations can assume the
worker path introduces no per-thread arena loss.

* Each stage gets one OS worker. A worker is the sole writer of its frame,
  and only the sink receives private mutable output slots. The workers
  compute outside a domain-local mutex. The mutex protects all bounded FIFO
  transitions, close state, and park registrations. One successful send or
  receive advances one item; a full/empty queue parks its worker on a
  condition variable (no user-level waiting for a core). Per-stage
  notifications target the correct waiter. A successful send is never
  delayed/batched across a source-level acknowledgement.
* Every park, wake, completion and close is serialized under that same
  mutex. A wake unregisters its recipient before signalling. If every
  remaining live worker is registered as blocked, no callback is running
  or runnable: report STALLED, do not manufacture a close. Spurious wakes
  recheck registration and the stop flag. This assumes the compiler ruled
  out outside wakeups. No FIFO fairness across distinct program runs or
  hard execution-time bound is promised; progress of runnable OS workers
  requires scheduler service.
* Acquire all queues, conditions and threads before releasing a start
  barrier. If OS resources are unavailable, join every still-gated worker
  and release the private resources before trying serial once. Once the
  barrier opens, there is no fallback/replay: failures wake all necessary
  waiters, all workers join, and a failed run never publishes output.
  A stage error closes its input with its cause and closes its output
  normally; buffered outputs drain before a closed receive yields zero.
  A fatal send reports its cause; if the graph finishes with multiple
  ordinary stage errors their reporting order is stage order, not when
  they raced. Sources with observable error ordering outside that proof
  must use the original language runtime.
* Windows process affinity and Linux caller CPU affinity with at most one
  usable processor choose the serial scheduler before starting workers;
  on other POSIX hosts use online processor count. Unknown affinity also
  chooses serial. Affinity is a hint, not a CPU reservation or cgroup quota
  detector. On a busy machine, or when each item has little compute per
  handoff, parallel may be slower. Threads are created per graph call;
  this is not a persistent pool. Outputs remain private until all joins.

Run `plan_parallel_contract_test.c` directly with C11 (+ pthread on POSIX).
Tests force overlap of two stage callbacks, failure after partial private
updates, early sink stall, explicit close + drain, child TLS isolation,
correct join order and create-failure fallback before callback #1.
The actual three-way program gate is `check_v2_program.py --parallel` with
the same arguments as R8. It emits ordinary, serial-plan and parallel-plan
modules and checks small inputs, including short files and different
compute counts, without collecting timing. The additional in-process
probe invokes **the parallel symbol** with the real generated descriptors.
The small input/instrumentation tests do not establish speedup on any
benchmark. No cross-language timing is part of either gate.
