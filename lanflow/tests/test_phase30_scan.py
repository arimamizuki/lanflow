from lanflow.compiler import emit_llvm_source

SOURCE = """
record P { id: Int32, x: Int32, y: Int32, tag: Int32 }
fn sum(a: Array<P>) -> Int32 {
    var total = 0
    for t in 0..16 {
        for i in 0..len(a) { total = total + a[i].x + a[i].y }
    }
    return total
}
fn main() -> Int32 {
    return sum([P { id: 1, x: 2, y: 3, tag: 4 }])
}
"""
PACK = "call ptr @lf_llvm_soa_pack_i32"


def test_packed_columns_use_declaration_order_and_cleanup():
    ir = emit_llvm_source(SOURCE, optimize=3)
    assert ir.count(PACK) == 1
    assert "i32 4, i32 6)" in ir
    assert ir.count("call void @lf_llvm_soa_free") == 1
    assert PACK not in emit_llvm_source(SOURCE, optimize=1)
    assert PACK not in emit_llvm_source(SOURCE, target="wasm32-unknown-wasi")


def test_skip_short_escaping_or_dense_scan():
    for src in [
        SOURCE.replace("0..16", "0..2"),
        SOURCE.replace("0..16", "127..128"),
        SOURCE.replace("0..len(a)", "1..len(a)"),
        SOURCE.replace("return total", "print(total) return total"),
        SOURCE.replace(" + a[i].y", " + a[i].y + a[i].tag"),
        SOURCE.replace("tag: Int32", "tag: Float64").replace("tag: 4", "tag: 4.0"),
    ]:
        assert PACK not in emit_llvm_source(src, optimize=3)


def test_free_at_each_normal_return():
    src = SOURCE.replace("return total", "if total == 0 { return 42 } return total")
    ir = emit_llvm_source(src, optimize=3)
    assert ir.count(PACK) == 1
    assert ir.count("call void @lf_llvm_soa_free") == 2


def test_large_literal_only_for_repeated_scans():
    fields = 'P { id: 1, x: 2, y: 3, tag: 4 }'
    loop = SOURCE[SOURCE.index('var total'):SOURCE.index('fn main')]
    src = SOURCE.split('fn sum')[0] + 'fn main() -> Int32 { let a = [' + ','.join([fields] * 257) + '] ' + loop
    assert emit_llvm_source(src, optimize=3).count("alloca [257 x i32]") == 2
    assert "alloca [257 x %rec.P]" in emit_llvm_source(src.replace("0..16","0..1"), optimize=3)

