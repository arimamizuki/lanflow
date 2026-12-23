# Direct LLVM: versioning short immutable byte windows

**Finding.** On the frozen R8 original cap1 program, compiling the actual
strict-plan IR and generated C11 at O3 with the same x64 compiler shows that
the repeated integer mixing loop is already register-only. Both forms have
a two-round unrolled body, two integer multiplications per logical round,
shifts, masks, XORs and a recurrence. LLVM inlines the ordinary helper into
the plan callback and specializes the scalar salt. The inner loop has no
call, boxing, heap allocation, or state load/store. Do not attribute the
whole-program compute-heavy gap to unoptimized scalar lowering or claim to
fix it here. Input parsing, which runs once per item rather than per mixing
round, has a different issue: O3 leaves ten separate bounds branches after
unrolling the original width-ten byte read loop.

**Transformation.** The normal compiler now versions a short fixed-trip
loop only when the body assigns one ordinary Int32 SSA accumulator using
a small, side-effect-free Int32 expression with exactly one real builtin
read. Supported indices are the zero-based induction variable, or that
variable plus a fixed Int32 base (either operand order). The receiver must
be an immutable non-address-taken Bytes or Text value; its descriptor supplies
the actual slice length and byte pointer. Reject unknown callable identity,
trapping arithmetic, additional reads/calls, mutable bases/receivers,
captured cells, foreign/Python declarations and catch-aware programs.
The 2..64 trip range and expression-size cap limit duplicated code; they
do not encode an input format or qualify a byte address.

Before the loop, compare in wide arithmetic:
`zext_i64((u32)base) + trip_count <= sext_i64(byte_length)`.
A valid result establishes `0 <= base` and every true source index fits
signed Int32 and the actual span. Only that branch loads bytes directly.
A negative, truncated or sign-wrapping window runs the untouched checking
loop: each source index is computed with original Int32 arithmetic and each
invalid read returns -1. Never speculate an unchecked load. Both branches
retain the original recurrence and numeric semantics. For the original
source, x64 O3 emits a single range branch followed by ten straight-line
byte loads on the valid path; the other path still checks each index.
This trades some code size for an opportunity to remove branches. There
are no timing results or speed claims in this change.

**Reproduction.** Build an ordinary native kit, then run
`python bootstrap/check_byte_window.py --kit <candidate> --reference <R8-kit>`.
It drives normal native emission (including source locations), independently
checks full-width outputs at O0/O3, tests multiple input lengths, UTF-8/slices,
negative and overflowing bases, and verifies refusal for mutable or unknown
bounds and side effects. A shadowed builtin prints the original call sequence;
division by zero keeps the original trap. The worktree also passes native
compiler fixed point and SSA verification on Windows and Linux/WSL.