import pytest
from lanflow.compiler import emit_llvm_source, run_source

SRC = """
record Sample { flag: Bool, x: Int32, y: Float64, id: Int32 }
fn pick(i: Int32) -> Int32 {
    let points = [Sample { id: 7, x: 22, flag: true, y: 2.0 }, Sample { flag: false, x: 20, y: 5.0, id: 9 }]
    let alias = points
    let a = alias[i]
    let b = a
    return b.x + (a.y as Int32)
}
fn main() -> Int32 { return pick(0)+pick(1) }
"""


def test_projection_types_copies_and_checks():
    assert run_source(SRC) == 49
    for opt in [0, 1]:
        assert "alloca [2 x %rec.Sample]" in emit_llvm_source(SRC, optimize=opt)
    for opt in [2, 3]:
        ir = emit_llvm_source(SRC, optimize=opt)
        assert "alloca [2 x %rec.Sample]" not in ir
        assert ir.count("alloca [2 x i32]") == 1
        assert ir.count("alloca [2 x double]") == 1
        assert "alloca [2 x i1]" not in ir
        assert ir.count("call void @lf.check_index(") == 1


@pytest.mark.parametrize("body", [
    "items[0] = Pair { x: 4, y: 8 } return items[0].x",
    "return consume(items)",
    "let p = &items[0] return p.x",
])
def test_fallback_on_mutation_escape_or_borrow(body):
    src = """
record Pair { x: Int32, y: Int32 }
fn consume(a: Array<Pair>) -> Int32 { return a[0].x }
fn main() -> Int32 {
    var items = [Pair { x: 1, y: 2 }]
    BODY
}
""".replace("BODY", body)
    assert "alloca [1 x %rec.Pair]" in emit_llvm_source(src, optimize=3)


def test_large_array_keeps_layout():
    items = ",".join(["Pair { x: 1, y: 2 }"]*257)
    source = "record Pair { x: Int32, y: Int32 } fn main() -> Int32 { let a = [" + items + "] return a[0].x }"
    assert "alloca [257 x %rec.Pair]" in emit_llvm_source(source, optimize=3)
