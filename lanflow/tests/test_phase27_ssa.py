import pytest
from lanflow.compiler import check_source, emit_llvm_source
from lanflow.ir import lower_to_ssa, optimize_ssa


def optimized(source, name, level=3):
    mod = optimize_ssa(lower_to_ssa(check_source(source)), level)
    return next(f for f in mod.functions if f.name == name)


def sites(fn, op):
    return [b.name for b in fn.blocks for i in b.instructions if i.op == op]


def test_inlining_exposes_invariants():
    source = """
fn step(x: Int32, k: Int32) -> Int32 { return x*17 + k*k }
fn sum(n: Int32, k: Int32) -> Int32 {
    var i = 0
    var x = 0
    while i < n*2 { x = step(x,k) + k*k i = i+1 }
    return x
}
fn main() -> Int32 { return sum(1,1) }
"""
    assert sites(optimized(source, "sum", 1), "call step")
    fn = optimized(source, "sum")
    assert not sites(fn, "call step")
    assert sites(fn, "*").count("entry") == 2
    assert len(sites(fn, "*")) == 3
    assert "call i32 @step(" not in emit_llvm_source(source)


@pytest.mark.parametrize("before,count", [("let z = a*b", 1), ("let z = 0", 2)])
def test_join_only_reuses_dominating_values(before, count):
    source = """
fn calc(a: Int32, b: Int32) -> Int32 {
    BEFORE
    var y = 0
    if a > b { y = a*b } else { y = a-b }
    return y + b*a + z
}
fn main() -> Int32 { return calc(1,2) }
""".replace("BEFORE", before)
    assert len(sites(optimized(source, "calc"), "*")) == count


def test_effectful_and_trapping_calls_stay_out_of_line():
    source = """
fn log(x: Int32) -> Int32 { print(x) return x+1 }
fn div(n: Int32) -> Int32 { return 42/n }
fn main() -> Int32 {
    var result = 0
    for i in 0..0 { result = log(div(i)) }
    return result
}
"""
    fn = optimized(source, "main")
    for op in ("call log", "call div"):
        assert len(sites(fn, op)) == 1 and sites(fn, op) != ["entry"]


def test_widen_only():
    source = """
fn work(k: Int32, x: Float64) -> Int32 {
    var y = 0
    for i in 0..3 { y = y + ((k as Float64) + x) as Int32 }
    return y
}
fn main() -> Int32 { return work(1,2.0) }
"""
    assert sites(optimized(source, "work"), "cast").count("entry") == 1


def test_record_call_boundary_and_o3_read():
    src = """
record V { x: Int32 }
fn readx(v: V) -> Int32 { return v.x }
fn main() -> Int32 {
    var v = V { x: 1 }
    v.x = 9
    return readx(v)
}
"""
    assert "call i32 @readx(" in emit_llvm_source(src, optimize=2)
    ir = emit_llvm_source(src, optimize=3)
    assert "call i32 @readx(" not in ir
    assert "load i32, ptr" in ir
