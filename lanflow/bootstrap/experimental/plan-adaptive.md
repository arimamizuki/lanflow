# R10: Explicit adaptive v2 host (schema 1)

The ordinary backend and explicit serial/parallel schedules are unchanged.
When the compiler proves a closed synchronous graph and the user requests
the adaptive schedule, the executable supplies a trusted read-only
descriptor after the nine v2 host arguments (see plan-work.md). The host
compares metadata; it never samples callbacks, reads user Bytes to select
a schedule, or runs a graph twice. Worker creation failure may fall back
before the first callback only. After any execution error no results are
published and no replay is attempted. Serial is a correctness-preserving
choice, not a promise of lowest latency.

## Frozen result

**Neither Windows nor WSL qualified to automatically promote to parallel.**
On both tested builds explicit adaptive therefore runs a certified graph
serially, once. This is not an adaptive throughput gain. Users may still
explicitly select parallel; unknown platforms with no admitted profile
remain serial as well. The static estimate is a research diagnostic, not
a proof about machine instructions. With both profiles rejected, there is
no production path using the candidate's parallel choice. The ABI still
validates semantic arguments through the original v2 runner.

A reason can be queried separately with lf_plan_adaptive_reason: 0
unknown/unusable descriptor or arithmetic bound; 1 insufficient CPUs;
2 conservative serial; 3 admitted parallel; 4 proposed parallel without
admission, or absent platform profile. Affinity reflects the OS mask, not
a portable claim about hardware throughput or quotas. Trusted pointers
and lengths are supplied by the compiler, not an interface for untrusted
raw pointers. Unknown upper counts and oversized whole-graph integer
bounds prevent promotion. A zero or negative item count estimates zero
work; it does not suppress normal semantic execution.

## Calibration evidence and limits

calibration-v1-data contains the original paired elapsed times in ns.
Each platform has 33 training shapes (132 measured pairs) and 12 disjoint
held-out shapes (48 measured pairs), with one discarded warmup per case.
Serial/parallel order alternates; every timed pair checked equal full-i32
checksums. Kernels 0/1 train the cost coefficients; kernels 2/3 are
different, previously unseen computation families. There is skew, short
and long work, 2–5 stages and several capacities. Same i7-14650HX hardware,
Windows clang 23.1.7 and WSL Ubuntu clang 20.1.8: **two environments, not
two independent CPUs**. No production examples or named final workloads
were used to fit the model. Startup, per-edge and per-operation estimates
and a fixed 1.35 margin are modeling choices, not measured machine costs
for arbitrary LanFlow programs.

The holdout was evaluated once for admission; no coefficient was changed
after inspecting it. Gates: at least one selected parallel case clearly
wins (P*1.25 < S), no selected parallel case loses by more than 25%
(P > S*1.25), and geometric-mean chosen/best regret at most 1.2 times
that of always-serial. Best means the faster median of these two explicit
schedules in that case; it is not the C11 backend.

| Host | Clear wins / harmful selections | Candidate regret | Always serial | Promotion |
|---|---:|---:|---:|---|
| Windows | 2 / 1 | 1.4200 | 1.1263 | rejected |
| WSL | 0 / 0 | 1.0745 | 1.0745 | rejected |

On Windows an optimizable summation loop on the held-out foldable family
was estimated as expensive source work. Selected parallel took 4.272 ms
versus 0.077 ms serial (55.235 times, ratio computed before rounding).
On WSL the candidate never chose parallel although one sample took
23.434 ms serial versus 9.891 ms parallel. Increasing a threshold after
seeing these samples would invalidate their use as an independent test.
These records are not formal cross-backend end-to-end benchmarks.

## Reproduce

From lanflow/bootstrap/experimental, without running a graph:

    python evaluate_calibration_v1.py calibration-v1-data/windows-train.csv calibration-v1-data/windows-held.csv
    python evaluate_calibration_v1.py calibration-v1-data/wsl-train.csv calibration-v1-data/wsl-held.csv

The evaluator checks split keys, exact repetitions, durations and checksum
consistency. To generate fresh independent-machine measurements (do not
replace the supplied data): compile calibration_v1.c with a C11 compiler,
-O3 and -pthread on POSIX, then run calibration_v1.py with the executable,
a fresh CSV path, and train or held. Keep independent validation separate;
these published data are no longer an unseen test for revisions.

For deterministic host validation, compile plan_adaptive_contract_test.c
with -std=c11 -Wall -Werror at -O0 and -O3 (-pthread on POSIX) and run each.
The oracle covers both int32 outputs, initialized-once callbacks, malformed
metadata, integer aggregate range, invalid semantic arguments, exact fault
propagation, no partial publication and preservation of caller TLS. The
policy cell using an injected admitted profile exercises a pure function
only; it is not a shipping calibration. plan_parallel_contract_test.c
covers overlap, pre-callback creation failure and parallel cleanup. On WSL,
ASan + UBSan exercised adaptive, parallel and v2 contract tests; TSan
exercised adaptive and parallel contracts. The source-language native
driver and frontend gates are separate tests (check_native_schedule.py
and check_adaptive_descriptor.py).
