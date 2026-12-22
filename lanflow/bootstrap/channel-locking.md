# Channel synchronization invariants

A channel owns the mutex protecting its ring state, closed/error state, receipt
counter, wait groups and observer count. Ordinary send, receive and close on
unobserved channels require no process-wide mutex. The send and receive
conditions on a given channel always wait on that channel's mutex. Buffered
receives free one slot; zero-capacity receipts keep the existing broadcast to
wake both the offer owner and a competing sender. The readiness, close and
acknowledgement policies are unchanged.

**Multiway select.** Before inspecting a case, acquire every distinct channel
mutex in ascending address-key order (uintptr_t on the supported native
targets). All channel objects remain arena-owned until the workers join. The
separate lock list is sorted and deduplicated; the case list is not. Scan and
take run under the entire set, in the existing round-robin order, so ordinary
receivers or other selectors cannot interleave between a readiness test and
its commit. This also preserves an atomic negative poll. The round-robin
counter is guarded by the process mutex as before.

**Sleeping.** Compound operations acquire the process mutex *after* their
channel mutexes. A selector increments each watched channel's observer count
under both locks, drops all channel locks, then waits on the shared condition,
atomically releasing the process mutex. A sender/closer holds the changed
channel's mutex; if the channel has observers it must acquire the process
mutex to notify. Thus a change either precedes the scan or can notify only
after the waiter can receive it. A cancelled-token receive uses the same
handoff, checking token state under the process mutex. On wake both forms
release the process mutex *before* reacquiring any channel. Registration may
briefly outlive a wake: an extra notification is harmless, because the
receiver always rescans its predicate. Cancellation does not take a channel
lock. Values already buffered still win over cancel/close.

**Lifetime and costs.** Channel creation registers the initialized mutex in a
process list. Teardown destroys only initialized native conditions and
mutexes, after joining workers and before freeing the arena. This removes
one lock shared by unrelated ordinary operations, not all sharing: an
observed channel may still wake unrelated compound waiters. Wide selects
sort O(n log n) lock keys and may allocate; the first eight cases need no
temporary heap. Each channel now stores a mutex and a registry link. These
tradeoffs need final end-to-end measurement; this change does not establish
a performance result.

**Checks.** The selfhost runner exercises ordinary and compound wakeups in
the C probe and compiles direct_channel_locking.lf at O0 and O3. The C
locking probe tests independently progressing channels, crossed and repeated
cases, competing plain receivers, buffered/rendezvous channels, close, exact
once delivery, and clean teardown. The existing notification and cancellation
probes remain enabled.
