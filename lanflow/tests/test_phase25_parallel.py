import pytest

from lanflow.compiler import emit_llvm_source, run_source


@pytest.mark.parametrize("level", [0, 2, 3])
def test_only_owned_objects_released(level):
    ir = emit_llvm_source("""fn main() -> Int32 {
        let a = atomic(0)
        let ch: Channel<Int32> = channel(1)
        parallel(5) for i in 0..17 { atomic_add(a,i) }
        send(ch,atomic_load(a))
        return recv(ch)
    }""", optimize=level)
    calls = [line for line in ir.splitlines() if "call void @lf_llvm_parallel_" in line]
    assert len(calls) == 6
    assert all("__lf_parallel_" in line for line in calls)
    assert sum("done_free" in line for line in calls) == 1


@pytest.mark.parametrize("n", [1023, 1024, 1027, 8191, 8192, 8195])
def test_chunk_boundaries(n):
    src = f"""fn main() -> Int32 {{
        let total = atomic(0)
        parallel(4) for i in -3..{n-3} {{ atomic_add(total,i+3) }}
        return atomic_load(total)
    }}"""
    assert run_source(src) == n*(n-1)//2


def test_nested_ownership():
    ir = emit_llvm_source("""fn main() -> Int32 {
        parallel(2) for i in 0..4 {
            parallel(6) for j in 0..6 { sleep_ms(0) }
        }
        return 0
    }""")
    assert ir.count("call void @lf_llvm_parallel_done_free") == 2
    assert ir.count("call void @lf_llvm_parallel_counter_free") == 10

