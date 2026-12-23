# Private Int32 transport: two rejected runtime changes

**Decision:** retain the R3 runtime unchanged. Neither experiment changed
the number of stages, worker threads, FIFO capacity, per-item publication
or the compiler eligibility check. These are development observations on
one Windows host, not end-to-end results or comparisons with another language.

1. **Waiter bit in the cursor word.** A waiter registered by CAS against its
   observed blocking cursor. A publisher learned whether to wake directly
   from its cursor commit. Consumer failure-close also had to disarm the
   writer on the opposite cursor. This removed a separate wait-flag load,
   but added an atomic read-modify-write to the registration path. The
   representation also left one fewer cursor bit. In the 50k-value FIFO
   test, median process time for the pure capacity-one case increased from
   66.85 to 82.61 ms; the pure capacity-128 case fell from 57.22 to 53.82 ms.
   A second shuffled run with an independent checkout also showed a
   capacity-one loss. Fewer source-level atomic accesses did not establish
   lower transfer time; we did not measure hardware cache-miss counters.
2. **Remember peer credits, without packing waiter bits.** Each endpoint
   retained a previously confirmed lower bound on the peer's progress.
   Previously observed free space could be used until exhausted; a reader
   could drain through its last observed published tail before reloading.
   Every individual operation still published its own cursor, checked for
   close when necessary, and retained R3 notification semantics. Thus this
   was not batching or buffering values outside the declared channel.

   In the longer paired test, values traversed two edges across three native
   worker roles; the sink checked every value in order. Each process handled
   200,000 values. The second load added 48 integer mixing steps per value
   at the producer. The same Clang -O2 build was used for both arms. Within
   each capacity/load pair, arm order was randomized and a warmup discarded.
   Median of five paired process-time ratios (candidate / R3; lower is better):

   | Capacity | Pure transfer | Heavier producer |
   | ---: | ---: | ---: |
   | 1 | 1.143 | 1.032 |
   | 3 | 1.121 | 1.278 |
   | 64 | 0.908 | 0.806 |

   The wider queue could benefit while tighter queues regressed. These data
   do not justify selecting a different production policy by capacity.

**Correctness carried forward.** The regression now closes a partially
drained private edge with a failure cause while space remains. A subsequent
non-fatal send must return that cause and cannot make another element
visible; the receiver must still drain every earlier commit, in FIFO order.

**Different designs need different proofs.** For batching, consecutive pure,
total sends with no intervening visible effects may be candidates. A stage
that alternates receive on one edge and send on another cannot generally
prefetch a block: it would free upstream slots before downstream sends are
accepted, changing backpressure and possible failure ordering. No new batch
ABI, stage fusion, or default optimization is enabled here.
