import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from lanflow.llvm_rt import LLVM_RUNTIME_C

CLANG = os.environ.get("CLANG") or shutil.which("clang") or shutil.which("clang-20")
PROBE = r"""
#include <assert.h>
static void *tickets, *ready, *gate;
static int seen[32768];
static void collect(void *arg) {
    (void)arg;
    lf_llvm_atomic_add_i32(ready, 1);
    // Force all four jobs to start before any job may finish. A burst
    // on an already idle pool must wake more than one waiting worker.
    while (!lf_llvm_atomic_load_i32(gate)) lf_llvm_sleep_ms(1);
    for (int i = 0; i < 8192; ++i) {
        int t = lf_llvm_atomic_add_i32(tickets, 1);
        assert(t >= 0 && t < 32768);
        seen[t] = 1;
    }
}
int main(void) {
    lf_llvm_rt_init_small();
    tickets = lf_llvm_atomic_new_i32(-2);
    assert(lf_llvm_atomic_add_i32(tickets, -3) == -2);
    assert(lf_llvm_atomic_load_i32(tickets) == -5);
    ready = lf_llvm_atomic_new_i32(0);
    gate = lf_llvm_atomic_new_i32(0);
    for (int round = 0; round < 16; ++round) {
        lf_llvm_atomic_store_i32(gate, 0);
        lf_llvm_atomic_store_i32(ready, 0);
        lf_llvm_atomic_store_i32(tickets, 0);
        memset(seen, 0, sizeof(seen));
        for (int i = 0; i < 4; ++i) lf_llvm_rt_spawn(collect, NULL);
        while (lf_llvm_atomic_load_i32(ready) < 4) lf_llvm_sleep_ms(1);
        lf_llvm_atomic_store_i32(gate, 1);
        lf_mu_lock(&lf_rt_mu);
        while (lf_rt_pending) lf_cv_wait(&lf_rt_cv, &lf_rt_mu);
        lf_mu_unlock(&lf_rt_mu);
        assert(lf_llvm_atomic_load_i32(tickets) == 32768);
        for (int i = 0; i < 32768; ++i) assert(seen[i] == 1);
    }
    lf_llvm_rt_join_all();
    lf_llvm_parallel_counter_free(tickets);
    lf_llvm_parallel_counter_free(ready);
    lf_llvm_parallel_counter_free(gate);
    return 0;
}
"""


@unittest.skipUnless(CLANG, "requires clang")
class AtomicRuntimeTests(unittest.TestCase):
    def test_repeated_burst_and_unique_tickets(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "burst.c"
            path.write_text(LLVM_RUNTIME_C + PROBE, encoding="utf8")
            exe = path.with_suffix(".exe")
            subprocess.run([CLANG, "-std=c11", "-O2", str(path), "-pthread",
                            "-o", str(exe)], check=True, timeout=60)
            subprocess.run([str(exe)], env=dict(os.environ, LANFLOW_WORKERS="4"),
                           check=True, timeout=30)
