import os
import shutil
import subprocess

import pytest

from lanflow.compiler import build_llvm_native_file, emit_llvm_source


LOCAL = """
fn main() -> Int32 {
    var sum = 0
    for i in 0..100 {
        var m = Map{"k": i}
        m["v"] = 1
        let a = atomic(m["v"])
        let guard = mutex(atomic_load(a))
        let q: Channel<Int32> = channel(1)
        send(q, mutex_get(guard))
        sum = sum + recv(q)
        let f = async { return 1 }
        let v = await f
        let w = await f
        sum = sum + v + w
    }
    print(sum)
    return 0
}
"""


@pytest.mark.parametrize("level", [0, 3])
def test_private_handles(level):
    ir = emit_llvm_source(LOCAL, optimize=level)
    for kind in ("map", "future", "atomic", "channel", "mutex"):
        assert ir.count(f"call void @lf_llvm_{kind}_free(") == 1
    assert ir.index("call void @lf_llvm_future_free") > ir.rindex("call void @lf_llvm_future_await")


def test_escaping_handles():
    ir = emit_llvm_source("""
    fn make() -> Map<Int32,Int32> { return Map{1:42} }
    fn main() -> Int32 {
        let m = make()
        let q: Channel<Int32> = channel(1)
        let a = atomic(1)
        spawn { send(q, atomic_load(a)) }
        let f = async { return 1 }
        return recv(q) + m[1]
    }
    """)
    for kind in ("map", "atomic", "channel", "future"):
        assert f"call void @lf_llvm_{kind}_free(" not in ir


def test_entry_map():
    ir = emit_llvm_source("""
    fn main() -> Int32 {
        let m = Map{1:2}
        var n = 0
        for i in 0..3 { n = n + m[1] }
        return n
    }
    """)
    assert ir.count("call void @lf_llvm_map_free(") == 1


def test_native_lifetime(tmp_path):
    if not shutil.which(os.environ.get("CLANG", "clang")):
        pytest.skip("requires clang")
    path = tmp_path / "private.lf"
    path.write_text(LOCAL, encoding="utf8")
    exe = build_llvm_native_file(path, opt_level=3)
    result = subprocess.run([str(exe)], capture_output=True, check=True, timeout=15)
    assert result.stdout.strip() == b"300"
