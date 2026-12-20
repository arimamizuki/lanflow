"""End-to-end checks for compile-time LLVM/C integration."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from lanflow.cli import main
from lanflow.compiler import build_llvm_native_source, build_llvm_native_file
from lanflow.errors import LanFlowError

CLANG = (shutil.which("clang") or shutil.which("clang-20")
         or Path("D:/tools/llvm-mingw/bin/clang.exe").is_file())
PROGRAM = """
extern "C" fn step(x: Int32) -> Int32
fn main() -> Int32 {
    let a = step(10)
    let b = step(11)
    return a+b
}
"""
HELPER = """
static int count;
int step(int x) { ++count; return x+count*7; }
"""


@unittest.skipUnless(CLANG, "requires Clang")
class Phase22Tests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="lanflow ffi ")
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.entry = self.root / "entry.lf"
        self.entry.write_text(PROGRAM, encoding="utf8")
        self.c = self.root / "extra code.c"
        self.c.write_text(HELPER, encoding="utf8")
        self.out = self.root / "test.exe"

    def check_result(self):
        result = subprocess.run([str(self.out)], timeout=10, capture_output=True)
        self.assertEqual(result.returncode, 42, result.stderr)

    def test_cli_joint_and_separate(self):
        sentinel = self.entry.with_suffix(".ll")
        sentinel.write_text("keep")
        for flags in ([], ["--separate-c"], ["--opt", "0"]):
            with patch("subprocess.run", wraps=subprocess.run) as calls:
                status = main([str(self.entry), "build", "--via-llvm", "--c-src",
                               str(self.c), "-o", str(self.out), *flags])
            self.assertEqual(status, 0)
            commands = [c.args[0] for c in calls.call_args_list]
            self.assertEqual(any("-mlink-bitcode-file" in c for c in commands), not flags)
            self.assertFalse(any("-flto" in c for c in commands))
            self.assertEqual(any(str(x).endswith("combined.o") for x in commands[-1]), not flags)
            self.check_result()
            self.assertEqual(sentinel.read_text(), "keep")
            self.assertFalse(list(self.root.glob("*.bc")))

    def test_multi_source_and_source_api(self):
        other = self.root / "other.c"
        other.write_text("int other(void) { return 1; }")
        with patch("subprocess.run", wraps=subprocess.run) as calls:
            build_llvm_native_source(PROGRAM, self.out, extra_c_files=[self.c, other])
        self.assertFalse(any("-mlink-bitcode-file" in c.args[0] for c in calls.call_args_list))
        self.assertIn("@step", self.out.with_suffix(".ll").read_text())
        self.check_result()

    def test_unsupported_clang_falls_back(self):
        run = subprocess.run
        def reject_bitcode(cmd, *args, **kwargs):
            if "-mlink-bitcode-file" in cmd:
                return subprocess.CompletedProcess(cmd, 1, "", "unsupported bitcode")
            return run(cmd, *args, **kwargs)
        with patch("subprocess.run", side_effect=reject_bitcode):
            with self.assertWarnsRegex(RuntimeWarning, "unsupported bitcode"):
                build_llvm_native_file(self.entry, self.out, extra_c_files=[self.c])
        self.check_result()

    def test_options_cannot_conflict(self):
        with self.assertRaisesRegex(LanFlowError, "separate_c"):
            build_llvm_native_file(self.entry, self.out, lto=True, separate_c=True)

