from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from lanflow.compiler import check_source, build_llvm_native_file, emit_llvm_source
from lanflow.ir import lower_to_ssa, optimize_ssa

CLANG = (shutil.which("clang") or shutil.which("clang-20")
         or Path("D:/tools/llvm-mingw/bin/clang.exe").is_file())

SOURCE = """
fn change(p: &mut Int32) -> Unit { *p = 9 }
fn copy(x: Float64) -> Float64 { let y = x return y as Float64 }
fn main() -> Int32 {
    let a = "ab"
    let b = "cd"
    print(a+b)
    print(b+a)
    var x = 3
    let old = x+1
    change(&mut x)
    print(old)
    print(x+1)
    print(copy(-0.0))
    return 0
}
"""

class Phase21Tests(unittest.TestCase):
    def test_loop_field_reads(self):
        src = """
record V { n: Int32 }
fn total(v: V) -> Int32 {
    var sum = 0
    for i in 0..4 { sum = sum + v.n + v.n }
    return sum
}
fn main() -> Int32 { return total(V { n: 3 }) }
"""
        mod = optimize_ssa(lower_to_ssa(check_source(src)), 2)
        fn = next(f for f in mod.functions if f.name == "total")
        reads = [b.name for b in fn.blocks for i in b.instructions if i.op == "field.get"]
        self.assertEqual(reads, ["entry"])

    def test_mutating_record_stays_inside_loop(self):
        src = """
record V { n: Int32 }
fn main() -> Int32 {
    var v = V { n: 1 }
    for i in 0..3 { v.n = v.n + 1 }
    return v.n
}
"""
        mod = optimize_ssa(lower_to_ssa(check_source(src)), 2)
        reads = [b.name for b in mod.functions[0].blocks for i in b.instructions if i.op == "field.get"]
        self.assertNotIn("entry", reads)
        self.assertGreaterEqual(len(reads), 2)

    def test_ordered_text_and_signed_zero(self):
        for level in (0, 2):
            ir = emit_llvm_source(SOURCE, optimize=level)
            self.assertEqual(ir.count("call ptr @lf_llvm_text_concat("), 2)
            self.assertNotIn("fadd double 0.0,", ir)

    @unittest.skipUnless(CLANG, "requires clang")
    def test_native_outputs(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "values.lf"
            path.write_text(SOURCE, encoding="utf8")
            for level in (0, 2):
                exe = build_llvm_native_file(path, opt_level=level)
                result = subprocess.run([str(exe)], timeout=10, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.splitlines(), ["abcd", "cdab", "4", "10", "-0"])
