# Synchronous owners and total callbacks

This is an opt-in transformation. It does not replace a program's entry point:
the normal compiler still evaluates CLI arguments, slices, reads, loop bounds,
timers, and result observations. A synchronous call can live directly in
`main`, or inside a non-recursive ordinary function called directly by that
main. Owner-function parameters are Bytes or Int32 values. A result cell
must be private to that invocation, initialized by a fresh `atomic(0)`;
multiple results must be distinct to take the new plan. Reusing a cell across
completed calls is allowed. Reads do not race with a callback. A repeat count
of zero leaves the cell's previous value intact; acceptance is *not* a claim
that a source-level join happened on every path.

## What is actually proved

* `plan_pure.lf` proves a closed, total helper subset, separately from the
  call-site ownership proof. Ordinary functions have no effects or type
  parameters, take supported values, and return Int32. Exact checked types
  are required on all bindings and argument conversions. The core is
  nonthrowing Int32 operations, canonical counted loops, local assignments,
  conditionals, and checked Bytes access. No division/remainder, unchecked
  pointer arithmetic, arbitrary function calls, recursion, host interaction,
  shared mutation, alias, closure, exception, task, or unbounded loop. The
  ordinary compiled helper is retained, not duplicated by an AST evaluator.
  Text to Bytes is allowed in a CLI parsing helper in the *ordinary* owner,
  not in a stage callback. Name shadowing of recognizable builtins forbids
  admission; recognizing spelling alone does not establish purity.
* The byte span and iteration count are independent. Source stage sees the
  real slice data/length. `bytes_at` returns -1 for a negative or too-large
  index, also when wrapping Int32 index arithmetic produces such an index.
  An extent does not prove a byte address valid. Ordinary helper arithmetic
  wraps; signed shift counts are masked by the ordinary lowering. A negative
  `0..n` produces no items. No format/stride/input name is hard-coded.
* The call-site checker requires immutable bindings for the raw bytes and
  scalar captures, with the same scalar names in the same positions across
  stages. Result cells cannot be passed out, captured, or used by asynchronous
  or unknown operations. Two-phase proof records actual argument-node IDs
  only after the entire reachable owner is validated. A safe but nonmatching
  call can stay threaded while a matching call in the same process uses the
  plan. If multiple graphs are reached, each graph body must first have a
  total, closed protocol proof; a structurally plausible but effectful graph
  is not sufficient. This is a sufficient condition, not a complete alias or
  dependence analyzer. General mutable owners, arbitrary helper call graphs,
  FFI and arbitrary postprocessors remain intentionally unsupported.

## Checks

`python bootstrap/check_local_plan_owner.py --kit <generated-windows-kit>`
checks the actual native default and opt-in drivers. It requires a proven and
an original threaded invocation in different ordinary functions of the same
program, validates wrapping and signed extent cases against an independent
byte-level oracle, and links both routes at O0, O3 and LTO. It also requires
strict refusal of effectful builtin shadowing, hidden division, narrowing,
closure capture, result aliasing and an early observation. Additional mixed
per-graph and original workload coverage is provided by integration. This
suite has no timing thresholds and does not establish any speedup.
