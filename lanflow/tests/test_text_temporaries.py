import unittest
from lanflow.compiler import emit_llvm_source


class TemporaryTextTests(unittest.TestCase):
    def test_elide_single_use(self):
        for expression, helper in [
            ("text_len(a+b)", "join_len"),
            ("a+b == c", "join_eq"),
            ("c != a+b", "join_eq"),
        ]:
            body = (
                "return " + expression
                if helper == "join_len"
                else "if " + expression + " { return 1 } return 0"
            )
            source = (
                "fn test(a: Text, b: Text, c: Text) -> Int32 { "
                + body
                + " } fn main() -> Int32 { return 0 }"
            )
            ir = emit_llvm_source(source)
            self.assertIn("@lf_llvm_text_" + helper, ir)
            self.assertNotIn("@lf_llvm_text_concat", ir)

    def test_materialize_returned_and_shared_text(self):
        ir = emit_llvm_source(
            """fn join(a: Text, b: Text) -> Text { return a+b }
            fn main() -> Int32 { let t = join("a","b") print(t) return text_len(t) }"""
        )
        self.assertIn("call ptr @lf_llvm_text_concat", ir)

    def test_phi_use_prevents_fusion(self):
        from lanflow.ir import IRInstruction as I, IRFunction, IRBlock
        from lanflow.llvm_backend import _text_fusions

        fn = IRFunction(
            "test",
            [
                IRBlock(
                    "entry",
                    [I("+", "%s", ("%a", "%b")), I("call text_len", "%n", ("%s",))],
                ),
                IRBlock("join", [I("phi", "%out", ("entry:%s", "other:%a"))]),
            ],
        )
        self.assertEqual(_text_fusions(fn, {"%s": "Text"}), {})
