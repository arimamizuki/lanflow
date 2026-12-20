from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from lanflow.cli import main
from lanflow.compiler import emit_llvm_source, build_llvm_native_file

CLANG = shutil.which("clang") or shutil.which("clang-20") or Path("D:/tools/llvm-mingw/bin/clang.exe").is_file()


class LLVMNativeTests(unittest.TestCase):
    def test_exponent_has_float_type_and_decimal_point(self):
        ir = emit_llvm_source("""
fn scale(x: Float64) -> Float64 {
    if x < -0.00001 { return 1.0e20 }
    return x
}
fn main() -> Int32 { return 0 }
""")
        self.assertIn("double 1.0e+20", ir)
        self.assertIn("double 1.0e-05", ir)

    @unittest.skipUnless(CLANG, "requires clang")
    def test_cli_with_external_source(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            entry = root / "scale.lf"
            extra = root / "helper.c"
            exe = root / "scale.exe"
            extra.write_text("int read_value(void) { return 41; }")
            entry.write_text('extern "C" fn read_value() -> Int32\nfn main() -> Int32 { return read_value()+1 }')
            entry.with_suffix(".ll").write_text("keep")
            self.assertEqual(main([str(entry), "build", "--via-llvm", "--c-src", str(extra), "-o", str(exe)]), 0)
            self.assertEqual(subprocess.run([str(exe)], timeout=10).returncode, 42)
            self.assertEqual(entry.with_suffix(".ll").read_text(), "keep")

    @unittest.skipUnless(CLANG, "requires clang")
    def test_bursts_and_channel_close(self):
        with tempfile.TemporaryDirectory() as d:
            entry = Path(d) / "burst.lf"
            entry.write_text("""
fn main() -> Int32 {
    let done: Channel<Int32> = channel(1)
    var total = 0
    for i in 0..100 {
        for j in 0..8 {
            let x = j+1
            spawn { send(done,x) }
        }
        for k in 0..8 { let x = recv(done) total = total+x }
    }
    close(done)
    if total != 3600 { return 1 }
    return 0
}
""")
            exe = build_llvm_native_file(entry)
            subprocess.run([str(exe)], check=True, timeout=20)
