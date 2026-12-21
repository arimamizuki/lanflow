"""Targeted tests for Phase 43: UInt32, select, nested field/index writes, and self-hosted direct LLVM IR."""
from __future__ import annotations

from pathlib import Path
import tempfile

import pytest

from lanflow.compiler import build_native_source, check_source, run_source
from lanflow.errors import LanFlowError


NESTED_WRITE_PROGRAM = """
record Leaf { a: Int32, b: Int32 }
record Mid { leaf: Leaf, nums: Array<Int32> }
record Top { mid: Mid }

fn bump(p: &mut Top) -> Unit {
    p.mid.leaf.a = p.mid.leaf.a + 5
    (*p).mid.leaf.b = (*p).mid.leaf.b + 3
}

fn main() -> Int32 {
    var top = Top { mid: Mid { leaf: Leaf { a: 1, b: 2 }, nums: [10, 20] } }
    let saved = top
    top.mid.leaf.a = 10
    if saved.mid.leaf.a != 1 || top.mid.leaf.a != 10 { return 1 }
    bump(&mut top)
    if top.mid.leaf.a != 15 || top.mid.leaf.b != 5 { return 2 }
    top.mid.nums[1] = 77
    if top.mid.nums[1] != 77 { return 3 }
    var tops = [top]
    tops[0].mid.leaf.a = 33
    if tops[0].mid.leaf.a != 33 || top.mid.leaf.a != 15 { return 4 }
    var tmap = Map{"k": top}
    tmap["k"].mid.leaf.b = 44
    if tmap["k"].mid.leaf.b != 44 { return 5 }
    var grid = [[1, 2], [3, 4]]
    grid[1][0] = 99
    if grid[1][0] != 99 { return 6 }
    return 42
}
"""


def test_nested_field_and_index_writes_three_way():
    assert run_source(NESTED_WRITE_PROGRAM) == 42
    import subprocess

    with tempfile.TemporaryDirectory() as tmp:
        for via_ssa in (False, True):
            exe = build_native_source(
                NESTED_WRITE_PROGRAM,
                Path(tmp) / f"nested_{int(via_ssa)}.exe",
                opt_level=2,
                via_ssa=via_ssa,
            )
            res = subprocess.run([str(exe)], capture_output=True, text=True, timeout=15)
            assert res.returncode == 42, f"via_ssa={via_ssa}: rc={res.returncode} err={res.stderr}"


def test_nested_write_rejects_immutable_root_and_ref():
    bad_immutable = """
    record Inner { x: Int32 }
    record Outer { inner: Inner }
    fn main() -> Int32 {
        let o = Outer { inner: Inner { x: 1 } }
        o.inner.x = 2
        return o.inner.x
    }
    """
    with pytest.raises(LanFlowError, match="cannot assign to field of immutable binding o"):
        check_source(bad_immutable)

    bad_ref = """
    record Inner { x: Int32 }
    record Outer { inner: Inner }
    fn touch(p: &Outer) -> Unit { p.inner.x = 2 }
    fn main() -> Int32 { return 0 }
    """
    with pytest.raises(LanFlowError, match="cannot assign through immutable reference"):
        check_source(bad_ref)


def test_uint32_field_literal_assignment():
    src = """
    record BoxU { u: UInt32 }
    fn main() -> Int32 {
        let init: UInt32 = 1
        var b = BoxU { u: init }
        b.u = 4000000000
        if b.u > 100 && b.u / 2 == 2000000000 { return 42 }
        return 1
    }
    """
    assert run_source(src) == 42
