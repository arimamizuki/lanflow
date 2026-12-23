# Private record arrays: snapshots and one nested record level

The array remains private: no array rebind, address-taking, whole-array
argument/return, capture, defer, or unproven index receiver. The **value of
a row** is not the identity of the array. An ordinary indexed read can now
produce an independently owned-by-the-invocation, immutable BV record value.
An escaping subrecord is also assembled from fresh record descriptors.
Neither points into a native lane. Passing the row through a function,
returning it, storing it in a container, or changing the array later cannot
mutate the snapshot. A field-only local may keep a proven snapshot as field
SSA operands instead; it is still the value at the original index evaluation.

One level of nested nominal records is supported: a root field may be a
scalar or a nonempty record of scalars, including concrete generic
instantiations. The compiler enumerates fields in nominal declaration order,
checks each initializer in the record-literal tree against the exact
instantiated type, and keys native columns by their full field path (so
the root's `x` and `part.x` cannot collide). It computes checked column
sizes and aligned starts exactly as for flat arrays. Literal effects
execute once in written order, also inside the child record. Unsupported
or recursive layouts, deeper structures, and non-literal initialization
fall back before any lowering.

Whole-row replacement evaluates the index and RHS before validating the
write index, as on the ordinary array ABI. It stages values before committing
them to the columns; a failing RHS cannot publish a partial row. Scalar
field update instead starts by validating the existing row, preserving the
established read-before-RHS behavior. Whole *child* replacement is left on
the original ABI for this revision. The disputed semantics of replacing a
parent record during a nested update are not redefined here.

Run `bootstrap/check_nested_private_soa.py NATIVE_DRIVER FRONT CLANG RUNTIME
VERIFY_SSA` and the R5 width/fallback suite in `bootstrap/check_private_soa.py`.
The new fixtures include duplicate field names at different levels, source
evaluation order, snapshots crossing function and container boundaries and
negative layouts/uses. They inspect the normal native driver's IR, verify
it and run both backends at O0/O3. A separate acceptance run is needed
before making any speedup claim.
