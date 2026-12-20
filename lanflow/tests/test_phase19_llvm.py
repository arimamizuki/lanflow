from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from lanflow.compiler import build_llvm_native_file, emit_llvm_source

CLANG = (
    shutil.which("clang")
    or shutil.which("clang-20")
    or Path("D:/tools/llvm-mingw/bin/clang.exe").is_file()
)

RESULT = """
fn step(n: Int32) -> Result<Int32,Text> {
    if n < 0 { return err("negative") }
    return ok(n+1)
}
fn run(flag: Bool, n: Int32) -> Result<Bool,Text> {
    var value = 0
    if flag {
        let a = step(n)?
        let b = step(a)?
        value = b
    } else { value = 9 }
    return ok(value == 42)
}
fn main() -> Int32 {
    if is_ok(run(true,-1)) { return 1 }
    if unwrap(run(false,40)) { return 2 }
    if unwrap(run(true,40)) { return 42 }
    return 3
}
"""


class Phase19Tests(unittest.TestCase):
    def test_result_phi(self):
        ir = emit_llvm_source(RESULT, optimize=0)
        self.assertIn("lf.try.1.ok:", ir)
        self.assertRegex(ir, r"phi i32 .*%lf\.try\.1\.ok")
        self.assertIn("insertvalue { i1, i1, ptr } zeroinitializer, ptr", ir)

    def run_native(self, source, level):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "input.lf"
            path.write_text(source, encoding="utf8")
            exe = build_llvm_native_file(path, opt_level=level)
            p = subprocess.run([str(exe)], capture_output=True, text=True, timeout=10)
            self.assertEqual(p.returncode, 42, p.stderr)
            return p.stdout

    @unittest.skipUnless(CLANG, "requires clang")
    def test_result_error_and_success(self):
        for level in (0, 2):
            with self.subTest(level=level):
                self.assertEqual(self.run_native(RESULT, level), "")

    @unittest.skipUnless(CLANG, "requires clang")
    def test_text_and_option(self):
        output = self.run_native(
            """
fn main() -> Int32 {
    let absent: Option<Int32> = none()
    print(is_some(absent))
    let c: Char = 'a'
    print(c)
    let text = c + "b" + 'c'
    print(text)
    if text != "abc" { return 1 }
    return text_len(text)+39
}
""",
            2,
        )
        self.assertEqual(output, "0\na\nabc\n")
