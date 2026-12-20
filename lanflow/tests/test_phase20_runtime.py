import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from lanflow.compiler import build_llvm_native_file, emit_llvm_source


CLANG = (shutil.which("clang") or shutil.which("clang-20")
         or Path("D:/tools/llvm-mingw/bin/clang.exe").is_file())

ASYNC = """
fn main() -> Int32 {
    let value = 40
    let f: Future<Int32> = async { return value + 2 }
    return await f
}
"""

CHANNELS = """
fn main() -> Int32 {
    let q: Channel<Int32> = channel(1)
    let done: Channel<Int32> = channel(1)
    for i in 0..4 {
        let value = i+1
        spawn {
            for j in 0..500 { send(q,value+0) }
        }
    }
    for k in 0..4 {
        spawn {
            var total = 0
            for j in 0..500 { let x = recv(q) total = total+x }
            send(done,total)
        }
    }
    var sum = 0
    for j in 0..4 { let x = recv(done) sum = sum+x }
    if sum != 5000 { return 1 }
    return 42
}
"""


class Phase20RuntimeTests(unittest.TestCase):
    def test_capture_and_job_have_one_owner(self):
        for target, size in (("wasm32-unknown-wasi", "i32"),
                             ("x86_64-unknown-linux-gnu", "i64")):
            for source in (ASYNC, CHANNELS):
                ir = emit_llvm_source(source, target=target)
                self.assertIn(f"call ptr @lf_llvm_rt_alloc({size}", ir)
                self.assertIn("call void @lf_llvm_rt_spawn_owned(", ir)
                self.assertNotIn("call void @free(ptr %_raw)", ir)
                self.assertNotIn("call ptr @malloc(", ir)

    @unittest.skipUnless(CLANG, "requires clang")
    def test_saturated_channels_and_future(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "task.lf"
            for source in (ASYNC, CHANNELS, CHANNELS.replace("channel(1)", "channel(17)")):
                path.write_text(source, encoding="utf8")
                exe = build_llvm_native_file(path, opt_level=2)
                for _ in range(3):
                    result = subprocess.run([str(exe)], timeout=15, capture_output=True)
                    self.assertEqual(result.returncode, 42, result.stderr)
