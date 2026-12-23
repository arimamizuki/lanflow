# R3: provenance of returned record descriptors and packed-array boundary

At the R2 commit 19871fc, the measured array-of-record update workload still has
two distinct allocation sites per normal loop iteration in emitted user IR.
One is a 16-byte header snapshot taken before invoking a forwarding function.
The other is a newly constructed two-field record (16-byte header and two
16-byte slots). There is no sampled profile separating the time spent in those
two sites. Do not convert these object sizes or the IR counts into speedup claims.

## Safe change now

For a direct synchronous function for which the **entire body** is a single
return of a formal parameter, the returned value has the provenance of that
argument. The argument still must be evaluated at its original point, before
any subsequent argument can modify its source array. Preserve the real call.
A field-only, non-address-taken immutable binding in the caller can keep the
16-byte descriptor in an entry-block stack slot just as it could for a direct
array read. Nested calls, implicit receivers, externs, async functions, closures,
mutating bodies and indirect calls get no such function summary. Values which
may themselves be returned, borrowed, stored or captured keep the arena path.
Fields of the record still live in immutable arena storage. A generic is
eligible by its checked function body and the actual concrete type, never by
its name or benchmark. This change does **not** pack fields or reclaim the
new immutable record required per update. Numeric validation is not a layout
proof.

Run `python bootstrap/check_forwarded_snapshot.py FRONT CLANG RUNTIME VERIFY_SSA`.
The structural check verifies that the selected descriptor is stack-resident
in positive cases and that all negative cases retain the old storage path.
The semantic check runs both LLVM and C11 at O0/O3.

## Separate implementation decision: compact record arrays

Existing runtime operations, foreign adapters, closures and channels assume
16-byte BV slots or ordinary BV descriptors. Reusing that ABI for packed rows
by casting pointers is incorrect. A local storage representation would need:

1. A per-instantiation field layout and target layout query for size, alignment,
   offset, and numeric widths. Start with only closed records of scalar fields;
   never pack references or records with arrays/maps/other shared state.
2. A per-binding representation proof covering the **entire** lifetime and all
   aliases (including calls, closures, deferred and parallel work, captures,
   aggregate insertion, reassignment and borrows). Unknown use selects the BV
   representation for the whole binding. Do not convert one alias behind the
   others' backs.
3. Separate lowering for reads, writes and record materialization. A value
   read before a later write is an independent snapshot. An index or RHS can
   run user code, and must run once in source order. Emit the same fallible
   conversions and diagnostics as the general path before committing a write.
4. Differential tests over typed widths, shadowing, adjacent aliases, repeated
   and nested callbacks, exceptional exits and escaping reads, plus ABI and
   selfhost tests on each supported target. Observe generated layout and
   allocation counts before acceptance timing.

These are at least four independently gated changes; a broad ABI migration
is not justified on one workload. Keep C11 as the performance reference,
not as the required physical implementation.

