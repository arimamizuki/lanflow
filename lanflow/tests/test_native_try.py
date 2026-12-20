import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from functools import partial

from lanflow.compiler import (
    build_llvm_native_file,
    emit_c11_source,
    emit_llvm_source,
    check_source,
)
from lanflow.errors import LanFlowError
from lanflow.native_try import lower_native_try, walk
from lanflow.ast import TryCatchStmt

CLANG = (
    shutil.which("clang")
    or shutil.which("clang-20")
    or Path("D:/tools/llvm-mingw/bin/clang.exe").is_file()
)
SOURCE = """
fn main() -> Int32 {
    let a: Option<Int32> = none()
    let b: Result<Int32,Text> = err("missing")
    var n = 0
    try {
        try { n = unwrap(a) }
        catch inner { print(inner) n = 39 }
        n = unwrap(b)
        n = 0
    } catch outer { print(outer) n = n+3 }
    return n
}
"""


class NativeTryTests(unittest.TestCase):
    def test_preserves_interpreter_tree(self):
        program = check_source(SOURCE)
        lowered = lower_native_try(program)
        self.assertEqual(sum(isinstance(n, TryCatchStmt) for n in walk(program)), 2)
        self.assertFalse(any(isinstance(n, TryCatchStmt) for n in walk(lowered)))
        self.assertIs(lowered, lower_native_try(lowered))

    def test_unsupported_errors_are_diagnosed(self):
        for emit in (
            emit_c11_source,
            partial(emit_c11_source, via_ssa=True),
            emit_llvm_source,
        ):
            for source in (
                "fn bad(x: Option<Int32>) -> Int32 { return unwrap(x) } fn main() -> Int32 { let x: Option<Int32> = none() try { return bad(x) } catch e { return 42 } }",
                "fn main() -> Int32 { let x: Result<Int32,Int32> = err(9) try { return unwrap(x) } catch e { return 42 } }",
                "fn main() -> Int32 { let x = 0 try { return 4/x } catch e { return 42 } }",
            ):
                with self.subTest(emit=emit, source=source):
                    with self.assertRaisesRegex(LanFlowError, "native try"):
                        emit(source)

    @unittest.skipUnless(CLANG, "requires clang")
    def test_nested_handlers(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "nested.lf"
            path.write_text(SOURCE, encoding="utf8")
            for level in (0, 2):
                exe = build_llvm_native_file(path, opt_level=level)
                result = subprocess.run(
                    [str(exe)], capture_output=True, text=True, timeout=10
                )
                self.assertEqual(result.returncode, 42, result.stderr)
                self.assertEqual(
                    result.stdout,
                    "unwrap called on none\nunwrap called on err: missing\n",
                )
