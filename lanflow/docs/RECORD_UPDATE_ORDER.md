# Which parent survives a field assignment?

`bootstrap/direct_replace_parent_probe.lf` isolates this expression:
`rows[0].x = replacement(rows)`. The original row is (1, 2). The RHS
first replaces the entire row with (90, 91), then returns 42.

| Route | Final (x, sibling) |
| --- | --- |
| Frozen direct LLVM and direct LLVM with the typed-write change, O0/O3 | (42, 2) |
| SSA to C11, O0/O3 | (42, 91) |
| Python interpreter | (90, 91) |

The direct backend rebuilds the *previous* record value; C11 takes a pointer to
the field in the *slot* and writes after the replacement; the interpreter
modifies the previously selected Python record, which is no longer in the
array. This difference exists before the optimization. Ordinary nested writes
without replacement of the same parent during RHS evaluation are a separate
test (`direct_nested_writes.lf`).

[The semantic matrix](SEMANTICS_PHASE45.md) says that records are copied by
value, arrays are shared, and updating a field preserves siblings when
writing the parent back. It does not say which version of the siblings to
preserve if the RHS replaces the entire parent. Decide that contract and add
a shared oracle before changing any backend. The current direct regression
asserts **backward compatibility only**.
