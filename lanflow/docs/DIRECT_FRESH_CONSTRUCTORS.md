# Fresh aggregate construction in direct LLVM

Only a source record, tuple or array literal owns a newly allocated group and
knows the target slot before evaluating an element. Its concrete scalar type
allows the compiler to initialize the destination's tag, zero length and
numeric payload without allocating and copying a temporary BV. Evaluate each
child once in source order, including named fields supplied out of layout
order. Read the slot-vector pointer through the existing header; do not assume
the slots are adjacent to the header. Non-scalars still use normal BV value
copying. No changes to FFI layout, array identity, borrows, dynamic writes,
generic specialization rules or the runtime allocation policy are needed.

The regression input is `bootstrap/direct_constructor_slots.lf`. Compile it
with the bootstrapped frontend using `--emit-llvm`, verify with `verify-ssa`,
link with clang and the matching runtime at O0 and O3. The program prints 42
and returns 0; C11 should do the same. In the user IR the constructor calls
`@lf_fresh_i32`, `@lf_fresh_i64`, and `@lf_fresh_double`. Non-scalar cases
use `@lf_fresh_copy` (same shallow BV copy, proven in-range destination). This is an allocation/IR-shape test, not a performance
benchmark.

A genuinely packed record array is a separate design: a monomorphic layout
descriptor must carry field offsets, widths, alignment, and copy/borrow rules.
Only adopt packed storage where all consumers agree, or introduce an explicit
boundary conversion with ownership and reference identity preserved. Test
retained array aliases, field mutation via borrowed references, closure captures,
channels and foreign calls before changing the default representation; do not
reinterpret a packed array as the runtime's 16-byte BV slot array.

For periodic array literals, the existing purity proof first initializes exactly
one period. The runtime helper then copies up to the already initialized prefix
length into the next slots, doubling until only a short tail remains. The
source and destination ranges never overlap. All lengths and byte products in
this loop use i64. Dynamic or effectful elements still evaluate independently
in order. Unknown external descriptors keep the original checked field reads.
Run `python bootstrap/check_fresh_copies.py --kit BUILD` for LLVM verification,
normal native emission with locations, O0/O3, aliases, and failure cases.
