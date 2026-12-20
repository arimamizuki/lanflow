from pathlib import Path
import os
import shutil
import subprocess
import tempfile
import unittest

from lanflow.compiler import build_llvm_native_file
from lanflow.llvm_rt import LLVM_RUNTIME_C

CLANG = shutil.which("clang") or shutil.which("clang-20")
if not CLANG and Path("D:/tools/llvm-mingw/bin/clang.exe").is_file():
    CLANG = "D:/tools/llvm-mingw/bin/clang.exe"

# Exercise both cases: work already queued at a blocking wait, and work
# submitted later. Use real channels rather than relying on scheduling delays.
PROBE = r"""
#include <assert.h>
static void *queue, *future, *mutex;
static int value = 42;
static void send_one(void *p) { lf_llvm_chan_send(queue, &value); }
static void receive_one(void *p) {
    int got = 0;
    lf_llvm_chan_recv(queue, &got);
    assert(got == 42);
}
static void pick(void *p) {
    int got = 0;
    LFChan *channels[] = {queue};
    void *outputs[] = {&got};
    assert(lf_llvm_select_pick(channels, 1, 0, outputs) == 0);
    assert(got == 42);
}
static void complete(void *p) { lf_llvm_future_complete(future, &value); }
static void nested(void *p) {
    int got = 0;
    lf_llvm_rt_spawn(complete, NULL);
    lf_llvm_future_await(future, &got);
    assert(got == 42);
}
static void lock_one(void *p) {
    int got = 0;
    lf_llvm_mutex_get(mutex, &got);
    assert(got == 42);
}
static void check_join(void) {
    lf_llvm_rt_join_all();
    assert(!lf_rt_workers && !lf_rt_pending && !lf_rt_running && !lf_rt_blocked);
}
int main(int argc, char **argv) {
    if (argc == 3) {
        lf_llvm_rt_init_small();
        assert(lf_rt_target == 4);
        queue = lf_llvm_chan_new(1, sizeof(int));
        // All four workers block. The fifth receiver and five senders
        // depend on expansion, without further submissions from main.
        lf_mu_lock(&lf_rt_mu);
        for (int i = 0; i < 5; ++i) lf_llvm_rt_spawn(receive_one, NULL);
        for (int i = 0; i < 5; ++i) lf_llvm_rt_spawn(send_one, NULL);
        assert(lf_rt_workers == 4);
        lf_mu_unlock(&lf_rt_mu);
        check_join();
        assert(lf_rt_target == 256);
        return 0;
    }
    lf_llvm_rt_init();
    assert(argc == 2 && lf_rt_target == atoi(argv[1]));
    if (lf_rt_target != 1) return 0;
    queue = lf_llvm_chan_new(1, sizeof(int));
    future = lf_llvm_future_new(sizeof(int));
    mutex = lf_llvm_mutex_new(sizeof(int), &value);
    // Submit while holding the pool's recursive mutex to force a queued pair.
    lf_mu_lock(&lf_rt_mu);
    lf_llvm_rt_spawn(receive_one, NULL);
    lf_llvm_rt_spawn(send_one, NULL);
    assert(lf_rt_workers == 1);
    lf_mu_unlock(&lf_rt_mu);
    check_join();
    lf_llvm_rt_spawn(pick, NULL);
    lf_llvm_rt_spawn(send_one, NULL);
    check_join();
    lf_llvm_rt_spawn(nested, NULL);
    check_join();
    lf_llvm_mutex_lock(mutex);
    lf_llvm_rt_spawn(lock_one, NULL);
    lf_llvm_rt_spawn(send_one, NULL);
    receive_one(NULL);
    lf_llvm_mutex_unlock(mutex);
    check_join();
    send_one(NULL);
    lf_llvm_rt_spawn(send_one, NULL);
    lf_llvm_rt_spawn(receive_one, NULL);
    check_join();
    receive_one(NULL);
    return 0;
}
"""


@unittest.skipUnless(CLANG, "requires clang")
class WorkerTargetTests(unittest.TestCase):
    def test_wait_compensation_and_config(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "workers.c"
            exe = source.with_suffix(".exe")
            source.write_text(LLVM_RUNTIME_C + PROBE, encoding="utf8")
            subprocess.run([CLANG, "-std=c11", "-O2", str(source), "-pthread",
                            "-o", str(exe)], check=True, timeout=60)
            subprocess.run([str(exe), "auto", "blocked"],
                           env=dict(os.environ, LANFLOW_WORKERS=""), check=True, timeout=10)
            for setting, expected in [("", 256), ("1", 1), ("7", 7), ("0", 256),
                                      ("257", 256), ("2x", 256), ("-1", 256),
                                      ("999999999999999", 256)]:
                with self.subTest(setting=setting):
                    env = dict(os.environ, LANFLOW_WORKERS=setting)
                    subprocess.run([str(exe), str(expected)], env=env, check=True, timeout=10)

    def test_llvm_channel_progress(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "handoff.lf"
            path.write_text("""
fn main() -> Int32 {
    let data: Channel<Int32> = channel(1)
    let done: Channel<Int32> = channel(1)
    spawn { let n = recv(data) send(done,n+1) }
    spawn { send(data,41) }
    return recv(done)
}
""", encoding="utf8")
            exe = build_llvm_native_file(path)
            for target in (1, 2, 8):
                env = dict(os.environ, LANFLOW_WORKERS=str(target))
                p = subprocess.run([str(exe)], env=env, timeout=10)
                self.assertEqual(p.returncode, 42)


class ShortTaskTests(unittest.TestCase):
    def test_task_hint_is_conservative(self):
        from lanflow.compiler import emit_llvm_source
        small = """
fn main() -> Int32 {
    let q: Channel<Int32> = channel(4)
    spawn { send(q,42) }
    return recv(q)
}
"""
        hint = "call void @lf_llvm_rt_init_small()"
        self.assertIn(hint, emit_llvm_source(small))
        self.assertNotIn(hint, emit_llvm_source(small, target="wasm32-unknown-wasi"))
        for program in (
            small.replace("send(q,42)", "for i in 0..3 { send(q,i+1) }"),
            small.replace("send(q,42)", "print(7) send(q,42)"),
            'extern "C" fn foreign() -> Int32\n' + small,
            'fn work() -> Int32 { return 42 }\n' + small.replace("send(q,42)", "send(q,work())"),
        ):
            with self.subTest(program=program):
                self.assertNotIn(hint, emit_llvm_source(program))
