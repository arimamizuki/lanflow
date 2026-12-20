import pytest

from lanflow.compiler import check_source, emit_ssa_source
from lanflow.ir import lower_to_ssa, optimize_ssa


def program(start, end, index):
    return f"""
fn scan(a: Array<Int32>) -> Int32 {{
    var total = 0
    for i in {start}..({end}) {{ total = total + a[{index}] }}
    return total
}}
fn main() -> Int32 {{ return scan([1,2,3,4,5]) }}
"""


@pytest.mark.parametrize("start,end,index", [
    (2, "len(a)", "i-2"),
    (0, "len(a)/3", "3*i+2"), (0, "len(a)/4", "i*4"),
])
def test_offset_proofs(start, end, index):
    src = program(start, end, index)
    assert "index.get_unchecked" in emit_ssa_source(src, optimize=2)
    assert "index.get_unchecked" not in emit_ssa_source(src, optimize=0)


@pytest.mark.parametrize("start,end,index", [
    (-1, "len(a)", "i"), (0, "len(a)", "i-1"),
    (1, "len(a)", "i-2"), (0, "len(a)-1", "i+2"),
    (0, "len(a)/3", "i*3+3"), (0, "len(a)/2", "i*3"),
    (0, "len(a)+1", "i"), (0, "len(a)/3", "i*3-1"),
])
def test_unsafe_offset_keeps_check(start, end, index):
    ir = emit_ssa_source(program(start, end, index), optimize=3)
    assert "index.get(" in ir
    assert "index.get_unchecked" not in ir


def test_stride_might_wrap():
    src = """fn scan(a: Array<Int32>) -> Int32 {
        var i = 0
        var s = 0
        while i < len(a) { s = s + a[i] i = i+2 }
        return s
    }
    fn main() -> Int32 { return scan([1,2,3]) }
    """
    assert "index.get(" in emit_ssa_source(src, optimize=3)


def test_block_order_is_irrelevant():
    module = lower_to_ssa(check_source(program(0, "len(a)/2", "2*i+1")))
    fn = module.functions[0]
    fn.blocks[1:] = reversed(fn.blocks[1:])
    assert "index.get_unchecked" in optimize_ssa(module, 2).render()


def test_write_and_unrelated_array():
    src = """fn update(a: Array<Int32>, b: Array<Int32>) -> Int32 {
        var out = a
        for i in 0..(len(out)/2) { out[i*2+1] = b[i] }
        return out[1]
    }
    fn main() -> Int32 { return update([0,0],[42]) }
    """
    ir = emit_ssa_source(src, optimize=3)
    assert "index.set_unchecked" in ir
    assert "index.get(%b," in ir


def test_window_check_left_to_llvm():
    assert "index.get(" in emit_ssa_source(program(0, "len(a)-2", "i+2"), optimize=3)


def test_simd_hint_requires_complete_group():
    from lanflow.compiler import emit_llvm_source
    src = """fn f(a: Array<Int32>) -> Int32 {
        var s = 0
        for i in 0..(len(a)/3) { s = s + a[3*i] + a[3*i+1] + a[3*i+2] }
        return s
    }
    fn main() -> Int32 { return f([1,2,3,4]) }
    """
    tag = "llvm.loop.vectorize.width"
    assert tag in emit_llvm_source(src, optimize=3)
    assert tag not in emit_llvm_source(src, optimize=1)
    assert tag not in emit_llvm_source(src, target="wasm32-unknown-wasi")
    assert tag not in emit_llvm_source(src.replace(" + a[3*i+2]", ""))
    assert tag not in emit_llvm_source(src.replace("s = s +", "print(i) s = s +"))

