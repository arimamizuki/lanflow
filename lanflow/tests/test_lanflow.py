import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from lanflow.compiler import check_source, emit_c11_source, emit_ssa_source, parse_source, run_file, run_source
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

    def test_select_statement_parse(self):
        program = parse_source(
            "fn main() -> Int32 { select { default => { return 0 } } return 1 }"
        )
        self.assertEqual(program.functions[0].body.statements[0].__class__.__name__, "SelectStmt")

    def test_nested_generic_type_closing_tokens(self):
        program = parse_source(
            "fn main() -> Int32 { let q: Array<Channel<Int32>> = [] return 0 }"
        )
        self.assertEqual(program.functions[0].body.statements[0].type_name.name, "Array")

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

    def test_enum_declaration_and_match(self):
        source = """
        enum Status { Ready, Failed }
        fn main() -> Int32 {
            let status: Status = Status.Ready
            match status {
                Status.Ready => { return 1 }
                Status.Failed => { return 0 }
            }
            return 0
        }
        """
        program = parse_source(source)
        self.assertEqual(program.enums[0].name, "Status")
        self.assertEqual(program.enums[0].variants[0].name, "Ready")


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

    def test_spawn_capture_requires_synchronization(self):
        invalid = """
        fn main() -> Int32 {
            var total: Int32 = 0
            spawn { total = 1 }
            return 0
        }
        """
        with self.assertRaises(LanFlowError):
            check_source(invalid)
        valid = """
        fn main() -> Int32 {
            let guard: Mutex<Int32> = mutex(0)
            spawn { lock(guard) unlock(guard) }
            return 0
        }
        """
        check_source(valid)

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

    def test_enum_match_exhaustiveness(self):
        valid = """
        enum Status { Ready, Failed }
        fn main() -> Int32 {
            let status: Status = Status.Ready
            match status {
                Status.Ready => { return 1 }
                Status.Failed => { return 0 }
            }
            return 0
        }
        """
        check_source(valid)
        invalid = valid.replace("Status.Failed => { return 0 }", "")
        with self.assertRaises(LanFlowError):
            check_source(invalid)

    def test_option_result_and_try_typecheck(self):
        source = """
        fn main() -> Int32 {
            let maybe: Option<Int32> = some(7)
            let answer: Result<Int32, Text> = ok(unwrap(maybe))
            try {
                return unwrap(answer)
            } catch message {
                print(message)
                return 0
            }
        }
        """
        check_source(source)

    def test_result_question_mark_propagates_error(self):
        source = """
        fn maybe(flag: Bool) -> Result<Int32, Text> {
            if flag { return err("bad") }
            return ok(7)
        }
        fn add_one(flag: Bool) -> Result<Int32, Text> {
            let value: Int32 = maybe(flag)?
            return ok(value + 1)
        }
        fn main() -> Int32 {
            let failed: Result<Int32, Text> = add_one(true)
            let passed: Result<Int32, Text> = add_one(false)
            if is_ok(failed) { return 1 }
            if is_ok(passed) { return 0 }
            return 2
        }
        """
        self.assertEqual(run_source(source), 0)

    def test_result_question_mark_requires_result_return(self):
        source = "fn main() -> Int32 { let value: Int32 = ok(1)? return value }"
        with self.assertRaises(LanFlowError):
            check_source(source)

    def test_closure_typecheck(self):
        source = """
        fn main() -> Int32 {
            let base: Int32 = 40
            let add = fn(x: Int32) -> Int32 { return base + x }
            return add(2)
        }
        """
        check_source(source)

    def test_module_import_typecheck(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "math.lf").write_text(
                "module math\nfn inc(x: Int32) -> Int32 { return x + 1 }\n",
                encoding="utf-8",
            )
            main = root / "main.lf"
            main.write_text(
                "module app\nimport math\nfn main() -> Int32 { return inc(41) }\n",
                encoding="utf-8",
            )
            self.assertEqual(run_file(main), 42)

    def test_type_alias_and_explicit_cast(self):
        source = """
        type Meter = Int32
        fn main() -> Float64 {
            let distance: Meter = 3
            return distance as Float64 + 0.5
        }
        """
        self.assertEqual(run_source(source), 3.5)

    def test_interface_impl_method(self):
        source = """
        record Point { x: Int32, y: Int32 }
        interface Summable { fn sum(self: Point) -> Int32 }
        impl Summable for Point {
            fn sum(self: Point) -> Int32 { return self.x + self.y }
        }
        fn main() -> Int32 {
            let p: Point = Point { x: 2, y: 3 }
            return p.sum()
        }
        """
        self.assertEqual(run_source(source), 5)

    def test_effect_annotation_boundary(self):
        valid = "fn main() -> Int32 effects {io} { print(1) return 0 }"
        check_source(valid)
        invalid = "fn main() -> Int32 effects {cpu} { print(1) return 0 }"
        with self.assertRaises(LanFlowError):
            check_source(invalid)

    def test_stage_pipeline_topology(self):
        valid = """
        stage parse(input: Channel<Text>) capacity 2 effects {cpu} { return }
        stage sink(input: Channel<Text>) capacity 2 effects {cpu} { return }
        pipeline flow { parse -> sink }
        fn main() -> Int32 { return 0 }
        """
        check_source(valid)
        invalid = valid.replace("parse -> sink", "parse -> missing")
        with self.assertRaises(LanFlowError):
            check_source(invalid)
        cyclic = valid.replace("parse -> sink", "parse -> sink\n    sink -> parse")
        with self.assertRaises(LanFlowError):
            check_source(cyclic)
        feedback = valid.replace("parse -> sink", "parse -> sink\n    feedback sink -> parse")
        check_source(feedback)

    def test_range_for_runtime(self):
        source = """
        fn main() -> Int32 {
            var total: Int32 = 0
            for i in 0..5 { total = total + i }
            return total
        }
        """
        self.assertEqual(run_source(source), 10)

    def test_mutex_and_atomic_runtime(self):
        source = """
        fn main() -> Int32 {
            let m: Mutex<Int32> = mutex(0)
            lock(m)
            unlock(m)
            let a: Atomic<Int32> = atomic(4)
            atomic_store(a, 5)
            return atomic_load(a)
        }
        """
        self.assertEqual(run_source(source), 5)

    def test_file_capability_type_boundary(self):
        source = """
        fn main() -> Int32 effects {io} {
            let cap: FileCap = file_cap()
            let data: Result<Text, Text> = read_file(cap, "input.txt")
            return 0
        }
        """
        check_source(source)

    def test_async_await_runtime(self):
        source = """
        fn main() -> Int32 {
            let task = async { print(1) }
            await task
            return 0
        }
        """
        self.assertEqual(run_source(source), 0)

    def test_if_expression_runtime(self):
        source = "fn main() -> Int32 { let value: Int32 = if true { 4 } else { 9 } return value }"
        self.assertEqual(run_source(source), 4)

    def test_elif_control_flow_runtime(self):
        source = """
        fn main() -> Int32 {
            let value: Int32 = 2
            if value == 0 { return 10 }
            elif value == 1 { return 11 }
            elif value == 2 { return 12 }
            else { return 13 }
        }
        """
        self.assertEqual(run_source(source), 12)

    def test_else_if_control_flow_runtime(self):
        source = """
        fn main() -> Int32 {
            let value: Int32 = 1
            if value == 0 { return 10 }
            else if value == 1 { return 11 }
            else { return 12 }
        }
        """
        self.assertEqual(run_source(source), 11)

    def test_match_expression_runtime(self):
        source = """
        enum Status { Ready, Failed }
        fn main() -> Int32 {
            let status: Status = Status.Ready
            return match status {
                Status.Ready => 1
                Status.Failed => 0
            }
        }
        """
        self.assertEqual(run_source(source), 1)

    def test_integer_bitwise_runtime(self):
        source = "fn main() -> Int32 { return (1 << 3) | (8 ^ 3) }"
        self.assertEqual(run_source(source), 11)

    def test_unsigned_integer_types(self):
        source = "fn main() -> UInt32 { let value: UInt32 = 4 return value + 2 }"
        self.assertEqual(run_source(source), 6)
        bitwise = "fn main() -> UInt32 { let value: UInt32 = 4 return value | 2 }"
        self.assertEqual(run_source(bitwise), 6)
        invalid = "fn main() -> UInt8 { let value: UInt8 = 300 return value }"
        with self.assertRaises(LanFlowError):
            check_source(invalid)

    def test_compound_assignment_runtime(self):
        source = """
        fn main() -> Int32 {
            var value: Int32 = 2
            value += 3
            value *= 4
            value -= 1
            return value
        }
        """
        self.assertEqual(run_source(source), 19)

    def test_loop_control_must_be_inside_loop(self):
        with self.assertRaises(LanFlowError):
            check_source("fn main() -> Int32 { break return 0 }")
        with self.assertRaises(LanFlowError):
            check_source("fn main() -> Int32 { continue return 0 }")
        with self.assertRaises(LanFlowError):
            check_source("fn main() -> Int32 { let f = fn() -> Unit { break } return 0 }")

    def test_loop_control_is_valid_inside_nested_loop(self):
        source = """
        fn main() -> Int32 {
            var total: Int32 = 0
            while total < 3 {
                total += 1
                if total == 2 { continue }
                if total == 3 { break }
            }
            return total
        }
        """
        self.assertEqual(run_source(source), 3)

    def test_index_assignment_runtime(self):
        source = """
        fn main() -> Int32 {
            var values: Array<Int32> = [1, 2]
            values[0] = 9
            return values[0]
        }
        """
        self.assertEqual(run_source(source), 9)

    def test_heterogeneous_tuple_runtime(self):
        source = """
        fn main() -> Int32 {
            let item: Tuple<Int32, Text> = (40, "ok")
            if item[1] == "ok" { return item[0] + 2 }
            return 0
        }
        """
        self.assertEqual(run_source(source), 42)

    def test_tuple_index_must_be_in_bounds(self):
        source = '''fn main() -> Int32 { let item: Tuple<Int32, Text> = (1, "x") return item[2] }'''
        with self.assertRaises(LanFlowError):
            check_source(source)

    def test_map_literal_and_update_runtime(self):
        source = '''
        fn main() -> Int32 {
            var values: Map<Text, Int32> = Map{"a": 40, "b": 2}
            values["a"] = values["a"] + values["b"]
            return values["a"]
        }
        '''
        self.assertEqual(run_source(source), 42)

    def test_map_key_type_is_checked(self):
        source = '''
        fn main() -> Int32 {
            let values: Map<Text, Int32> = Map{"a": 1}
            return values[0]
        }
        '''
        with self.assertRaises(LanFlowError):
            check_source(source)

    def test_map_safe_query_runtime(self):
        source = '''
        fn main() -> Int32 {
            let values: Map<Text, Int32> = Map{"answer": 42}
            if map_contains(values, "answer") {
                let found: Option<Int32> = map_get(values, "answer")
                return unwrap(found)
            }
            return 0
        }
        '''
        self.assertEqual(run_source(source), 42)

    def test_map_safe_query_key_type_is_checked(self):
        source = '''
        fn main() -> Int32 {
            let values: Map<Text, Int32> = Map{"answer": 42}
            if map_contains(values, 1) { return 1 }
            return 0
        }
        '''
        with self.assertRaises(LanFlowError):
            check_source(source)

    def test_c11_backend_for_scalar_program(self):
        source = "fn main() -> Int32 { let x: Int32 = 40 return x + 2 }"
        generated = emit_c11_source(source)
        self.assertIn("#include <stdint.h>", generated)
        self.assertIn("int32_t main(void);", generated)
        self.assertIn("int32_t main(void)", generated)
        self.assertIn("return (x + 2);", generated)

    def test_c11_backend_emits_forward_declarations(self):
        source = """
        fn main() -> Int32 { return helper(41) }
        fn helper(value: Int32) -> Int32 { return value + 1 }
        """
        generated = emit_c11_source(source)
        self.assertLess(generated.index("int32_t main(void);"), generated.index("int32_t main(void) {"))
        self.assertIn("int32_t helper(int32_t value);", generated)

    def test_ssa_lowering_for_scalar_program(self):
        source = "fn main() -> Int32 { let x: Int32 = 40 return x + 2 }"
        generated = emit_ssa_source(source)
        self.assertIn("fn main", generated)
        self.assertIn("%x = move(40)", generated)
        self.assertIn("ret(%t1)", generated)

    def test_generic_function_inference(self):
        source = """
        fn identity<T>(value: T) -> T { return value }
        fn main() -> Int32 { return identity(42) }
        """
        self.assertEqual(run_source(source), 42)

    def test_generic_interface_constraint(self):
        valid = """
        record Point { x: Int32 }
        interface Tagged { fn tag(self: Point) -> Int32 }
        impl Tagged for Point {
            fn tag(self: Point) -> Int32 { return self.x }
        }
        fn keep<T>(value: T) -> T where T: Tagged { return value }
        fn main() -> Int32 {
            let point: Point = Point { x: 7 }
            return keep(point).x
        }
        """
        self.assertEqual(run_source(valid), 7)
        invalid = valid.replace("return keep(point).x", "return keep(7)")
        with self.assertRaises(LanFlowError):
            check_source(invalid)

    def test_defer_runtime_order(self):
        source = """
        fn main() -> Int32 {
            defer { print(1) }
            print(2)
            return 0
        }
        """
        self.assertEqual(run_source(source), 0)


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

    def test_nonblocking_select_returns_option(self):
        source = """
        fn main() -> Int32 {
            let q: Channel<Int32> = channel(1)
            let value: Option<Int32> = select(q)
            if is_some(value) { return 1 }
            return 0
        }
        """
        self.assertEqual(run_source(source), 0)
        ready = """
        fn main() -> Int32 {
            let q: Channel<Int32> = channel(1)
            let value: Int32 = 9
            send(q, value)
            let selected: Option<Int32> = select(q)
            return unwrap(selected)
        }
        """
        self.assertEqual(run_source(ready), 9)
        multiple = """
        fn main() -> Int32 {
            let first: Channel<Int32> = channel(1)
            let second: Channel<Int32> = channel(1)
            let value: Int32 = 12
            send(second, value)
            let inputs: Array<Channel<Int32>> = [first, second]
            return unwrap(select(inputs))
        }
        """
        self.assertEqual(run_source(multiple), 12)
        fair = """
        fn main() -> Int32 {
            let first: Channel<Int32> = channel(2)
            let second: Channel<Int32> = channel(2)
            let a: Int32 = 1
            let b: Int32 = 2
            send(first, a)
            send(second, b)
            let inputs: Array<Channel<Int32>> = [first, second]
            let first_pick: Option<Int32> = select(inputs)
            let second_pick: Option<Int32> = select(inputs)
            if unwrap(first_pick) == 1 { return unwrap(second_pick) }
            return -1
        }
        """
        self.assertEqual(run_source(fair), 2)

    def test_select_statement_dispatch_and_default(self):
        source = """
        fn main() -> Int32 {
            let first: Channel<Int32> = channel(1)
            let second: Channel<Int32> = channel(1)
            let value: Int32 = 12
            send(second, value)
            var result: Int32 = 0
            select {
                case item = recv(first) => { result = 1 }
                case item2 = recv(second) => { result = item2 }
                default => { result = -1 }
            }
            return result
        }
        """
        self.assertEqual(run_source(source), 12)
        empty = """
        fn main() -> Int32 {
            let q: Channel<Int32> = channel(1)
            select { case item = recv(q) => { return item } default => { return 3 } }
        }
        """
        self.assertEqual(run_source(empty), 3)
        invalid = "fn main() -> Int32 { select { case 1 => { return 0 } } return 1 }"
        with self.assertRaises(LanFlowError):
            check_source(invalid)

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

    def test_enum_match_runtime(self):
        source = """
        enum Status { Ready, Failed }
        fn main() -> Int32 {
            let status: Status = Status.Ready
            match status {
                Status.Ready => { return 1 }
                Status.Failed => { return 0 }
            }
            return 0
        }
        """
        self.assertEqual(run_source(source), 1)

    def test_option_result_and_try_runtime(self):
        source = """
        fn main() -> Int32 {
            let maybe: Option<Int32> = none()
            try {
                return unwrap(maybe)
            } catch message {
                print(message)
                let fallback: Result<Int32, Text> = ok(9)
                return unwrap(fallback)
            }
        }
        """
        self.assertEqual(run_source(source), 9)

    def test_closure_runtime(self):
        source = """
        fn main() -> Int32 {
            let base: Int32 = 40
            let add = fn(x: Int32) -> Int32 { return base + x }
            return add(2)
        }
        """
        self.assertEqual(run_source(source), 42)


if __name__ == "__main__":
    unittest.main()
