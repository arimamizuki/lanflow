# Developer-only closed-chain step executor

**Not a backend switch.** Neither the production runtime nor the default
LLVM emitter constructs this domain. Sources and sinks in the bridge are
handwritten; the interior relay is real LLVM emitted by the separate
experimental frontend. An eligible relay alone is not proof that replacing
its surrounding program's threads is legal. There is no W1/W4 speed claim.

## Unit of execution

The executor owns private positive-capacity Int32 FIFOs, one reader and
one writer per edge, and one mutable continuation frame per stage. Its
ready list is FIFO. A stage may commit at most the configured positive
number of operations per turn before yielding. There is one queue slot per
actual value: sending adds exactly one item, receiving frees exactly one
slot. No block of inputs is prefetched, and a pending transformed value is
not recomputed on resumption. Closed, drained Int32 receive returns zero.
Blocked stages are not busy-polled. A successful send wakes a parked reader;
a receive wakes a parked writer; close wakes either. Because all domain
state is owned by one executor in this experiment, these operations do
not involve OS thread handoffs. This says nothing about optimal throughput
or CPU-parallel compute workloads.

The step callback takes a frame pointer, an event and an Int32. POLL=0,
RECEIVED=1, SENT=2, CLOSED=3. It returns the next request: RECV=0, SEND=1,
CLOSE=2, DONE=3; invalid events return -1. The executor reads frame[2] for
the pending send word. It issues an acknowledgment only when that individual
operation commits; blocking leaves the pending request and value untouched.
Unused actors are never restarted. Explicit close is acknowledged; wrapper
close on exit is idempotent.

## Error ownership and observable behavior

The host saves caller TLS around each callback. Each logical stage has its
own stored error. On failure, the host closes that stage's input with the
original cause and closes its output as a normal stage exit would. If a
producer fails sending to this closed input, a catch-mode stage retains the
cause; an uncaught/fatal send returns a distinct FATAL_SEND outcome. The
experimental executor does **not** itself terminate a process. No local
catch handler, custom defer, stack unwinding, task result or output binding
is implemented. When all stages finish, the first error in stage join order
is returned; caller TLS remains untouched. Foreign or blocking callbacks
could bypass restoration and are not allowed.

Preflight rejects missing callbacks, repeated frame addresses, flagged effects
and non-positive capacities before any callback runs. The caller must still
prove the frames are distinct **and non-overlapping**, are exclusively owned
and initialized for this ABI, and that every graph endpoint is internal.
Zero rejection flags do not establish any of this. The proof would also
have to exclude clocks, IO, mutable shared memory, external observation or
cancellation, spawning, select, unknown calls, catches/defers, nonterminating
individual steps and thread-local/identity observations. Proven-safe private
sink outputs would need their own binding and publication contract. Shared or
zero-capacity channels, arbitrary DAGs, fan-in/out, outside observers,
externally waking tasks and source-level cancellation must keep the old path.
A stalled ready list can represent a real deadlock (e.g. an early-success
consumer leaves a still-open full input); STALLED is a harness diagnostic,
not success, an invented close, or permission to replay a partially executed
graph. If proof fails, decline **before** execution.

## Reproduction

The normal direct selfhost gate builds runtime_step_domain_test.c, a
test-only executable. It covers order, exact once, capacity, different
turn budgets, error close, explicit close, join order, unsupported effects,
duplicate frame rejection, deadlock diagnostics, fatal error classification
and independent domains running on simultaneous OS threads. Ordinary
language programs remain on the original runtime.

With a compiler from the companion emitter change, run
`cmake -DFRONT=<stage3> -DCLANG=<clang> -DOUT=<empty-output-dir> -P experimental/check_generated_step_domain.cmake`
from bootstrap. The script compiles the emitted relay with the domain bridge
and checks exact values across 112 budget/capacity combinations including
Int32 wrap boundaries, explicit close and drained receive. This is functional
interoperability, not a proof or measurement for an entire application.
