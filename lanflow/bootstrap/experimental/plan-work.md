# Closed-region work envelopes (schema 1)

This is static information, not a scheduler verdict. The ordinary driver still chooses ordinary threads by default. Existing plan and auto modes preserve their R8 serial host. An explicitly requested parallel plan uses only the v2 closed-region proof and the v2 parallel host; a module with no such eligible call reports ineligibility, not a successful empty plan. Stage purity, observable effects, fallbacks, join publication and real source errors are decided before considering work structure. Never run a program to probe its schedule.

Unoptimized direct LLVM IR from either v2 schedule contains private constants named `lf_v2_workshape1_<graph>` and `lf_v2_work1_<graph>_<stage>`. These are compiler artifacts; an optimizing linker may erase unused constants. A compiler-side or tooling policy can consume them without adding a single application operation or reading user memory. We do not claim they are a public executable ABI.

- Shape is (stage count, Int32 capture count, item-count capture ordinal). Schema 1 always uses ordinal zero for the last field. Each stage runs exactly max(0, signed item count) source iterations on successful execution.
- Every row is (metric, capture, lower coefficient, upper coefficient). Capture -1 means constant 1; otherwise the factor is max(0, the immutable signed Int32 capture). Sum coefficients times factors per item, then multiply by item count for a whole stage. The upper coefficient -1 on a constant row makes the upper for that metric unknown. For zero items the whole stage still contributes exactly zero.
- Metrics 0/1/2 respectively count explicit unary/binary source operator evaluations, `bytes_at` queries (including out-of-bounds -1), and `bytes_len` queries. A query does not imply a physical memory read. Loops' implicit induction/increment/test, assignments, calls themselves, allocation, cache, scheduler and channel operations are not included. These are mathematical source evaluation counts, **not** bounds on machine instructions, execution time, achievable speedup or hardware occupancy.
- Each call argument and helper range bound is visited where it is evaluated. Only declared, effect-proven scalar/immutable-Bytes helpers may be expanded. Integer wrapping is not interpreted as a mathematical range. Helper bounds defined by an actual decimal nonnegative literal or exact captured name retain their factor; unresolved expressions and nonlinear products conservatively have unknown upper for affected metrics. Calls are never executed to determine a bound. Recursion, unexpected nodes, and depth limits do not manufacture precision.
- Conditional blocks and short-circuit right sides need not execute; upper may include both paths and lower excludes optional work. A coefficient that would overflow Int32 is never wrapped: upper becomes unknown; lower is clipped or the unrepresentable term is omitted. Cross-stage / total counts may exceed 64 bits. Use checked arithmetic or arbitrary-precision integers, never wrap a threshold comparison.
- `python bootstrap/experimental/plan_work.py app.ll --scalars 1000 5` gives per-stage and whole-region intervals for that explicit capture vector without executing the file. With multiple graphs pass `--graph` followed by the integer ID appearing in the IR. The tool rejects invalid schema or capture arity. No fitted threshold or adaptive default is provided.


## Explicit adaptive live representation (version 1)

Only a request for the adaptive schedule emits a call to
`lf_plan_run_v2_adaptive`. Its first nine arguments are the existing v2
signature, unchanged (including edge capacities, borrowed spans, actual
scalar values and private output temporary). The final argument points to an
immutable module-local object equivalent to this C layout:

    struct descriptor {
        int32_t version, stages, captures, extent_capture;
        const int32_t *stage_row_counts;
        const int32_t (*const *stage_tables)[4];
    };

There are exactly `stages` lengths and pointers, in callback order; each
points at the very same work1 table used by the offline inspector. The object
is tied to that graph even in modules with several regions. No helper is
called, byte inspected, scalar expression re-evaluated, or live counter
recorded to construct it. The descriptor ABI is a trusted compiler-to-host
interface; it does not promise safety when fed arbitrary pointers.

Only proven synchronous regions get this mode. No eligible region means
probe status 3 (ordinary fallback may be selected by the driver); language
errors still return status 1. For an eligible region, unknown bounds or
insufficient evidence must permit conservative serial execution, with the
same private outputs and a single commit. Neither normal nor serial/parallel
plan ABI gains an argument. Source-work summaries alone are not timing
evidence, and cannot authorize a new default or replay after execution.
