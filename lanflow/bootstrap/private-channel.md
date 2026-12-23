# Compiler-private positive-capacity Int32 pipeline edge

The constructor lf_channel_spsc_i32 is a proof-carrying internal ABI, not a
replacement for lf_channel. The caller must have proved that the handle is
fresh and cannot escape, that the sole writer and sole reader are synchronous
stage endpoints, and that only direct Int32 sends/receives plus their permitted
close paths can reach it. Ordinary channels, including externally supplied
typed channels, continue to support arbitrary producers, consumers, select,
cancel, errors and rendezvous. If the requested capacity is zero or the
required lock-free words / OS wait facility are unavailable, the constructor
returns the general implementation. Negative capacity retains its diagnostic.

The private object embeds the original channel header for its lock, first
stage-error publication and arena teardown; it owns inline-Int32 slots in the
same arena. Only the writer advances the producer slot and only the reader
advances the consumer slot. Head/tail count modulo 2^31, so the occupied
distance remains unambiguous for any positive signed-Int32 capacity. Slot
indices advance separately modulo the actual capacity (need not be a power
of two). Release/publication of a tail value occurs after the slot write;
publication of a head value occurs after the read. This implementation uses
sequential consistency for cursor and notification atomics.

Close does *not* assume the writer is the only closer. The original close
routine publishes its error under the channel mutex and atomically sets
the high bit of tail. That operation and the producer's compare-exchange
are totally ordered. An enqueue that lost the race may have filled a free
slot, but cannot publish a phantom element; it returns the original failure
cause using the existing locked error path. A successful earlier enqueue can
still be drained, and the empty, closed Int32 receive yields zero. Repeated
close retains the original first non-null error policy.

Each endpoint has one wait word. A prospective sleeper sets it to 1 and
rechecks the cursor/closed state. Publication and close clear the armed
word before notifying. The kernel compares that word against 1 as part of
parking (Windows WaitOnAddress, Linux FUTEX_WAIT_PRIVATE); a notification
cannot slip between the user-space recheck and sleep. Spurious returns and
EINTR go back to the outer predicate loop. No OS handle or wait object is
allocated per edge. The runtime regression covers rollover, FIFO values,
both parked endpoint close paths, buffered draining, first error preservation
and exactly-one-or-no publication against concurrent failure close.
