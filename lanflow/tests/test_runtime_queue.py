import unittest
from lanflow.compiler import emit_c11_source


class RuntimeQueueTests(unittest.TestCase):
    def test_join_and_work_have_separate_waiters(self):
        code = emit_c11_source("fn main() -> Int32 { spawn { print(1) } return 0 }")
        self.assertIn("lf_cond_broadcast(&lf_rt_work)", code)
        self.assertIn("lf_cond_wait(&lf_rt_work, &lf_rt_mu)", code)
        self.assertIn("lf_cond_wait(&lf_rt_cv, &lf_rt_mu)", code)
        self.assertIn("lf_cond_broadcast(&lf_rt_cv)", code)
        self.assertIn("lf_runtime_spawn(_lf_task_spawn_", code)

    def test_owned_capture_node_name_collision(self):
        code = emit_c11_source("""
fn main() -> Int32 {
    let _lf_queue_node = 17
    let ch: Channel<Int32> = channel(1)
    spawn { send(ch,_lf_queue_node) }
    return recv(ch)
}
""")
        self.assertIn("LFTaskNode _lf_queue_node_;", code)
        self.assertIn("lf_runtime_spawn_owned(_lf_task_spawn_", code)
        self.assertIn("free(_args);", code)

