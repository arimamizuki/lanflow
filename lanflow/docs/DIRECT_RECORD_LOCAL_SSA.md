# Local scalar-field representation (R4)

A checked immutable record literal whose binding is never needed as a whole
can be represented by one LLVM SSA operand per field. This implementation
requires the exact instantiated member type and initializer type to agree
and admits Bool (i1), UInt8, UInt16, Int32/UInt32, UInt64 and Float64 only.
The binding ID and member name address the compiler's field map; there is
**no physical struct**, so no target-dependent packing, padding, alignment or
endianness assumption is involved. Signedness and width still come from the
checked type at each use. The member map is populated in literal source order
before installing the new binding. All initializers execute once, including
unused fields with effects, and outer shadowed bindings remain visible.

The compiler first proves that each subsequent occurrence of the binding is a
direct field projection. It rejects receivers, address-taking, field writes,
closure/concurrent capture, deferred use, whole-record consumption and
unrecognized raw identifier uses (including shadow binders). Mutable, mixed
and unresolved layouts keep their ordinary BV representation. No array, ABI,
foreign call boundary or externally visible type is redefined. The default driver's location tracking retains the visits for eliminated literal and receiver
expressions; restricted standard-library core generation uses the ordinary path.

Run `python bootstrap/check_scalar_record_locals.py FRONT CLANG RUNTIME VERIFY_SSA [NATIVE_DRIVER]`.
The tests distinguish storage elimination from LLVM's later optimization by
examining the frontend's emitted IR. Pass the matching native driver to also check its default emit-llvm output.
Tests compare LLVM/C11 binaries at O0/O3; the existing C bootstrap emitter
rejects defer, so its rejection and the LLVM defer result are checked separately.
These are correctness and IR-shape results, not performance timings.

A follow-up for mutable locals needs per-field SSA merge and explicit
materialization at escape boundaries. A packed array additionally needs a
separate layout contract with target size/alignment/offsets, index and
materialization rules, and a proof covering *all* array aliases for its full
lifetime; a checked local record literal is not such a proof.
