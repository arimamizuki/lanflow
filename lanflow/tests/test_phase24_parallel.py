import pytest

from lanflow.compiler import check_source, emit_llvm_source, run_source
from lanflow.errors import LanFlowError
from lanflow.formatter import format_source


def program(body):
    return "fn main() -> Int32 {\n" + body + "\n}"


@pytest.mark.parametrize("workers", [1, 2, 3, 8, 32])
def test_parallel_exactly_once_and_join(workers):
    # A buffered channel lets the parent check the whole multiset after join.
    src = program(f"""
        let out: Channel<Int32> = channel(23)
        parallel({workers}) for i in -7..16 {{ send(out,i) }}
        let seen = atomic(0)
        for j in 0..23 {{
            let n = recv(out)
            atomic_add(seen,1 << (n+7))
        }}
        if atomic_load(seen) == 8388607 {{ return 0 }}
        return 1
    """)
    assert run_source(src) == 0


def test_bounds_evaluated_once_in_order():
    src = program("""
        let a = atomic(2)
        parallel for i in atomic_add(a,3)..atomic_add(a,1) {
            atomic_add(a,i)
        }
        return atomic_load(a)
    """)
    assert run_source(src) == 15


def test_nested_and_scoped():
    src = program("""
        let parallel = atomic(0)
        parallel(2) for i in 0..3 {
            parallel(2) for j in 0..4 { atomic_add(parallel,i+j) }
        }
        return atomic_load(parallel)
    """)
    assert run_source(src) == 30
    assert "@lf_llvm_atomic_add_i32" in emit_llvm_source(src)
    formatted = format_source(src)
    assert formatted.count("parallel(2) for") == 2
    assert "__lf_parallel" not in formatted
    assert format_source(formatted) == formatted


@pytest.mark.parametrize("body", [
    "parallel(0) for i in 0..2 {}",
    "parallel(33) for i in 0..2 {}",
    "parallel for i in 0..2 { break }",
    "parallel for i in 0..2 { continue }",
    "parallel for i in 0..2 { if i == 0 { return 1 } }",
    "parallel for i in 1 {}",
    "var x = 0 parallel for i in 0..2 { x = i }",
])
def test_reject_invalid_parallel(body):
    with pytest.raises(LanFlowError, match="parallel for|cannot capture mutable"):
        check_source(program(body + "\nreturn 0"))


def test_llvm_sleep():
    ir = emit_llvm_source(program("sleep_ms(1) return 0"))
    assert "call void @lf_llvm_sleep_ms" in ir
