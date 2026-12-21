"""Unsigned shifts, division and comparisons must survive SSA optimization."""
import shutil
import subprocess

import pytest

from lanflow.compiler import build_native_source, build_llvm_native_source, run_source


SOURCE = """
fn high(x: UInt32, n: UInt32) -> UInt32 {
    let zero: UInt32 = 0
    if x < 2000000000 || x / 2 != 2000000000 || x % 3 != 1 { return zero }
    if (x >> 31) != 1 || (x >> n) != x || (x << (n + 1)) != 3705032704 { return zero }
    return x
}
fn main() -> Int32 {
    let input: UInt32 = 4000000000
    let count: UInt32 = 32
    let max: UInt32 = 4294967295
    if max + 1 != 0 || max >> 32 != max || max << 33 != 4294967294 { return 1 }
    print(high(input, count))
    return 42
}
"""


def test_uint32_reference(capsys):
    assert run_source(SOURCE) == 42
    assert capsys.readouterr().out == "4000000000\n"


@pytest.mark.parametrize("mode", ["ast", "ssa", "llvm"])
@pytest.mark.parametrize("opt", [0, 3])
def test_uint32_native(mode, opt, tmp_path):
    if mode == "llvm" and not (shutil.which("clang") or shutil.which("clang-20")):
        pytest.skip("requires clang")
    if mode != "llvm" and not shutil.which("gcc"):
        pytest.skip("requires gcc")
    exe = tmp_path / "unsigned.exe"
    if mode == "llvm":
        build_llvm_native_source(SOURCE, exe, opt_level=opt)
    else:
        build_native_source(SOURCE, exe, via_ssa=mode == "ssa", opt_level=opt)
    done = subprocess.run([exe], text=True, capture_output=True, timeout=10)
    assert (done.returncode, done.stdout, done.stderr) == (42, "4000000000\n", "")
