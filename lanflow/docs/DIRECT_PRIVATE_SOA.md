# Private scalar columns for local record arrays (R5)

For the subsequent row value and nested-field extension, see [R6 private record arrays](DIRECT_PRIVATE_SOA_R6.md). The original R5 constraints follow.

A fixed nonempty array literal of immediate record literals may get a private
column representation when the checked element type is a single nominal record
instantiation and every initializer has its field's exact concrete scalar
type. The proof rejects any use of the binding except immediate subscript
then field projection or update. It does not mark the type globally or pass
a native lane through the generic array ABI. Whole row consumption (including
a generic identity call), rebinding, aliases, borrows, delayed evaluation,
captured arrays, unknown layouts and mixed heap fields all remain ordinary
BV arrays from their construction onward. A field's scalar value may be
passed or returned. No ownership is inferred from element type alone.

**Layout.** There is one arena allocation, owned for the normal invocation
lifetime: no BV array header, record headers or per-field tags. Each field is
a contiguous lane of `n` elements, placed in descending native width (8, 4,
2, 1 bytes). Same-width ties use declaration order. The payload base is
arena-aligned; each preceding lane's length is a multiple of each later
lane's natural alignment. Bool is stored using LLVM i1 loads/stores with
a one-byte element stride. The allocation is the checked sum of
`count * native_width` and falls back before code generation if this exceeds
the current signed-32-bit metadata limit. Arena scope is unchanged; in
particular this is not a claim of stack allocation or per-loop reclamation.

**Execution.** Evaluate rows in source order and each record's field expressions
in their written order, not declaration or lane order. Subscripts and RHS
expressions run once; dynamic bounds errors follow the established read and
field-assignment paths. If the compiler cannot prove an entire binding's
uses, it lowers the whole binding normally; there is no representation bridge
that can accidentally expose storage to FFI, threads or aliases.

**Tests.** `bootstrap/check_private_soa.py NATIVE_DRIVER MATCHING_FRONT CLANG
RUNTIME VERIFY_SSA` checks the production driver, verifier and LLVM/C11
binaries at O0/O3, width/alignment and positive/negative IR shape. The
2-row mixed-width fixture stores 56 bytes total. That is an IR/layout
observation, not a speed measurement or a claim about workloads that use
whole-row snapshots. A future materialization path must preserve snapshots
across writes before relaxing the projection-only rule.
