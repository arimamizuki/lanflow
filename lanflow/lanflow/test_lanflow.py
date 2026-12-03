import unittest

from lanflow.compiler import check_source, parse_source, run_source
from lanflow.errors import LanFlowError
from lanflow.lexer import Lexer
from lanflow.token import TokenKind


class LexerTests(unittest.TestCase):
    def test_keywords_and_operators(self):
        tokens = Lexer("fn main() -> Int32 { return 1 + 2 }").tokenize()
        kinds = [token.kind for token in tokens]
        self.assertIn(TokenKind.FN, kinds)
        self.assertIn(TokenKind.ARROW, kinds)
        self.assertIn(TokenKind.PLUS, kinds)

    def test_extended_spec_keywords_are_reserved(self):
        tokens = Lexer(
            "module import record enum interface match defer channel send recv "
            "stage pipeline capacity effects async await unsafe"
        ).tokenize()
        kinds = {token.kind for token in tokens}
        self.assertIn(TokenKind.MODULE, kinds)
        self.assertIn(TokenKind.PIPELINE, kinds)
        self.assertIn(TokenKind.EFFECTS, kinds)
        self.assertIn(TokenKind.ASYNC, kinds)

    def test_comments_and_strings(self):
        tokens = Lexer('// c\nlet s = "ok\\n"').tokenize()
        self.assertEqual(tokens[0].kind, TokenKind.NEWLINE)
        self.assertEqual(tokens[4].lexeme, "ok\n")
        self.assertEqual(tokens[1].span.line, 2)

    def test_numeric_and_character_literals(self):
        tokens = Lexer("const pi = 3.14e0; let c = 'x'").tokenize()
        self.assertIn(TokenKind.FLOAT, [token.kind for token in tokens])
        self.assertIn(TokenKind.CHAR, [token.kind for token in tokens])


class ParserTests(unittest.TestCase):
    def test_function_and_expression(self):
        program = parse_source("fn main() -> Int32 { return 2 * (3 + 4) }")
        self.assertEqual(program.functions[0].name, "main")

    def test_array_loop(self):
        program = parse_source(
            "fn main() -> Int32 { for x in [1, 2] { print(x) } return 0 }"
        )
        self.assertEqual(len(program.functions[0].body.statements), 2)

    def test_index_expression(self):
        program = parse_source("fn main() -> Int32 { let xs = [4, 5] return xs[1] }")
        self.assertEqual(program.functions[0].body.statements[-1].value.index.value, 1)

    def test_do_while_statement(self):
        program = parse_source("fn main() -> Int32 { do { print(1) } while false return 0 }")
        self.assertEqual(program.functions[0].body.statements[0].__class__.__name__, "DoWhileStmt")

    def test_record_declaration_and_field_access(self):
        source = """
        record Point { x: Int32, y: Int32 }
        fn main() -> Int32 {
            var p: Point = Point { x: 2, y: 3 }
            p.x = 5
            return p.x + p.y
        }
        """
        program = parse_source(source)
        self.assertEqual(program.records[0].name, "Point")
        self.assertEqual(len(program.records[0].fields), 2)


class TypeCheckerTests(unittest.TestCase):
    def test_valid_program(self):
        source = "fn main() -> Int32 { let x: Int32 = 1 return x }"
        check_source(source)

    def test_moved_binding_is_rejected(self):
        source = """
        fn main() -> Int32 {
            let q: Channel<Int32> = channel(1)
            let value: Int32 = 7
            send(q, value)
            print(value)
            return 0
        }
        """
        with self.assertRaises(LanFlowError):
            check_source(source)

    def test_float_char_const_and_index(self):
        source = """
        fn main() -> Float64 {
            const prefix: Text = "v="
            let c: Char = 'x'
            let values: Array<Float64> = [1.5, 2.5]
            print(prefix + c)
            return values[1] + 0.5
        }
        """
        check_source(source)

    def test_record_type_and_immutable_field_rejection(self):
        valid = """
        record Point { x: Int32, y: Int32 }
        fn main() -> Int32 {
            var p: Point = Point { x: 2, y: 3 }
            p.x = 5
            return p.x + p.y
        }
        """
        check_source(valid)
        invalid = valid.replace("var p", "let p")
        with self.assertRaises(LanFlowError):
            check_source(invalid)


class InterpreterTests(unittest.TestCase):
    def test_arithmetic(self):
        source = "fn main() -> Int32 { return 6 * 7 }"
        self.assertEqual(run_source(source), 42)

    def test_channel(self):
        source = """
        fn main() -> Int32 {
            let q: Channel<Int32> = channel(1)
            spawn {
                let value: Int32 = 41
                send(q, value)
                close(q)
            }
            let result: Int32 = recv(q)
            return result + 1
        }
        """
        self.assertEqual(run_source(source), 42)

    def test_float_char_and_index_runtime(self):
        source = """
        fn main() -> Float64 {
            const prefix: Text = "v="
            let c: Char = 'x'
            let values: Array<Float64> = [1.5, 2.5]
            print(prefix + c)
            return values[1] + 0.5
        }
        """
        self.assertEqual(run_source(source), 3.0)

    def test_do_while_runtime(self):
        source = """
        fn main() -> Int32 {
            var x: Int32 = 0
            do {
                x = x + 1
            } while x < 3
            return x
        }
        """
        self.assertEqual(run_source(source), 3)

    def test_record_runtime(self):
        source = """
        record Point { x: Int32, y: Int32 }
        fn main() -> Int32 {
            var p: Point = Point { x: 2, y: 3 }
            p.x = 5
            return p.x + p.y
        }
        """
        self.assertEqual(run_source(source), 8)


if __name__ == "__main__":
    unittest.main()
