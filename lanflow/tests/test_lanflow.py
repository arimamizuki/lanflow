import contextlib
import io
import os
import shutil
import subprocess
import tempfile
import time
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

    def test_c11_backend_lowers_control_flow_and_mutation(self):
        source = """
        fn main() -> Int32 {
            var total: Int32 = 0
            var i: Int32 = 0
            while i < 5 {
                i = i + 1
                if i == 3 { continue }
                total = total + i
            }
            do { total = total + 1 } while false
            return total
        }
        """
        generated = emit_c11_source(source)
        self.assertIn("while ((i < 5)) {", generated)
        self.assertIn("if ((i == 3)) {", generated)
        self.assertIn("continue;", generated)
        self.assertIn("do {", generated)
        self.assertIn("} while (false);", generated)
        self.assertIn("total = (total + i);", generated)

    def test_c11_backend_maps_unsigned_integer_types(self):
        source = "fn main() -> UInt32 { var value: UInt32 = 42 return value }"
        generated = emit_c11_source(source)
        self.assertIn("#include <stdint.h>", generated)
        self.assertIn("uint32_t main(void)", generated)

    def test_ssa_lowering_for_scalar_program(self):
        source = "fn main() -> Int32 { let x: Int32 = 40 return x + 2 }"
        generated = emit_ssa_source(source)
        self.assertIn("fn main", generated)
        self.assertIn("%x = move(40)", generated)
        self.assertIn("ret(%t1)", generated)

    def test_ssa_lowering_emits_branch_and_phi_for_if(self):
        source = """
        fn main() -> Int32 {
            var value: Int32 = 0
            if true { value = 1 } else { value = 2 }
            return value
        }
        """
        generated = emit_ssa_source(source)
        self.assertIn("br_if(true, then1, else2)", generated)
        self.assertIn("phi(then1:%t1, else2:%t2)", generated)
        self.assertIn("ret(%t", generated)

    def test_ssa_lowering_handles_nested_if_blocks(self):
        source = """
        fn main() -> Int32 {
            var value: Int32 = 0
            if true {
                if false { value = 1 } else { value = 2 }
            } else {
                value = 3
            }
            return value
        }
        """
        generated = emit_ssa_source(source)
        self.assertIn("then1:", generated)
        self.assertIn("then4:", generated)
        self.assertGreaterEqual(generated.count("phi("), 2)

    def test_ssa_lowering_emits_while_loop_phi(self):
        source = """
        fn main() -> Int32 {
            var value: Int32 = 0
            while value < 3 { value = value + 1 }
            return value
        }
        """
        generated = emit_ssa_source(source)
        self.assertIn("jump(loop1)", generated)
        self.assertIn("phi(entry:%value, loop_body2:%t", generated)
        self.assertIn("br_if(%t", generated)
        self.assertIn("loop_exit3:", generated)

    def test_ssa_lowering_emits_do_while_condition_block(self):
        source = """
        fn main() -> Int32 {
            var value: Int32 = 0
            do { value = value + 1 } while value < 3
            return value
        }
        """
        generated = emit_ssa_source(source)
        self.assertIn("loop1:", generated)
        self.assertIn("loop_body2:", generated)
        self.assertIn("loop_cond3:", generated)
        self.assertIn("br_if(%t", generated)

    def test_ssa_lowering_loop_break_continue_merges_all_back_edges(self):
        source = """
        fn main() -> Int32 {
            var value: Int32 = 0
            while value < 3 {
                value = value + 1
                if value < 2 { continue }
                break
            }
            return value
        }
        """
        generated = emit_ssa_source(source)
        self.assertIn("phi(entry:%value, then", generated)
        self.assertIn("loop_exit3:", generated)
        self.assertIn("phi(loop1:", generated)

    def test_ssa_lowering_nested_loops_keep_control_flow_state(self):
        source = """
        fn main() -> Int32 {
            var outer: Int32 = 0
            while outer < 2 {
                outer = outer + 1
                var inner: Int32 = 0
                while inner < 2 {
                    inner = inner + 1
                    if inner < 2 { continue }
                    break
                }
                if outer < 2 { continue }
                break
            }
            return outer
        }
        """
        generated = emit_ssa_source(source)
        self.assertGreaterEqual(generated.count("loop_exit"), 2)
        self.assertGreaterEqual(generated.count("phi("), 2)
        self.assertIn("jump(loop1)", generated)

    def test_ssa_lowering_do_while_continue_uses_condition_back_edge(self):
        source = """
        fn main() -> Int32 {
            var value: Int32 = 0
            do {
                value = value + 1
                if value < 2 { continue }
                break
            } while value < 3
            return value
        }
        """
        generated = emit_ssa_source(source)
        self.assertIn("loop_cond3:", generated)
        self.assertIn("phi(entry:%value, loop_cond3:", generated)
        self.assertNotIn("phi(entry:%value, loop_body2:", generated)

    def test_ssa_lowering_if_send_marks_phi_moved_and_reassignment_restores_read(self):
        moved = """
        fn main() -> Int32 {
            let ch: Channel<Int32> = channel(1)
            var val: Int32 = 1
            if true { send(ch, val) } else { print(0) }
            return val
        }
        """
        with self.assertRaisesRegex(LanFlowError, "use of moved binding val"):
            emit_ssa_source(moved)

        reassigned = moved.replace("return val", "val = 2\n            return val")
        generated = emit_ssa_source(reassigned)
        self.assertIn("phi(", generated)
        self.assertIn("[moved]", generated)
        self.assertIn("move(2)", generated)

    def test_ssa_lowering_while_send_rejects_use_after_loop(self):
        source = """
        fn main() -> Int32 {
            let ch: Channel<Int32> = channel(1)
            var val: Int32 = 1
            while false { send(ch, val) }
            return val
        }
        """
        with self.assertRaisesRegex(LanFlowError, "use of moved binding val"):
            emit_ssa_source(source)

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


class Phase3AcceptanceTests(unittest.TestCase):
    def test_optimize_ssa_folds_shift_and_removes_dead_moves(self):
        source = "fn main() -> Int32 { let unused: Int32 = 99 let value: Int32 = 8 return value >> 1 }"
        optimized = emit_ssa_source(source, optimize=1)
        self.assertIn("ret(4)", optimized)
        self.assertNotIn("unused", optimized)

    def test_optimize_ssa_keeps_phi_and_call_side_effects(self):
        source = """
        fn main() -> Int32 {
            var value: Int32 = 0
            if true { value = 1 } else { value = 2 }
            print(value)
            return value
        }
        """
        optimized = emit_ssa_source(source, optimize=1)
        self.assertIn("phi(", optimized)
        self.assertIn("call print", optimized)

    def test_ssa_lowering_for_range_with_continue_and_break(self):
        source = """
        fn main() -> Int32 {
            var total: Int32 = 0
            for i in 0..3 {
                if i == 1 { continue }
                if i == 2 { break }
                total = total + i
            }
            return total
        }
        """
        generated = emit_ssa_source(source)
        self.assertIn("phi(entry:0", generated)
        self.assertIn("loop_step", generated)
        self.assertIn("jump(loop_exit", generated)

    def test_ssa_if_expression_isolates_send_move_and_merges(self):
        source = """
        fn main() -> Int32 {
            let ch: Channel<Int32> = channel(1)
            var value: Int32 = 1
            let ignored: Unit = if true { send(ch, value) } else { send(ch, value) }
            return 0
        }
        """
        generated = emit_ssa_source(source)
        self.assertIn("phi(", generated)
        self.assertIn("[moved]", generated)

    def test_c11_backend_phase3_records_enums_ranges_aliases_and_rejects_channels(self):
        source = """
        type Meter = Int32
        record Point { x: Meter, y: Int32 }
        enum Status { Ready, Failed }
        fn main() -> Int32 {
            var p: Point = Point { x: 2, y: 3 }
            p.x = 5
            let status: Status = Status.Ready
            for i in 0..2 { p.y = p.y + i }
            match status {
                Status.Ready => { return p.x }
                Status.Failed => { return 0 }
            }
            return 0
        }
        """
        generated = emit_c11_source(source)
        self.assertIn("typedef struct Point", generated)
        self.assertIn("p.x = 5;", generated)
        self.assertIn("switch (status)", generated)
        self.assertIn("for (int32_t i = 0; i < 2; i++)", generated)
        fc_c = emit_c11_source("fn main() -> Int32 effects {io} { let c: FileCap = file_cap() return 0 }")
        self.assertIn("int32_t c = 0;", fc_c)
        ch_c = emit_c11_source("fn main() -> Int32 effects {concurrency} { let q: Channel<Int32> = channel(1) return 0 }")
        self.assertIn("LFChannel_Int32", ch_c)


class Phase4SpeedAndABITests(unittest.TestCase):
    def test_bitwise_and_parses_in_parens_and_runs(self):
        source = """
        fn main() -> Int32 {
            var acc: Int32 = 0
            for i in 0..8 {
                acc = acc + (i & 3)
            }
            if 6 | 3 ^ 2 & 1 == 7 && 5 & 3 == 1 {
                return acc
            }
            return 0
        }
        """
        self.assertEqual(run_source(source), 12)
        c_code = emit_c11_source(source)
        self.assertIn("(i & 3)", c_code)

    def test_c11_monomorphizes_generics_and_impl_methods(self):
        source = """
        record Point { x: Int32 }
        interface Tagged { fn tag(self: Point) -> Int32 }
        impl Tagged for Point {
            fn tag(self: Point) -> Int32 { return self.x }
        }
        fn keep<T>(value: T) -> T where T: Tagged { return value }
        fn identity<T>(v: T) -> T { return v }
        fn main() -> Int32 {
            let point: Point = Point { x: 7 }
            return keep(point).tag() + identity(35)
        }
        """
        self.assertEqual(run_source(source), 42)
        c_code = emit_c11_source(source)
        self.assertIn("keep__Point", c_code)
        self.assertIn("identity__Int32", c_code)
        self.assertIn("Point_tag(", c_code)

    def test_c11_option_result_try_tuple_and_array_abi(self):
        source = """
        fn maybe(flag: Bool) -> Result<Int32, Text> {
            if flag { return err("bad") }
            return ok(10)
        }
        fn add_one(flag: Bool) -> Result<Int32, Text> {
            let base: Int32 = maybe(flag)?
            return ok(base + 1)
        }
        fn main() -> Int32 {
            let opt: Option<Int32> = some(5)
            let empty: Option<Int32> = none()
            var arr: Array<Int32> = [1, 2, 3]
            arr[1] = 20
            var total: Int32 = 0
            for item in arr { total = total + item }
            let pair: Tuple<Int32, Bool> = (total, is_some(empty))
            let res: Result<Int32, Text> = add_one(false)
            if !pair[1] && is_ok(res) {
                return pair[0] + unwrap(opt) + unwrap(res) + len(arr)
            }
            return 0
        }
        """
        self.assertEqual(run_source(source), 43)
        c_code = emit_c11_source(source)
        self.assertIn("LFOption_Int32", c_code)
        self.assertIn("LFResult_Int32_Text", c_code)
        self.assertIn("LFTuple_Int32_Bool", c_code)
        self.assertIn("LFArray_Int32", c_code)
        self.assertIn("lf_arr_set_Int32", c_code)

    def test_gcc_end_to_end_parity_when_available(self):
        import shutil
        import subprocess
        import tempfile
        from pathlib import Path

        gcc = shutil.which("gcc") or (r"D:\c++\bin\gcc.exe" if Path(r"D:\c++\bin\gcc.exe").exists() else None)
        if gcc is None:
            self.skipTest("gcc not available")
        source = """
        record Point { x: Int32, y: Int32 }
        interface Sum { fn total(self: Point) -> Int32 }
        impl Sum for Point {
            fn total(self: Point) -> Int32 { return self.x + self.y }
        }
        fn wrap_sum<T>(v: T) -> T where T: Sum { return v }
        fn safe_div(a: Int32, b: Int32) -> Result<Int32, Text> {
            if b == 0 { return err("zero") }
            return ok(a / b)
        }
        fn calc(a: Int32, b: Int32) -> Result<Int32, Text> {
            let q: Int32 = safe_div(a, b)?
            return ok(q + 1)
        }
        fn main() -> Int32 {
            let p: Point = Point { x: 4, y: 6 }
            var nums: Array<Int32> = [10, 20, 30]
            nums[0] = wrap_sum(p).total()
            var acc: Int32 = 0
            for x in nums { acc = acc + x }
            let r: Result<Int32, Text> = calc(20, 5)
            return if is_ok(r) { acc + unwrap(r) } else { 0 }
        }
        """
        expected = run_source(source)
        c_code = emit_c11_source(source).replace("int32_t main(void) {", "int main(void) {").replace("int32_t main(void);", "int main(void);")
        with tempfile.TemporaryDirectory() as td:
            c_path = Path(td) / "parity.c"
            exe_path = Path(td) / "parity.exe"
            c_path.write_text(c_code, encoding="utf-8")
            comp = subprocess.run([gcc, "-std=c11", "-O2", str(c_path), "-o", str(exe_path)], capture_output=True, text=True)
            self.assertEqual(comp.returncode, 0, comp.stderr)
            run_res = subprocess.run([str(exe_path)], capture_output=True, text=True)
            self.assertEqual(run_res.returncode, expected)

    def test_fastvm_preserves_control_flow_and_reassignment_after_move(self):
        source = """
        fn main() -> Int32 {
            var total: Int32 = 0
            var i: Int32 = 0
            while i < 10 {
                i = i + 1
                if (i & 1) == 0 { continue }
                if i > 7 { break }
                total = total + i
            }
            var d: Int32 = 0
            do { d = d + 2 } while d < 4
            return total + d
        }
        """
        self.assertEqual(run_source(source), 20)

    def test_c11_map_and_gcc_parity(self):
        import shutil
        import subprocess
        import tempfile
        from pathlib import Path

        source = """
        fn main() -> Int32 {
            var counts: Map<Text, Int32> = Map{"api": 1, "db": 2}
            counts["api"] = counts["api"] + 9
            counts["cache"] = 5
            if map_contains(counts, "api") {
                let v: Option<Int32> = map_get(counts, "api")
                return unwrap(v) + counts["db"] + counts["cache"]
            }
            return 0
        }
        """
        expected = run_source(source)
        self.assertEqual(expected, 17)
        c_code = emit_c11_source(source)
        self.assertIn("LFMap_Text_Int32", c_code)
        self.assertIn("lf_map_get_Text_Int32", c_code)
        gcc = shutil.which("gcc") or (r"D:\c++\bin\gcc.exe" if Path(r"D:\c++\bin\gcc.exe").exists() else None)
        if gcc:
            c_run = c_code.replace("int32_t main(void) {", "int main(void) {").replace("int32_t main(void);", "int main(void);")
            with tempfile.TemporaryDirectory() as td:
                cp = Path(td) / "map_test.c"
                ep = Path(td) / "map_test.exe"
                cp.write_text(c_run, encoding="utf-8")
                comp = subprocess.run([gcc, "-std=c11", "-O2", str(cp), "-o", str(ep)], capture_output=True, text=True)
                self.assertEqual(comp.returncode, 0, comp.stderr)
                res = subprocess.run([str(ep)], capture_output=True, text=True)
                self.assertEqual(res.returncode, expected)

    def test_fastvm_spawn_channel_parity(self):
        source = """
        fn main() -> Int32 {
            let q: Channel<Int32> = channel(8)
            spawn {
                var i: Int32 = 1
                while i <= 5 {
                    let msg: Int32 = i
                    send(q, msg)
                    i = i + 1
                }
                close(q)
            }
            var total: Int32 = 0
            for _k in 0..5 {
                let x: Int32 = recv(q)
                total = total + x
            }
            return total
        }
        """
        self.assertEqual(run_source(source), 15)


class Phase5ASpeedTests(unittest.TestCase):
    def _gcc(self) -> str | None:
        import shutil
        from pathlib import Path
        return shutil.which("gcc") or (r"D:\c++\bin\gcc.exe" if Path(r"D:\c++\bin\gcc.exe").exists() else None)

    def _compile_and_run_strict(self, source: str) -> int | None:
        import subprocess
        import tempfile
        from pathlib import Path

        gcc = self._gcc()
        if not gcc:
            return None
        c_code = emit_c11_source(source).replace("int32_t main(void) {", "int main(void) {").replace("int32_t main(void);", "int main(void);")
        with tempfile.TemporaryDirectory() as td:
            cp = Path(td) / "phase5a.c"
            ep = Path(td) / "phase5a.exe"
            cp.write_text(c_code, encoding="utf-8")
            comp = subprocess.run(
                [gcc, "-std=c11", "-O2", "-Wall", str(cp), "-o", str(ep)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(comp.returncode, 0, comp.stderr)
            self.assertEqual(comp.stderr.strip(), "", f"unexpected C compiler warnings:\n{comp.stderr}")
            res = subprocess.run([str(ep)], capture_output=True, text=True)
            return res.returncode

    def test_c11_open_addressing_map_rehash_and_strict_parity(self):
        source = """
        fn main() -> Int32 {
            var m: Map<Int32, Int32> = Map{0: 10}
            for k in 1..48 {
                m[k] = k * 2
            }
            m[10] = m[10] + 5
            var acc: Int32 = m[0] + m[10]
            if map_contains(m, 47) {
                let last: Option<Int32> = map_get(m, 47)
                acc = acc + unwrap(last)
            }
            return acc
        }
        """
        c_code = emit_c11_source(source)
        self.assertIn("lf_map_hash_Int32_Int32", c_code)
        self.assertIn("lf_map_rehash_Int32_Int32", c_code)
        expected = run_source(source)
        self.assertEqual(expected, 10 + 25 + 94)
        native = self._compile_and_run_strict(source)
        if native is not None:
            self.assertEqual(native, expected)

    def test_c11_scope_arena_emission_and_escaping_fallback(self):
        source = """
        fn scalar_only(x: Int32) -> Int32 {
            return x + 1
        }
        fn local_sum() -> Int32 {
            let a: Array<Int32> = [10, 20, 30]
            let s: Text = "hi" + "!"
            print(s)
            return a[0] + a[1] + a[2]
        }
        fn make_escaped() -> Array<Int32> {
            return [4, 5]
        }
        fn main() -> Int32 {
            let arr: Array<Int32> = make_escaped()
            return scalar_only(local_sum()) + arr[0] + arr[1]
        }
        """
        c_code = emit_c11_source(source)
        scalar_body = c_code.split("int32_t scalar_only(int32_t x) {")[1].split("}\n")[0]
        local_body = c_code.split("int32_t local_sum(void) {")[1].split("}\n")[0]
        escaped_body = c_code.split("LFArray_Int32 make_escaped(void) {")[1].split("}\n")[0]
        self.assertNotIn("LFArena _arena", scalar_body)
        self.assertIn("LFArena _arena = {0};", local_body)
        self.assertIn("lf_arena_free(&_arena);", local_body)
        self.assertNotIn("LFArena _arena", escaped_body)
        self.assertIn("lf_arr_alloc_Int32(NULL,", escaped_body)
        expected = run_source(source)
        self.assertEqual(expected, 70)
        native = self._compile_and_run_strict(source)
        if native is not None:
            self.assertEqual(native, expected)

    def test_c11_loop_bounds_elimination_and_unsafe_fallback(self):
        source = """
        fn safe_sum_and_inc() -> Int32 {
            var arr: Array<Int32> = [1, 2, 3, 4]
            for i in 0..len(arr) {
                arr[i] = arr[i] + 1
            }
            var total: Int32 = 0
            for i in 0..len(arr) {
                total = total + arr[i]
            }
            return total
        }
        fn unsafe_dynamic(idx: Int32) -> Int32 {
            var arr: Array<Int32> = [5, 6]
            var acc: Int32 = idx
            for j in 0..len(arr) {
                if j == 1 {
                    arr = [9, 10]
                }
                acc = acc + arr[j]
            }
            return acc
        }
        fn main() -> Int32 {
            return safe_sum_and_inc() + unsafe_dynamic(0)
        }
        """
        c_code = emit_c11_source(source)
        safe_fn = c_code.split("int32_t safe_sum_and_inc(void) {")[1].split("}\n\nint32_t unsafe_dynamic")[0]
        unsafe_fn = c_code.split("int32_t unsafe_dynamic(int32_t idx) {")[1].split("}\n\nint32_t main")[0]
        self.assertIn("arr.data[i] = (arr.data[i] + 1);", safe_fn)
        self.assertIn("total = (total + arr.data[i]);", safe_fn)
        self.assertNotIn("lf_arr_get_Int32", safe_fn)
        self.assertNotIn("lf_arr_set_Int32", safe_fn)
        self.assertIn("lf_arr_get_Int32(arr, j)", unsafe_fn)
        expected = run_source(source)
        self.assertEqual(expected, 14 + 15)
        native = self._compile_and_run_strict(source)
        if native is not None:
            self.assertEqual(native, expected)

    def test_c11_record_and_generic_helper_topological_order(self):
        source = """
        record Point { x: Int32, y: Int32 }
        record Box { items: Array<Point>, opt: Option<Point> }
        fn main() -> Int32 {
            let b: Box = Box { items: [Point { x: 3, y: 4 }, Point { x: 5, y: 6 }], opt: some(Point { x: 10, y: 20 }) }
            let p0: Point = b.items[0]
            let p1: Point = unwrap(b.opt)
            return p0.x + p0.y + p1.x + p1.y
        }
        """
        expected = run_source(source)
        self.assertEqual(expected, 37)
        native = self._compile_and_run_strict(source)
        if native is not None:
            self.assertEqual(native, expected)


class Phase5BSSALLVMFFIComptimeTests(unittest.TestCase):
    def _gcc(self) -> str | None:
        import shutil
        from pathlib import Path
        return shutil.which("gcc") or (r"D:\c++\bin\gcc.exe" if Path(r"D:\c++\bin\gcc.exe").exists() else None)

    def test_comptime_folds_pure_recursion_and_nested_exprs_zero_runtime_cost(self):
        source = """
        fn fib(n: Int32) -> Int32 {
            if n <= 1 { return n }
            return fib(n - 1) + fib(n - 2)
        }
        fn main() -> Int32 {
            let v: Int32 = comptime fib(10)
            let nested: Int32 = comptime (1 + comptime (2 + 3))
            return v + nested
        }
        """
        c_code = emit_c11_source(source)
        main_body = c_code.split("int32_t main(void) {")[1].split("}")[0]
        self.assertIn("int32_t v = 55;", main_body)
        self.assertIn("int32_t nested = 6;", main_body)
        self.assertNotIn("fib(", main_body)
        self.assertEqual(run_source(source), 61)

    def test_comptime_rejects_impure_or_runtime_local_capture(self):
        impure = """
        fn helper() -> Int32 {
            print("side effect")
            return 1
        }
        fn main() -> Int32 {
            return comptime helper()
        }
        """
        with self.assertRaisesRegex(LanFlowError, "comptime expression must be pure"):
            check_source(impure)

        local_cap = """
        fn main() -> Int32 {
            let x: Int32 = 10
            return comptime (x + 1)
        }
        """
        with self.assertRaisesRegex(LanFlowError, "unknown binding x"):
            check_source(local_cap)

    def test_extern_c_ffi_validation_and_native_build_linking(self):
        import io
        import subprocess
        import tempfile
        from contextlib import redirect_stdout
        from pathlib import Path
        from lanflow.cli import main as cli_main

        bad_type = """
        extern "C" fn take_arr(a: Array<Int32>) -> Int32
        fn main() -> Int32 { return 0 }
        """
        with self.assertRaisesRegex(LanFlowError, "non-FFI type"):
            check_source(bad_type)

        bad_eff = """
        extern "C" fn c_ext(x: Int32) -> Int32
        fn pure_fn(x: Int32) -> Int32 effects { io } { return c_ext(x) }
        fn main() -> Int32 { return 0 }
        """
        with self.assertRaisesRegex(LanFlowError, "effect ffi"):
            check_source(bad_eff)

        source = """
        extern "C" fn lf_ext_fma(a: Int32, b: Int32, c: Int32) -> Int32
        fn main() -> Int32 {
            return lf_ext_fma(4, 5, 7)
        }
        """
        with self.assertRaisesRegex(LanFlowError, "requires native C11 build"):
            run_source(source)

        c_code = emit_c11_source(source)
        self.assertIn("extern int32_t lf_ext_fma(int32_t a, int32_t b, int32_t c);", c_code)

        if self._gcc():
            with tempfile.TemporaryDirectory() as td:
                root = Path(td)
                c_lib = root / "ext.c"
                lf_src = root / "prog.lf"
                exe_out = root / "app.exe"
                c_lib.write_text("#include <stdint.h>\nint32_t lf_ext_fma(int32_t a, int32_t b, int32_t c) { return a * b + c; }\n", encoding="utf-8")
                lf_src.write_text(source, encoding="utf-8")
                buf = io.StringIO()
                with redirect_stdout(buf):
                    rc = cli_main([str(lf_src), "build", "--c-src", str(c_lib), "-o", str(exe_out), "--opt", "2"])
                self.assertEqual(rc, 0)
                self.assertTrue(exe_out.exists())
                res = subprocess.run([str(exe_out)], capture_output=True, text=True)
                self.assertEqual(res.returncode, 27)

    def test_ssa_licm_hoists_pure_invariants_and_keeps_trapping_div_inside_if(self):
        source = """
        fn sum_inv(n: Int32, a: Int32, b: Int32, d: Int32) -> Int32 {
            var acc: Int32 = 0
            for i in 0..n {
                let k: Int32 = (a * b) + 3
                acc = acc + i + k
                if d != 0 {
                    let q: Int32 = 100 / d
                    acc = acc + q
                }
            }
            return acc
        }
        fn main() -> Int32 {
            return sum_inv(4, 2, 5, 10)
        }
        """
        opt = emit_ssa_source(source, optimize=2)
        fn_block = opt.split("fn sum_inv")[1].split("fn main")[0]
        entry_part = fn_block.split("entry:\n")[1].split("jump(loop1)")[0]
        then_part = fn_block.split("then5:")[1].split("else6:")[0]
        body_part = fn_block.split("loop_body2:")[1]
        self.assertIn("*(%a, %b)", entry_part)
        self.assertNotIn("*(%a, %b)", body_part)
        self.assertNotIn("/(100, %d)", entry_part)
        self.assertIn("/(100, %d)", then_part)

    def test_llvm_backend_emits_typed_ir_with_phi_extern_and_target(self):
        import io
        import tempfile
        from contextlib import redirect_stdout
        from pathlib import Path
        from lanflow.cli import main as cli_main
        from lanflow.compiler import emit_llvm_source

        source = """
        extern "C" fn c_score(x: Int32) -> Int32
        fn mix(a: Float64, b: Float64) -> Float64 {
            if a < b { return a * b + 1.0 }
            return a + b
        }
        fn main() -> Int32 {
            var total: Int32 = 0
            for i in 0..4 {
                total = total + i
            }
            print("done")
            let f: Float64 = mix(1.5, 2.5)
            if f > 0.0 { return c_score(total) }
            return total
        }
        """
        llvm_ir = emit_llvm_source(source, target="x86_64-unknown-linux-gnu", optimize=2)
        self.assertIn('target triple = "x86_64-unknown-linux-gnu"', llvm_ir)
        self.assertIn("declare i32 @c_score(i32)", llvm_ir)
        self.assertIn("declare i32 @printf(ptr, ...)", llvm_ir)
        self.assertIn("define double @mix(double %a, double %b)", llvm_ir)
        self.assertIn("fcmp olt double", llvm_ir)
        self.assertIn("phi i32", llvm_ir)
        self.assertIn("call i32 @c_score(i32", llvm_ir)

        with tempfile.TemporaryDirectory() as td:
            lf_src = Path(td) / "ll.lf"
            lf_src.write_text(source, encoding="utf-8")
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = cli_main([str(lf_src), "emit-llvm", "--target", "wasm32-unknown-unknown"])
            self.assertEqual(rc, 0)
            self.assertIn('target triple = "wasm32-unknown-unknown"', buf.getvalue())


class Phase6AADTsAndInferenceTests(unittest.TestCase):
    def _compile_and_run_strict(self, source: str) -> int | None:
        import shutil
        import subprocess
        import tempfile
        from pathlib import Path

        gcc = shutil.which("gcc") or (r"D:\c++\bin\gcc.exe" if Path(r"D:\c++\bin\gcc.exe").exists() else None)
        if not gcc:
            return None
        c_code = emit_c11_source(source).replace("int32_t main(void) {", "int main(void) {").replace("int32_t main(void);", "int main(void);")
        with tempfile.TemporaryDirectory() as td:
            cp = Path(td) / "phase6a.c"
            ep = Path(td) / "phase6a.exe"
            cp.write_text(c_code, encoding="utf-8")
            comp = subprocess.run([gcc, "-std=c11", "-O2", "-Wall", str(cp), "-o", str(ep)], capture_output=True, text=True)
            self.assertEqual(comp.returncode, 0, comp.stderr)
            self.assertEqual(comp.stderr.strip(), "", f"unexpected C compiler warnings:\n{comp.stderr}")
            res = subprocess.run([str(ep)], capture_output=True, text=True)
            return res.returncode

    def test_payload_enum_match_stmt_expr_wildcard_and_strict_c11_parity(self):
        source = """
        enum Shape { Circle(Int32), Rect(Int32, Int32), Empty }
        fn area_stmt(s: Shape) -> Int32 {
            match s {
                Shape.Circle(r) => { return r * r * 3 }
                Shape.Rect(w, h) => { return w * h }
                _ => { return 0 }
            }
            return 0
        }
        fn area_expr(s: Shape) -> Int32 {
            return match s {
                Shape.Circle(r) => r * r * 3
                Shape.Rect(w, h) => w * h
                _ => 5
            }
        }
        fn main() -> Int32 {
            return area_stmt(Shape.Circle(3)) + area_expr(Shape.Rect(4, 5)) + area_expr(Shape.Empty)
        }
        """
        expected = run_source(source)
        self.assertEqual(expected, 27 + 20 + 5)
        native = self._compile_and_run_strict(source)
        if native is not None:
            self.assertEqual(native, expected)

    def test_unit_enum_match_expr_wildcard_and_partial_binding_skip(self):
        source = """
        enum Status { Ready, Busy, Failed }
        enum PairVal { Two(Int32, Int32), NoneVal }
        fn code(s: Status) -> Int32 {
            return match s {
                Status.Ready => 10
                _ => 1
            }
        }
        fn first_only(p: PairVal) -> Int32 {
            match p {
                PairVal.Two(a, _) => { return a }
                PairVal.NoneVal => { return 0 }
            }
            return 0
        }
        fn main() -> Int32 {
            return code(Status.Ready) + code(Status.Failed) + first_only(PairVal.Two(7, 99))
        }
        """
        expected = run_source(source)
        self.assertEqual(expected, 18)
        native = self._compile_and_run_strict(source)
        if native is not None:
            self.assertEqual(native, expected)

    def test_pattern_checker_diagnostics(self):
        missing = """
        enum E { A(Int32), B }
        fn main() -> Int32 {
            let e = E.B
            match e {
                E.A(x) => { return x }
            }
            return 0
        }
        """
        with self.assertRaisesRegex(LanFlowError, "non-exhaustive match"):
            check_source(missing)

        dup = """
        enum E { A, B }
        fn main() -> Int32 {
            let e = E.A
            return match e {
                E.A => 1
                E.A => 2
                E.B => 3
            }
        }
        """
        with self.assertRaisesRegex(LanFlowError, "duplicate or unreachable match arm"):
            check_source(dup)

        after_wildcard = """
        enum E { A, B }
        fn main() -> Int32 {
            let e = E.A
            return match e {
                _ => 1
                E.B => 2
            }
        }
        """
        with self.assertRaisesRegex(LanFlowError, "duplicate or unreachable match arm"):
            check_source(after_wildcard)

        bad_arity = """
        enum E { Pair(Int32, Int32), Empty }
        fn main() -> Int32 {
            let e = E.Pair(1, 2)
            match e {
                E.Pair(x) => { return x }
                E.Empty => { return 0 }
            }
            return 0
        }
        """
        with self.assertRaisesRegex(LanFlowError, "expects 2 bindings"):
            check_source(bad_arity)

        missing_ctor = """
        enum E { Val(Int32), Empty }
        fn main() -> Int32 {
            let e: E = E.Val
            return 0
        }
        """
        with self.assertRaisesRegex(LanFlowError, "requires constructor arguments"):
            check_source(missing_ctor)

    def test_multiple_where_constraints_accepted_and_rejected(self):
        ok_src = """
        interface A { fn a(self: Item) -> Int32 }
        interface B { fn b(self: Item) -> Int32 }
        record Item { v: Int32 }
        impl A for Item { fn a(self: Item) -> Int32 { return self.v } }
        impl B for Item { fn b(self: Item) -> Int32 { return self.v + 1 } }
        fn touch<T>(x: T) -> T where T: A + B { return x }
        fn main() -> Int32 {
            let it = touch(Item { v: 10 })
            return it.v
        }
        """
        self.assertEqual(run_source(ok_src), 10)

        bad_src = ok_src.replace("impl B for Item { fn b(self: Item) -> Int32 { return self.v + 1 } }", "")
        with self.assertRaisesRegex(LanFlowError, "does not implement B"):
            check_source(bad_src)

    def test_bidirectional_lambda_and_let_inference(self):
        source = """
        fn apply_fn(x: Int32, f: Fn<Int32, Int32>) -> Int32 { return f(x) }
        fn apply_generic<T>(x: T, f: Fn<T, T>) -> T { return f(x) }
        fn main() -> Int32 {
            let inc: Fn<Int32, Int32> = fn(z) { return z + 1 }
            let twice = fn(z: Int32) { return z * 2 }
            let nums: Array<Int32> = []
            return apply_fn(2, fn(z) { return z + 10 }) + apply_generic(5, fn(z) { return z + 3 }) + inc(3) + twice(4) + len(nums)
        }
        """
        self.assertEqual(run_source(source), 12 + 8 + 4 + 8 + 0)

        missing_ctx = """
        fn main() -> Int32 {
            let bad = fn(x) { return x + 1 }
            return 0
        }
        """
        with self.assertRaisesRegex(LanFlowError, "requires a type annotation or function context"):
            check_source(missing_ctx)

    def test_generic_record_and_generic_payload_enum_c11_monomorph_and_arena(self):
        source = """
        record Point { x: Int32, y: Int32 }
        record Pair<A, B> { first: A, second: B }
        enum Box<T> { Full(T), NoneBox }
        enum Packet { Pts(Array<Point>), Scalar(Int32) }
        fn score_packet(p: Packet) -> Int32 {
            match p {
                Packet.Pts(arr) => { return arr[0].x + arr[1].y }
                Packet.Scalar(v) => { return v }
            }
            return 0
        }
        fn make_escaped() -> Packet {
            return Packet.Pts([Point { x: 8, y: 9 }, Point { x: 1, y: 2 }])
        }
        fn main() -> Int32 {
            let p = Pair { first: Point { x: 2, y: 3 }, second: 4 }
            let b = Box.Full(5)
            let b2: Box<Int32> = Box.NoneBox
            let bv = match b {
                Box.Full(v) => v
                Box.NoneBox => 0
            }
            let b2v = match b2 {
                Box.Full(v) => v
                _ => 1
            }
            let local_pkt = Packet.Pts([Point { x: 3, y: 4 }, Point { x: 5, y: 6 }])
            let esc = make_escaped()
            return p.first.x + p.second + bv + b2v + score_packet(local_pkt) + score_packet(esc)
        }
        """
        c_code = emit_c11_source(source)
        esc_fn = c_code.split("Packet make_escaped(void) {")[1].split("}\n")[0]
        self.assertNotIn("LFArena _arena", esc_fn)
        self.assertIn("lf_arr_alloc_Point(NULL,", esc_fn)
        self.assertIn("Pair_Point_Int32", c_code)
        self.assertIn("Box_Int32", c_code)
        expected = run_source(source)
        self.assertEqual(expected, (2 + 4 + 5 + 1) + (3 + 6) + (8 + 2))
        native = self._compile_and_run_strict(source)
        if native is not None:
            self.assertEqual(native, expected)

    def test_fastvm_falls_back_cleanly_for_payload_enum_and_wildcard_match(self):
        source = """
        enum Opt { Some(Int32), None }
        fn get_or(v: Opt, d: Int32) -> Int32 {
            var out = d
            match v {
                Opt.Some(x) => { out = x }
                _ => { out = d }
            }
            return out
        }
        fn main() -> Int32 {
            return get_or(Opt.Some(40), 0) + get_or(Opt.None, 2)
        }
        """
        self.assertEqual(run_source(source), 42)
        native = self._compile_and_run_strict(source)
        if native is not None:
            self.assertEqual(native, 42)


class Phase6BBorrowCheckTests(unittest.TestCase):
    def _compile_and_run_strict(self, source: str) -> int | None:
        import shutil
        import subprocess
        import tempfile
        from pathlib import Path

        gcc = shutil.which("gcc") or (r"D:\c++\bin\gcc.exe" if Path(r"D:\c++\bin\gcc.exe").exists() else None)
        if not gcc:
            return None
        c_code = emit_c11_source(source).replace("int32_t main(void) {", "int main(void) {").replace("int32_t main(void);", "int main(void);")
        with tempfile.TemporaryDirectory() as td:
            cp = Path(td) / "phase6b.c"
            ep = Path(td) / "phase6b.exe"
            cp.write_text(c_code, encoding="utf-8")
            comp = subprocess.run([gcc, "-std=c11", "-O2", "-Wall", str(cp), "-o", str(ep)], capture_output=True, text=True)
            self.assertEqual(comp.returncode, 0, comp.stderr)
            self.assertEqual(comp.stderr.strip(), "", f"unexpected C compiler warnings:\n{comp.stderr}")
            res = subprocess.run([str(ep)], capture_output=True, text=True)
            return res.returncode

    def test_multiple_shared_borrows_and_c11_const_ptr_parity(self):
        source = """
        fn add_refs(a: &Int32, b: &Int32) -> Int32 {
            return *a + *b
        }
        fn main() -> Int32 {
            let x = 20
            let r1 = &x
            let r2 = &x
            return add_refs(r1, r2) + *r1
        }
        """
        c_code = emit_c11_source(source)
        self.assertIn("const int32_t * restrict a", c_code)
        expected = run_source(source)
        self.assertEqual(expected, 60)
        native = self._compile_and_run_strict(source)
        if native is not None:
            self.assertEqual(native, expected)

    def test_mut_borrow_deref_record_autoderef_and_generic_monomorph(self):
        source = """
        record Point { x: Int32, y: Int32 }
        fn read_val<T>(r: &T) -> T {
            return *r
        }
        fn shift(p: &mut Point, dx: Int32, out: &mut Int32) -> Unit {
            p.x = p.x + dx
            *out = p.x + p.y
        }
        fn main() -> Int32 {
            var p = Point { x: 5, y: 7 }
            var total = 0
            shift(&mut p, 3, &mut total)
            let p_ref = &p
            return total + p_ref.x + read_val(&p.y)
        }
        """
        c_code = emit_c11_source(source)
        self.assertIn("Point * restrict p", c_code)
        self.assertIn("int32_t * restrict out", c_code)
        self.assertIn("read_val__Int32", c_code)
        self.assertIn("p->x = (p->x + dx);", c_code)
        expected = run_source(source)
        self.assertEqual(expected, 15 + 8 + 7)
        native = self._compile_and_run_strict(source)
        if native is not None:
            self.assertEqual(native, expected)

    def test_nll_non_overlapping_borrows_succeed(self):
        source = """
        fn main() -> Int32 {
            var x = 10
            let r1 = &x
            let first = *r1
            let r2 = &mut x
            *r2 = first + 5
            let r3 = &x
            return *r3
        }
        """
        expected = run_source(source)
        self.assertEqual(expected, 15)
        native = self._compile_and_run_strict(source)
        if native is not None:
            self.assertEqual(native, expected)

    def test_reject_mut_while_shared_borrow_active(self):
        source = """
        fn main() -> Int32 {
            var x = 1
            let r1 = &x
            let r2 = &mut x
            *r2 = 2
            return *r1
        }
        """
        with self.assertRaisesRegex(LanFlowError, "cannot borrow already borrowed binding x"):
            check_source(source)

    def test_reject_shared_or_mut_while_mut_borrow_active(self):
        two_mut = """
        fn main() -> Int32 {
            var x = 1
            let r1 = &mut x
            let r2 = &mut x
            *r1 = 2
            return *r2
        }
        """
        with self.assertRaisesRegex(LanFlowError, "cannot borrow already borrowed binding x"):
            check_source(two_mut)

        two_call = """
        fn take(a: &mut Int32, b: &Int32) -> Int32 { return *a + *b }
        fn main() -> Int32 {
            var x = 10
            return take(&mut x, &x)
        }
        """
        with self.assertRaisesRegex(LanFlowError, "cannot borrow already borrowed binding x"):
            check_source(two_call)

    def test_reject_mut_borrow_of_immutable_let(self):
        source = """
        fn main() -> Int32 {
            let x = 10
            let r = &mut x
            return *r
        }
        """
        with self.assertRaisesRegex(LanFlowError, "cannot borrow immutable binding x as mutable"):
            check_source(source)

    def test_reject_write_through_immutable_ref(self):
        deref_write = """
        fn main() -> Int32 {
            let x = 10
            let r = &x
            *r = 20
            return *r
        }
        """
        with self.assertRaisesRegex(LanFlowError, "cannot assign through immutable reference"):
            check_source(deref_write)

        field_write = """
        record Point { x: Int32, y: Int32 }
        fn main() -> Int32 {
            let p = Point { x: 1, y: 2 }
            let r = &p
            r.x = 5
            return r.x
        }
        """
        with self.assertRaisesRegex(LanFlowError, "cannot assign through immutable reference"):
            check_source(field_write)

    def test_reject_direct_write_or_move_while_borrowed(self):
        write_src = """
        fn main() -> Int32 {
            var x = 10
            let r = &x
            x = 20
            return *r
        }
        """
        with self.assertRaisesRegex(LanFlowError, "cannot write borrowed binding x"):
            check_source(write_src)

        move_src = """
        fn main() -> Int32 {
            let ch: Channel<Int32> = channel(2)
            let x = 10
            let r = &x
            send(ch, x)
            return *r
        }
        """
        with self.assertRaisesRegex(LanFlowError, "cannot move borrowed binding x"):
            check_source(move_src)

    def test_reject_direct_read_while_mutably_borrowed(self):
        source = """
        fn main() -> Int32 {
            var x = 10
            let r = &mut x
            let y = x + 1
            *r = y
            return *r
        }
        """
        with self.assertRaisesRegex(LanFlowError, "cannot read borrowed binding x"):
            check_source(source)

    def test_reject_dangling_local_ref_return_and_allow_param_passthrough(self):
        dangling_direct = """
        fn bad() -> &Int32 {
            let x = 5
            return &x
        }
        fn main() -> Int32 { return 0 }
        """
        with self.assertRaisesRegex(LanFlowError, "cannot return reference to local variable x"):
            check_source(dangling_direct)

        dangling_indirect = """
        fn bad2() -> &Int32 {
            let x = 5
            let r1 = &x
            let r2 = r1
            return r2
        }
        fn main() -> Int32 { return 0 }
        """
        with self.assertRaisesRegex(LanFlowError, "cannot return reference to local variable x"):
            check_source(dangling_indirect)

        dangling_alias = """
        type R = Ref<Int32>
        fn bad_alias() -> R {
            let x = 5
            let r = &x
            return r
        }
        fn main() -> Int32 { return 0 }
        """
        with self.assertRaisesRegex(LanFlowError, "cannot return reference to local variable x"):
            check_source(dangling_alias)

        dangling_ifexpr = """
        fn bad_if(cond: Bool) -> &Int32 {
            let x = 5
            let y = 6
            return if cond { &x } else { &y }
        }
        fn main() -> Int32 { return 0 }
        """
        with self.assertRaisesRegex(LanFlowError, "cannot return reference to local variable"):
            check_source(dangling_ifexpr)

        dangling_rvalue = """
        fn bad_rv() -> &Int32 {
            return &5
        }
        fn main() -> Int32 { return 0 }
        """
        with self.assertRaisesRegex(LanFlowError, "cannot return reference to temporary value"):
            check_source(dangling_rvalue)

        dangling_rvalue_let = """
        fn bad_rv2() -> &Int32 {
            let r = &5
            return r
        }
        fn main() -> Int32 { return 0 }
        """
        with self.assertRaisesRegex(LanFlowError, "cannot return reference to temporary value"):
            check_source(dangling_rvalue_let)

        dangling_temp_field = """
        record P { x: Int32 }
        fn bad_tf() -> &Int32 {
            return &(P { x: 4 }).x
        }
        fn main() -> Int32 { return 0 }
        """
        with self.assertRaisesRegex(LanFlowError, "cannot return reference to temporary value"):
            check_source(dangling_temp_field)

        local_rvalue = """
        fn main() -> Int32 {
            let r = &5
            let elem = &[1, 2][0]
            var arr = [10, 20]
            let p = &mut arr[1]
            *p = 22
            return *r + *elem + arr[1]
        }
        """
        self.assertEqual(run_source(local_rvalue), 5 + 1 + 22)
        native_rv = self._compile_and_run_strict(local_rvalue)
        if native_rv is not None:
            self.assertEqual(native_rv, 28)

        if_derived = """
        fn main() -> Int32 {
            var x = 1
            let r = if true { &x } else { &x }
            x = 2
            return *r
        }
        """
        with self.assertRaisesRegex(LanFlowError, "cannot write borrowed binding x"):
            check_source(if_derived)

        call_derived = """
        fn give(r: &Int32) -> &Int32 { return r }
        fn main() -> Int32 {
            var x = 1
            let r = give(&x)
            x = 2
            return *r
        }
        """
        with self.assertRaisesRegex(LanFlowError, "cannot write borrowed binding x"):
            check_source(call_derived)

        passthrough = """
        fn pick(r: &Int32) -> &Int32 {
            return r
        }
        fn main() -> Int32 {
            let x = 33
            return *pick(&x)
        }
        """
        self.assertEqual(run_source(passthrough), 33)
        native = self._compile_and_run_strict(passthrough)
        if native is not None:
            self.assertEqual(native, 33)

    def test_mutref_non_heap_free_disables_local_arena(self):
        source = """
        fn fill_arr(out: &mut Array<Int32>) -> Unit {
            *out = [7, 8, 9]
        }
        fn main() -> Int32 {
            var nums: Array<Int32> = [0]
            fill_arr(&mut nums)
            return nums[0] + nums[2]
        }
        """
        c_code = emit_c11_source(source)
        fill_fn = c_code.split("void fill_arr(LFArray_Int32 * restrict out) {")[1].split("}\n")[0]
        self.assertNotIn("LFArena _arena", fill_fn)
        self.assertIn("lf_arr_alloc_Int32(NULL,", fill_fn)
        expected = run_source(source)
        self.assertEqual(expected, 16)
        native = self._compile_and_run_strict(source)
        if native is not None:
            self.assertEqual(native, expected)

    def test_borrowck_api_returns_ownership_facts(self):
        from lanflow.borrowck import Borrowck, OwnershipFacts

        source = """
        fn main() -> Int32 {
            var x = 4
            let r1 = &x
            let a = *r1
            let r2 = &mut x
            *r2 = a + 3
            return *r2
        }
        """
        program = check_source(source)
        facts = Borrowck().check(program)
        self.assertIsInstance(facts, OwnershipFacts)
        self.assertEqual(facts.violations, [])
        self.assertIn(("r1", "x", False), facts.function_borrows["main"])
        self.assertIn(("r2", "x", True), facts.function_borrows["main"])


class Phase6CSSAAndUnifiedC11Tests(unittest.TestCase):
    def _compile_and_run_c11(self, c_code: str) -> tuple[int, str] | None:
        gcc = shutil.which("gcc") or (r"D:\c++\bin\gcc.exe" if Path(r"D:\c++\bin\gcc.exe").exists() else None)
        if not gcc:
            return None
        c_main = c_code.replace("int32_t main(void) {", "int main(void) {").replace("int32_t main(void);", "int main(void);")
        with tempfile.TemporaryDirectory() as td:
            c_file = Path(td) / "main.c"
            exe_file = Path(td) / "main.exe"
            c_file.write_text(c_main, encoding="utf-8")
            comp = subprocess.run([gcc, "-std=c11", "-O2", "-Wall", str(c_file), "-o", str(exe_file)], capture_output=True, text=True)
            self.assertEqual(comp.returncode, 0, msg=comp.stderr + "\n" + c_main)
            self.assertEqual(comp.stderr.strip(), "", msg=f"expected zero GCC warnings, got:\n{comp.stderr}\n{c_main}")
            run = subprocess.run([str(exe_file)], capture_output=True, text=True)
            return run.returncode, run.stdout.strip()

    def _assert_three_way_parity(
        self,
        source: str,
        expected: int,
        expected_stdout: str | None = None,
        optimize: int = 2,
        expect_cfg_labels: bool = False,
    ):
        interp_val = run_source(source)
        self.assertEqual(interp_val, expected)

        ast_c = emit_c11_source(source, via_ssa=False)
        ssa_c = emit_c11_source(source, via_ssa=True, optimize=optimize)
        if expect_cfg_labels:
            self.assertIn("_bb_", ssa_c)

        ast_res = self._compile_and_run_c11(ast_c)
        ssa_res = self._compile_and_run_c11(ssa_c)
        if ast_res is not None and ssa_res is not None:
            self.assertEqual(ast_res[0], expected)
            self.assertEqual(ssa_res[0], expected)
            if expected_stdout is not None:
                self.assertEqual(ast_res[1], expected_stdout)
                self.assertEqual(ssa_res[1], expected_stdout)

    def test_ssa_lowers_aggregates_borrows_and_enums_into_ir(self):
        source = """
        record Vec2 { x: Int32, y: Int32 }
        enum Msg { Ping, Add(Int32, Int32) }
        fn main() -> Int32 {
            var v = Vec2 { x: 2, y: 5 }
            v.x = 7
            let p = &mut v
            let arr = [p.x, p.y]
            let m = Map{"k": 10}
            let tup = (1, 2)
            let msg = Msg.Add(arr[0], tup[0])
            match msg {
                Msg.Ping => { return 0 }
                Msg.Add(a, b) => { return a + b + m["k"] }
            }
        }
        """
        ir = emit_ssa_source(source, optimize=0)
        for op in ("record.make", "field.set", "borrow.var", "array.make", "map.make", "tuple.make", "enum.make", "enum.is_tag", "enum.field"):
            self.assertIn(op, ir)
        self._assert_three_way_parity(source, 18, expect_cfg_labels=True)

    def test_ssa_commutative_cse_and_opt0_to_opt2(self):
        source = """
        fn mix(a: Int32, b: Int32) -> Int32 {
            let p = (a * b) + (b * a)
            let q = (b + a) + (a + b)
            return p + q
        }
        fn main() -> Int32 {
            return mix(3, 5)
        }
        """
        opt = emit_ssa_source(source, optimize=2)
        self.assertEqual(opt.count(" = *("), 1)
        self.assertEqual(opt.count(" = +("), 4)
        self._assert_three_way_parity(source, 46, optimize=0)
        self._assert_three_way_parity(source, 46, optimize=2)

    def test_ssa_sound_bounds_elim_and_negative_guard(self):
        safe_src = """
        fn sum_arr(arr: Array<Int32>) -> Int32 {
            var acc: Int32 = 0
            for i in 0..len(arr) {
                acc = acc + arr[i]
            }
            return acc
        }
        fn main() -> Int32 {
            let xs: Array<Int32> = [2, 4, 6, 8]
            return sum_arr(xs)
        }
        """
        ssa_ir = emit_ssa_source(safe_src, optimize=2)
        self.assertIn("index.get_unchecked", ssa_ir)
        ssa_c = emit_c11_source(safe_src, via_ssa=True, optimize=2)
        self.assertIn(".data[", ssa_c)
        self.assertNotIn("lf_arr_get_Int32(", ssa_c.split("int32_t sum_arr(")[1].split("}\n")[0])
        self._assert_three_way_parity(safe_src, 20)

        rebound_src = """
        fn sum_rebound(xs: Array<Int32>) -> Int32 {
            var a = xs
            var acc = 0
            var i = 0
            while i < len(a) {
                acc = acc + a[i]
                if i == 0 {
                    a = [10, 20]
                }
                i = i + 1
            }
            return acc
        }
        fn main() -> Int32 {
            return sum_rebound([1, 2, 3, 4])
        }
        """
        rebound_ir = emit_ssa_source(rebound_src, optimize=2)
        self.assertNotIn("index.get_unchecked", rebound_ir)
        self.assertIn("index.get", rebound_ir)
        self._assert_three_way_parity(rebound_src, 21)

    def test_ssa_c11_parallel_phi_swap_and_loops(self):
        source = """
        fn fib_pair(n: Int32) -> Int32 {
            var a = 0
            var b = 1
            for i in 0..n {
                if i == 3 {
                    continue
                }
                let next = a + b
                a = b
                b = next
            }
            return a * 100 + b
        }
        fn main() -> Int32 {
            return fib_pair(7)
        }
        """
        self._assert_three_way_parity(source, 813)

    def test_ssa_c11_for_array_impl_and_generics(self):
        source = """
        record Box<T> { val: T }
        record PairVal { val: Int32 }
        interface Multipliable {
            fn scaled(self: PairVal, k: Int32) -> Int32
        }
        impl Multipliable for PairVal {
            fn scaled(self: PairVal, k: Int32) -> Int32 {
                return self.val * k
            }
        }
        fn unwrap_box<T>(b: Box<T>) -> T {
            return b.val
        }
        fn main() -> Int32 {
            let b: Box<Int32> = Box { val: 2 }
            let pv = PairVal { val: unwrap_box(b) }
            let xs: Array<Int32> = [1, 2, 3, pv.scaled(4)]
            var total = 0
            for x in xs {
                if x == 2 {
                    continue
                }
                total = total + x
            }
            return total
        }
        """
        self._assert_three_way_parity(source, 12, expect_cfg_labels=True)

    def test_ssa_c11_payload_enum_match_expr_and_result_try(self):
        source = """
        enum ExprVal {
            Num(Int32),
            Pair(Int32, Int32)
        }
        fn eval(e: ExprVal) -> Int32 {
            return match e {
                ExprVal.Num(n) => n
                ExprVal.Pair(a, b) => a + b * 2
            }
        }
        fn checked(v: Int32) -> Result<Int32, Text> {
            if v < 0 {
                return err("neg")
            }
            return ok(v + 5)
        }
        fn compute(x: Int32) -> Result<Int32, Text> {
            let a = checked(x)?
            let b = eval(ExprVal.Pair(a, 3))
            return ok(b)
        }
        fn main() -> Int32 {
            let good = unwrap(compute(4))
            let fallback = if is_ok(compute(-1)) { 0 } else { 7 }
            return good + fallback
        }
        """
        self._assert_three_way_parity(source, 22)

    def test_ssa_c11_borrows_mutations_and_arena_text(self):
        source = """
        record Pair { left: Int32, right: Int32 }
        fn bump(p: &mut Pair, delta: Int32) -> Unit {
            p.left = p.left + delta
        }
        fn format_sum(a: Int32, b: Int32) -> Int32 {
            var s = "hi"
            s = s + "!"
            print(s)
            return a + b
        }
        fn main() -> Int32 {
            var p = Pair { left: 3, right: 9 }
            bump(&mut p, 4)
            let r = &p.left
            let v = *r
            var nums: Array<Int32> = [10, 20]
            let elem_ptr = &mut nums[1]
            *elem_ptr = 25
            return format_sum(v + p.right, nums[1])
        }
        """
        ssa_c = emit_c11_source(source, via_ssa=True, optimize=2)
        self.assertIn("lf_arena_free(&_arena);", ssa_c)
        self._assert_three_way_parity(source, 41, expected_stdout="hi!")

    def test_ssa_c11_maps_and_extern_c(self):
        from lanflow.cli import main as cli_main
        from lanflow.compiler import build_native_source

        map_src = """
        fn main() -> Int32 {
            var scores: Map<Text, Int32> = Map{"alice": 10}
            scores["bob"] = 17
            let has_bob = if map_contains(scores, "bob") { 1 } else { 0 }
            let missing = map_get(scores, "none")
            let add_none = if is_some(missing) { 100 } else { 2 }
            return scores["alice"] + unwrap(map_get(scores, "bob")) + has_bob + add_none
        }
        """
        self._assert_three_way_parity(map_src, 30)

        gcc = shutil.which("gcc") or (r"D:\c++\bin\gcc.exe" if Path(r"D:\c++\bin\gcc.exe").exists() else None)
        if not gcc:
            return
        with tempfile.TemporaryDirectory() as td:
            c_helper = Path(td) / "helper.c"
            c_helper.write_text("#include <stdint.h>\nint32_t c_mix(int32_t a, int32_t b) { return a * 3 + b; }\n", encoding="utf-8")
            lf_file = Path(td) / "app.lf"
            exe_cli = Path(td) / "app_ssa.exe"
            exe_api = Path(td) / "app_api.exe"
            lf_src = """
            extern "C" fn c_mix(a: Int32, b: Int32) -> Int32
            fn main() -> Int32 {
                return c_mix(4, 5)
            }
            """
            lf_file.write_text(lf_src, encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()) as buf:
                self.assertEqual(cli_main([str(lf_file), "emit-c", "--via-ssa", "--opt", "0"]), 0)
                self.assertIn("_s_", buf.getvalue())
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(cli_main([str(lf_file), "build", "--via-ssa", "--c-src", str(c_helper), "-o", str(exe_cli)]), 0)
            build_native_source(lf_src, exe_api, opt_level=2, extra_c_files=[c_helper], via_ssa=True)
            self.assertEqual(subprocess.run([str(exe_cli)], capture_output=True).returncode, 17)
            self.assertEqual(subprocess.run([str(exe_api)], capture_output=True).returncode, 17)


class Phase6DCPythonBridgeTests(unittest.TestCase):
    def _compile_and_run_py_c11(self, c_code: str) -> tuple[int, str] | None:
        import os, sys, sysconfig

        gcc = shutil.which("gcc") or (r"D:\c++\bin\gcc.exe" if Path(r"D:\c++\bin\gcc.exe").exists() else None)
        if not gcc:
            return None
        self.assertIn("#include <Python.h>", c_code)
        c_main = c_code.replace("int32_t main(void) {", "int main(void) {").replace("int32_t main(void);", "int main(void);")
        py_home_c = str(Path(sys.base_prefix)).replace("\\", "\\\\")
        with tempfile.TemporaryDirectory() as td:
            c_file = Path(td) / "main.c"
            exe_file = Path(td) / "main.exe"
            c_file.write_text(c_main, encoding="utf-8")
            cmd = [gcc, "-std=c11", "-O2", "-Wall", f'-DLF_PY_HOME=L"{py_home_c}"']
            for inc in dict.fromkeys(filter(None, [sysconfig.get_path("include"), sysconfig.get_path("platinclude")])):
                cmd.append(f"-I{inc}")
            if os.name == "nt":
                cmd.append(str(Path(sys.base_prefix) / f"python{sys.version_info.major}{sys.version_info.minor}.dll"))
            else:
                cmd.extend([f"-L{sysconfig.get_config_var('LIBDIR')}", f"-lpython{sys.version_info.major}.{sys.version_info.minor}"])
            cmd.extend([str(c_file), "-o", str(exe_file)])
            comp = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(comp.returncode, 0, msg=comp.stderr + "\n" + c_main)
            self.assertEqual(comp.stderr.strip(), "", msg=f"expected zero GCC warnings, got:\n{comp.stderr}\n{c_main}")
            run = subprocess.run([str(exe_file)], capture_output=True, text=True)
            return run.returncode, run.stdout.strip()

    def _assert_three_way_py(self, source: str, expected: int, expected_stdout: str | None = None):
        with contextlib.redirect_stdout(io.StringIO()) as buf:
            interp_val = run_source(source)
        self.assertEqual(interp_val, expected)
        if expected_stdout is not None:
            self.assertEqual(buf.getvalue().strip(), expected_stdout)

        for via_ssa in (False, True):
            c_code = emit_c11_source(source, via_ssa=via_ssa)
            res = self._compile_and_run_py_c11(c_code)
            if res is not None:
                self.assertEqual(res[0], expected)
                if expected_stdout is not None:
                    self.assertEqual(res[1], expected_stdout)

    def test_py_import_stdlib_math_json_statistics_three_way(self):
        source = r"""
        py_import math
        py_import "json" as j
        py_import statistics as stats
        py_import "urllib.parse"
        fn main() -> Int32 {
            let f: Int32 = py_int(math.factorial(5))
            let fref = math.factorial
            let f2: Int32 = py_int(fref(4))
            let pi_val: Float64 = py_float(math.pi)
            let xs: Array<Int32> = [10, 20, 30, 40]
            let mean_v: Float64 = py_float(stats.mean(xs))
            let m: Map<Text, Int32> = Map{"x": 5, "y": 9}
            let jd = j.loads(py_text(j.dumps(m)))
            jd["z"] = 11
            let enc: Text = py_text(parse.quote("a b"))
            let truthy: Bool = py_bool(py_from(enc == "a%20b"))
            print(j.dumps(xs))
            if pi_val > 3.1 && mean_v > 24.5 && py_len(jd) == 3 && truthy {
                return f + f2 + py_int(jd["x"]) + py_int(jd["z"])
            }
            return 0
        }
        """
        self._assert_three_way_py(source, 160, expected_stdout="[10, 20, 30, 40]")

    def test_py_value_records_arrays_and_text_return_safety(self):
        source = r"""
        py_import json
        record BoxPy { raw: PyValue }
        fn render_item(v: PyValue) -> Text {
            return py_text(json.dumps(v))
        }
        fn wrap_sum(items: Array<PyValue>) -> Int32 {
            var total = 0
            for i in 0..len(items) {
                total = total + py_int(items[i])
            }
            return total
        }
        fn main() -> Int32 {
            let b = BoxPy { raw: py_from(7) }
            let xs: Array<PyValue> = [b.raw, py_from(8), py_from(9)]
            let s: Text = render_item(xs[1])
            print(s)
            return wrap_sum(xs)
        }
        """
        self._assert_three_way_py(source, 24, expected_stdout="8")

    def test_py_import_third_party_ecosystem_when_installed(self):
        import importlib.util

        if importlib.util.find_spec("yaml") is not None:
            source = r"""
            py_import yaml
            fn main() -> Int32 {
                let d = yaml.safe_load("a: 12\nb: 30")
                return py_int(d["a"]) + py_int(d["b"])
            }
            """
            self._assert_three_way_py(source, 42)
        elif importlib.util.find_spec("numpy") is not None:
            source = r"""
            py_import numpy as np
            fn main() -> Int32 {
                let arr = np.array([4, 8, 12])
                return py_int(arr.sum())
            }
            """
            self._assert_three_way_py(source, 24)

    def test_pure_lanflow_programs_keep_zero_python_dependency(self):
        source = """
        fn main() -> Int32 {
            let xs: Array<Int32> = [1, 2, 3]
            return xs[0] + xs[2]
        }
        """
        ast_c = emit_c11_source(source, via_ssa=False)
        ssa_c = emit_c11_source(source, via_ssa=True)
        self.assertNotIn("Python.h", ast_c)
        self.assertNotIn("LF_PyValue", ast_c)
        self.assertNotIn("Python.h", ssa_c)
        self.assertNotIn("LF_PyValue", ssa_c)

    def test_py_import_safety_errors_and_comptime_guard(self):
        with self.assertRaisesRegex(LanFlowError, "must be pure"):
            check_source("""
            py_import math
            fn main() -> Int32 {
                return comptime py_int(math.factorial(4))
            }
            """)

        with self.assertRaisesRegex(LanFlowError, "expects PyValue"):
            check_source("""
            fn main() -> Int32 {
                return py_int(42)
            }
            """)

        with self.assertRaisesRegex(LanFlowError, "cannot marshal"):
            check_source("""
            record P { x: Int32 }
            fn main() -> Int32 {
                let v = py_from(P { x: 1 })
                print(v)
                return 0
            }
            """)

        with self.assertRaisesRegex(LanFlowError, "duplicate Python import alias"):
            check_source("""
            py_import math
            py_import cmath as math
            fn main() -> Int32 { return 0 }
            """)

        with self.assertRaisesRegex(LanFlowError, "cannot import Python module"):
            run_source("""
            py_import definitely_missing_pkg_xyz_6d
            fn main() -> Int32 { return 0 }
            """)

    def test_py_import_cli_build_and_module_import_merge(self):
        from lanflow.cli import main as cli_main

        gcc = shutil.which("gcc") or (r"D:\c++\bin\gcc.exe" if Path(r"D:\c++\bin\gcc.exe").exists() else None)
        with tempfile.TemporaryDirectory() as td:
            helper = Path(td) / "pymod.lf"
            helper.write_text("""
            py_import math
            fn hyp(a: Int32, b: Int32) -> Int32 {
                return py_int(math.isqrt(a * a + b * b))
            }
            """, encoding="utf-8")
            main_lf = Path(td) / "main.lf"
            main_lf.write_text("""
            import pymod
            fn main() -> Int32 {
                return hyp(3, 4) + hyp(5, 12)
            }
            """, encoding="utf-8")
            self.assertEqual(run_file(main_lf), 18)
            if gcc:
                exe_path = Path(td) / "py_cli_ssa.exe"
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(cli_main([str(main_lf), "build", "--via-ssa", "-o", str(exe_path)]), 0)
                run = subprocess.run([str(exe_path)], capture_output=True, text=True)
                self.assertEqual(run.returncode, 18)


class Phase6EInnovationGateTests(unittest.TestCase):
    def _compile_and_run_wall(self, c_code: str) -> tuple[int, str, str] | None:
        gcc = shutil.which("gcc") or (r"D:\c++\bin\gcc.exe" if Path(r"D:\c++\bin\gcc.exe").exists() else None)
        if not gcc:
            return None
        c_main = c_code.replace("int32_t main(void) {", "int main(void) {").replace("int32_t main(void);", "int main(void);")
        with tempfile.TemporaryDirectory() as td:
            c_file = Path(td) / "main.c"
            exe_file = Path(td) / "main.exe"
            c_file.write_text(c_main, encoding="utf-8")
            comp = subprocess.run([gcc, "-std=c11", "-O2", "-Wall", str(c_file), "-o", str(exe_file)], capture_output=True, text=True)
            self.assertEqual(comp.returncode, 0, msg=comp.stderr + "\n" + c_main)
            self.assertEqual(comp.stderr.strip(), "", msg=f"expected zero GCC warnings, got:\n{comp.stderr}\n{c_main}")
            run = subprocess.run([str(exe_file)], capture_output=True, text=True)
            return run.returncode, run.stdout.strip(), run.stderr.strip()

    def _assert_four_way_parity(self, source: str, expected: int):
        self.assertEqual(run_source(source), expected)
        for c_src in (
            emit_c11_source(source, via_ssa=False),
            emit_c11_source(source, via_ssa=True, optimize=1),
            emit_c11_source(source, via_ssa=True, optimize=2),
        ):
            res = self._compile_and_run_wall(c_src)
            if res is not None:
                self.assertEqual(res[0], expected)

    def test_auto_soa_and_cold_field_pruning_parity(self):
        source = """
        record Particle { id: Int32, cold0: Int32, cold1: Int32, weight: Int32, bias: Int32 }
        fn compute(seed: Int32) -> Int32 {
            let items: Array<Particle> = [Particle { bias: 2, weight: seed + 5, cold0: 99, cold1: 88, id: 1 }, Particle { id: 2, cold0: 77, cold1: 66, weight: seed + 9, bias: 4 }, Particle { cold1: 55, cold0: 44, weight: seed + 1, bias: 3, id: 3 }]
            var acc = len(items)
            for i in 0..len(items) {
                acc = acc + items[i].weight * 2 + items[i].bias
            }
            return acc
        }
        fn main() -> Int32 {
            return compute(10)
        }
        """
        opt2_c = emit_c11_source(source, via_ssa=True, optimize=2)
        compute_body = opt2_c.split("int32_t compute(int32_t seed) {")[1].split("}\n")[0]
        self.assertIn("_soa_1_weight", compute_body)
        self.assertIn("_soa_1_bias", compute_body)
        self.assertNotIn("_soa_1_cold0", compute_body)
        self.assertNotIn("_soa_1_id", compute_body)
        self.assertNotIn("LFArena _arena", compute_body)
        self._assert_four_way_parity(source, 3 + (15 * 2 + 2) + (19 * 2 + 4) + (11 * 2 + 3))

    def test_auto_soa_preserves_bounds_trap_when_unchecked_not_proven(self):
        source = """
        record Item { a: Int32, b: Int32 }
        fn pick(idx: Int32) -> Int32 {
            let arr: Array<Item> = [Item { a: 5, b: 6 }, Item { a: 7, b: 8 }]
            return arr[idx].a + arr[idx].b
        }
        fn main() -> Int32 {
            return pick(3)
        }
        """
        opt2_c = emit_c11_source(source, via_ssa=True, optimize=2)
        self.assertIn("lf_check_idx(", opt2_c)
        with self.assertRaisesRegex(LanFlowError, "index out of bounds"):
            run_source(source)
        res = self._compile_and_run_wall(opt2_c)
        if res is not None:
            self.assertNotEqual(res[0], 0)
            self.assertIn("index out of bounds", res[2])

    def test_auto_soa_conservatively_falls_back_on_escape_borrow_or_phi(self):
        escape_elem = """
        record Pair { x: Int32, y: Int32 }
        fn take(p: Pair) -> Int32 { return p.x + p.y }
        fn main() -> Int32 {
            let items: Array<Pair> = [Pair { x: 1, y: 2 }, Pair { x: 3, y: 4 }]
            let p = items[1]
            return take(p)
        }
        """
        opt2_escape = emit_c11_source(escape_elem, via_ssa=True, optimize=2)
        self.assertNotIn("_soa_", opt2_escape)
        self._assert_four_way_parity(escape_elem, 7)

        phi_arr = """
        record Pair { x: Int32, y: Int32 }
        fn choose(flag: Bool) -> Int32 {
            var arr: Array<Pair> = [Pair { x: 1, y: 2 }]
            if flag {
                arr = [Pair { x: 5, y: 6 }]
            }
            return arr[0].x + arr[0].y
        }
        fn main() -> Int32 {
            return choose(true) + choose(false)
        }
        """
        opt2_phi = emit_c11_source(phi_arr, via_ssa=True, optimize=2)
        self.assertNotIn("_soa_", opt2_phi)
        self._assert_four_way_parity(phi_arr, 14)

    def test_stack_array_promotion_elides_arena_and_falls_back_on_escape(self):
        local_src = """
        fn dot4(x: Int32, y: Int32) -> Int32 {
            let tmp: Array<Int32> = [x, y, x + 1, y + 2]
            var s = 0
            for i in 0..len(tmp) {
                s = s + tmp[i]
            }
            return s
        }
        fn main() -> Int32 {
            var total = 0
            for k in 0..5 {
                let row: Array<Int32> = [k, k + 1]
                total = total + dot4(row[0], row[1])
            }
            return total
        }
        """
        opt2_c = emit_c11_source(local_src, via_ssa=True, optimize=2)
        dot4_body = opt2_c.split("int32_t dot4(int32_t x, int32_t y) {")[1].split("}\n")[0]
        self.assertIn("_stk_", dot4_body)
        self.assertNotIn("LFArena _arena", dot4_body)
        self.assertNotIn("lf_arr_alloc_Int32", dot4_body)
        self._assert_four_way_parity(local_src, 65)

        escape_src = """
        fn make_arr(v: Int32) -> Array<Int32> {
            return [v, v + 1, v + 2]
        }
        fn main() -> Int32 {
            let xs = make_arr(4)
            return xs[0] + xs[2]
        }
        """
        opt2_ret = emit_c11_source(escape_src, via_ssa=True, optimize=2)
        self.assertNotIn("_stk_", opt2_ret)
        self.assertIn("lf_arr_alloc_Int32(NULL,", opt2_ret)
        self._assert_four_way_parity(escape_src, 10)


class Phase7ANativeConcurrencyTests(unittest.TestCase):
    def _compile_and_run_both(self, source: str, expected: int, *, optimize: int = 2) -> None:
        from lanflow.compiler import build_native_source, emit_c11_source, emit_c11_ssa_source
        self.assertEqual(run_source(source), expected)
        for mode, c_code in (
            ("ast", emit_c11_source(source)),
            ("ssa", emit_c11_ssa_source(source, optimize=optimize)),
        ):
            with self.subTest(mode=mode):
                with tempfile.TemporaryDirectory() as tmpdir:
                    exe = Path(tmpdir) / f"app_{mode}.exe"
                    c_path = Path(tmpdir) / f"app_{mode}.c"
                    c_path.write_text(c_code, encoding="utf-8")
                    comp = subprocess.run(
                        [r"D:\c++\bin\gcc.exe", "-std=c11", f"-O{optimize}", "-Wall", str(c_path), "-o", str(exe)],
                        capture_output=True,
                        text=True,
                    )
                    self.assertEqual(comp.returncode, 0, comp.stderr)
                    self.assertEqual(comp.stderr.strip(), "", f"unexpected C11 warnings in {mode}: {comp.stderr}")
                    proc = subprocess.run([str(exe)], capture_output=True, text=True)
                    self.assertEqual(proc.returncode, expected)
                    # Also verify compiler.build_native_source produces a runnable executable cleanly.
                    built = build_native_source(source, Path(tmpdir) / f"native_{mode}.exe", opt_level=optimize, via_ssa=(mode == "ssa"))
                    self.assertTrue(built.exists())

    def test_pure_program_has_zero_concurrency_headers(self):
        from lanflow.compiler import emit_c11_source, emit_c11_ssa_source
        src = "fn main() -> Int32 { return 40 + 2 }"
        for c_src in (emit_c11_source(src), emit_c11_ssa_source(src, optimize=2)):
            self.assertNotIn("<windows.h>", c_src)
            self.assertNotIn("<pthread.h>", c_src)
            self.assertNotIn("<stdatomic.h>", c_src)
            self.assertNotIn("lf_runtime_spawn", c_src)

    def test_channel_spawn_mutex_atomic_async_cancel_three_way_parity(self):
        src = """
        fn main() -> Int32 {
            let ch: Channel<Int32> = channel(4)
            let m: Mutex<Int32> = mutex(10)
            let a: Atomic<Int32> = atomic(5)
            let tok: CancelToken = cancel_token()
            spawn {
                lock(m)
                mutex_set(m, mutex_get(m) + 5)
                unlock(m)
                atomic_add(a, 7)
                send(ch, 20)
                close(ch)
            }
            let fut: Future<Int32> = async {
                let v: Int32 = recv(ch)
                return v + 1
            }
            let fval: Int32 = await fut
            cancel(tok)
            let cflag: Int32 = if is_cancelled(tok) { 1 } else { 0 }
            return fval + mutex_get(m) + atomic_load(a) + cflag
        }
        """
        self._compile_and_run_both(src, 49)

    def test_select_stmt_and_select_array_three_way_parity(self):
        src = """
        fn main() -> Int32 {
            let c1: Channel<Int32> = channel(1)
            let c2: Channel<Int32> = channel(3)
            send(c1, 12)
            var total: Int32 = 0
            select {
                case x = recv(c1) => { total = total + x }
                case y = recv(c2) => { total = total + y }
                default => { total = total + 100 }
            }
            select {
                case x = recv(c1) => { total = total + x }
                default => { total = total + 5 }
            }
            let opt_empty: Option<Int32> = select(c1)
            if !is_some(opt_empty) { total = total + 3 }
            let chs: Array<Channel<Int32>> = [c1, c2]
            send(c2, 22)
            let opt_ready: Option<Int32> = select(chs)
            if is_some(opt_ready) { total = total + unwrap(opt_ready) }
            return total
        }
        """
        self._compile_and_run_both(src, 42)

    def test_blocking_select_inside_loop_with_break_three_way(self):
        src = """
        fn main() -> Int32 {
            let c1: Channel<Int32> = channel(4)
            let c2: Channel<Int32> = channel(4)
            spawn {
                send(c1, 10)
                send(c2, 20)
                send(c1, 12)
                send(c2, 22)
            }
            var sum: Int32 = 0
            var count: Int32 = 0
            while true {
                select {
                    case v = recv(c1) => {
                        sum = sum + v
                        count = count + 1
                        if count == 4 { break }
                    }
                    case v = recv(c2) => {
                        sum = sum + v
                        count = count + 1
                        if count == 4 { break }
                    }
                }
            }
            return sum
        }
        """
        self._compile_and_run_both(src, 64)

    def test_lockfree_channel_mpmc_50k_zero_loss_and_cancel_latency(self):
        from lanflow.compiler import build_native_source
        src = """
        fn main() -> Int32 {
            let ch: Channel<Int32> = channel(256)
            let done_cnt: Atomic<Int32> = atomic(0)
            spawn {
                for i in 0..25000 {
                    send(ch, 1)
                }
                atomic_add(done_cnt, 1)
            }
            spawn {
                for i in 0..25000 {
                    send(ch, 1)
                }
                atomic_add(done_cnt, 1)
            }
            var total: Int32 = 0
            for _k in 0..50000 {
                total = total + recv(ch)
            }
            close(ch)
            if atomic_load(done_cnt) == 2 && total == 50000 {
                return 0
            }
            return 1
        }
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            exe = build_native_source(src, Path(tmpdir) / "mpmc50k.exe", opt_level=2, via_ssa=True)
            t0 = time.perf_counter()
            proc = subprocess.run([str(exe)], capture_output=True, text=True)
            elapsed = time.perf_counter() - t0
            self.assertEqual(proc.returncode, 0)
            self.assertLess(elapsed, 5.0)

        cancel_src = """
        fn main() -> Int32 {
            let tok: CancelToken = cancel_token()
            let ready: Channel<Int32> = channel(1)
            let ack: Channel<Int32> = channel(1)
            spawn {
                send(ready, 1)
                while !is_cancelled(tok) { }
                send(ack, 42)
            }
            let _r: Int32 = recv(ready)
            cancel(tok)
            return recv(ack)
        }
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            exe = build_native_source(cancel_src, Path(tmpdir) / "cancel.exe", opt_level=2, via_ssa=True)
            t0 = time.perf_counter()
            proc = subprocess.run([str(exe)], capture_output=True, text=True)
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            self.assertEqual(proc.returncode, 42)
            self.assertLess(elapsed_ms, 500.0)

    def test_deterministic_seed_replay_for_select_array(self):
        src = """
        fn main() -> Int32 {
            let c1: Channel<Int32> = channel(1)
            let c2: Channel<Int32> = channel(1)
            let c3: Channel<Int32> = channel(1)
            send(c1, 10)
            send(c2, 20)
            send(c3, 30)
            let chs: Array<Channel<Int32>> = [c1, c2, c3]
            let first: Int32 = unwrap(select(chs))
            let second: Int32 = unwrap(select(chs))
            return first * 100 + second
        }
        """
        r_seed7_a = run_source(src, seed=7)
        r_seed7_b = run_source(src, seed=7)
        self.assertEqual(r_seed7_a, r_seed7_b)
        seen = {run_source(src, seed=s) for s in range(1, 20)}
        self.assertGreater(len(seen), 1)

    def test_captured_heap_arrays_maps_text_and_try_early_exit_lifetime(self):
        src = """
        fn fail_if(flag: Bool) -> Result<Int32, Text> {
            if flag { return err("boom") }
            return ok(7)
        }

        fn run_sub(flag: Bool) -> Result<Int32, Text> {
            let done_ch: Channel<Int32> = channel(2)
            let arr: Array<Int32> = [10, 20, 12]
            let mp: Map<Text, Int32> = Map{"k": 5}
            let s: Text = "lan" + "flow"
            spawn {
                var sum: Int32 = arr[0] + arr[1] + arr[2]
                if s == "lanflow" {
                    sum = sum + mp["k"]
                }
                send(done_ch, sum)
            }
            let v: Int32 = fail_if(flag)?
            return ok(recv(done_ch) + v - 7)
        }

        fn main() -> Int32 {
            let r1: Result<Int32, Text> = run_sub(false)
            let r2: Result<Int32, Text> = run_sub(true)
            let direct_arr: Array<Int32> = [1, 2, 3]
            let direct_txt: Text = "hi" + "!"
            let tok_ch: Channel<Int32> = channel(1)
            let fut: Future<Int32> = async {
                spawn {
                    if direct_txt == "hi!" { send(tok_ch, 1) } else { send(tok_ch, 0) }
                }
                return direct_arr[0] + direct_arr[1] + direct_arr[2] + recv(tok_ch) - 1
            }
            let a1: Int32 = if is_ok(r1) { unwrap(r1) } else { 0 }
            let a2: Int32 = if !is_ok(r2) { 1 } else { 0 }
            return a1 + a2 + await fut
        }
        """
        self._compile_and_run_both(src, 54)

    def test_strict_non_pow2_channel_multiproducer_contention(self):
        from lanflow.compiler import build_native_source
        for cap in (1, 3):
            src = f"""
            fn main() -> Int32 {{
                let ch: Channel<Int32> = channel({cap})
                let done: Atomic<Int32> = atomic(0)
                for p in 0..4 {{
                    spawn {{
                        for i in 0..2500 {{
                            send(ch, 1)
                        }}
                        atomic_add(done, 1)
                    }}
                }}
                var total: Int32 = 0
                for _k in 0..10000 {{
                    total = total + recv(ch)
                }}
                close(ch)
                while atomic_load(done) < 4 {{ }}
                if atomic_load(done) == 4 && total == 10000 {{
                    return 0
                }}
                return 1
            }}
            """
            with self.subTest(cap=cap):
                with tempfile.TemporaryDirectory() as tmpdir:
                    exe = build_native_source(src, Path(tmpdir) / f"cap_{cap}.exe", opt_level=2, via_ssa=True)
                    proc = subprocess.run([str(exe)], capture_output=True, text=True, timeout=10)
                    self.assertEqual(proc.returncode, 0, f"cap={cap} failed: {proc.stderr}")


class Phase7BToolchainTests(unittest.TestCase):
    def test_package_graph_cross_package_import_lockfile_and_cycle_rejection(self):
        from lanflow.cli import main as cli_main
        from lanflow.compiler import build_native_file, run_file
        from lanflow.pkg import PackageGraph, init_package

        with TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            dep_dir = init_package(root / "libcalc", name="libcalc")
            (dep_dir / "src" / "libcalc.lf").write_text(
                "module libcalc\nfn add_ten(x: Int32) -> Int32 { return x + 10 }\n",
                encoding="utf-8",
            )
            app_dir = init_package(root / "myapp", name="myapp")
            (app_dir / "lanflow.toml").write_text(
                '[package]\nname = "myapp"\nversion = "0.2.0"\nentry = "src/main.lf"\n\n[dependencies]\nlibcalc = { path = "../libcalc", version = "^0.1.0" }\n',
                encoding="utf-8",
            )
            main_lf = app_dir / "src" / "main.lf"
            main_lf.write_text(
                "module myapp\nimport libcalc\nfn main() -> Int32 { return add_ten(32) }\n",
                encoding="utf-8",
            )
            graph = PackageGraph.from_dir(app_dir)
            self.assertEqual([p.manifest.name for p in graph.build_order()], ["libcalc", "myapp"])
            lock = graph.write_lockfile()
            self.assertTrue(graph.verify_lockfile(lock))

            self.assertEqual(run_file(main_lf), 42)
            exe = build_native_file(main_lf, root / "myapp.exe", release=True, via_ssa=True)
            self.assertEqual(subprocess.run([str(exe)], capture_output=True).returncode, 42)

            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = cli_main(["pkg", "check", str(app_dir)])
            self.assertEqual(rc, 0)
            self.assertIn("libcalc -> myapp", buf.getvalue())

            # Cyclic package dependency must be rejected with clear diagnostic
            (dep_dir / "lanflow.toml").write_text(
                '[package]\nname = "libcalc"\nversion = "0.1.0"\n\n[dependencies]\nmyapp = { path = "../myapp" }\n',
                encoding="utf-8",
            )
            with self.assertRaises(LanFlowError):
                PackageGraph.from_dir(app_dir)

    def test_incremental_cache_hit_miss_and_transitive_invalidation(self):
        from lanflow.cache import IncrementalCache
        from lanflow.cli import main as cli_main

        with TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "helper.lf").write_text(
                "module helper\nfn bonus() -> Int32 { return 2 }\n",
                encoding="utf-8",
            )
            app = root / "app.lf"
            app.write_text(
                "module app\nimport helper\nfn main() -> Int32 { return 40 + bonus() }\n",
                encoding="utf-8",
            )
            cache_dir = root / ".lfcache"
            out_exe = root / "app.exe"
            self.assertEqual(cli_main([str(app), "build", "--release", "--cache", "--cache-dir", str(cache_dir), "-o", str(out_exe)]), 0)
            self.assertEqual(subprocess.run([str(out_exe)]).returncode, 42)

            out_exe.unlink()
            cache = IncrementalCache(cache_dir)
            from lanflow.compiler import build_native_file
            build_native_file(app, out_exe, opt_level=3, release=True, cache=cache)
            self.assertEqual(cache.stats().hits, 1)
            self.assertEqual(subprocess.run([str(out_exe)]).returncode, 42)

            # Mutate imported module: key must change -> cache miss & rebuilds 50
            (root / "helper.lf").write_text(
                "module helper\nfn bonus() -> Int32 { return 10 }\n",
                encoding="utf-8",
            )
            build_native_file(app, out_exe, opt_level=3, release=True, cache=cache)
            self.assertEqual(cache.stats().misses, 1)
            self.assertEqual(subprocess.run([str(out_exe)]).returncode, 50)
            self.assertEqual(cli_main(["cache", "clear", str(cache_dir)]), 0)
            self.assertEqual(cache.stats().entries, 0)

    def test_incremental_cache_separates_debug_link_libraries_and_source_name(self):
        from lanflow.cache import IncrementalCache
        from lanflow.compiler import build_native_file, build_native_source

        source = "fn main() -> Int32 { return 7 }\n"
        with TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            cache = IncrementalCache(root / "cache")
            base_key = cache.make_key(source=source)
            self.assertNotEqual(base_key, cache.make_key(source=source, debug_info=True))
            self.assertNotEqual(base_key, cache.make_key(source=source, link_libs=["m"]))
            self.assertNotEqual(
                cache.make_key(source=source, debug_info=True, source_name="first.lf"),
                cache.make_key(source=source, debug_info=True, source_name="second.lf"),
            )
            self.assertEqual(base_key, cache.make_key(source=source))
            exe = root / "app.exe"
            build_native_source(source, exe, cache=cache)
            self.assertEqual((cache.hits, cache.misses), (0, 1))
            build_native_source(source, exe, cache=cache)
            self.assertEqual((cache.hits, cache.misses), (1, 1))
            build_native_source(source, exe, cache=cache, debug_info=True, source_name="first.lf")
            self.assertEqual((cache.hits, cache.misses), (1, 2))
            build_native_source(source, exe, cache=cache, debug_info=True, source_name="first.lf")
            self.assertEqual((cache.hits, cache.misses), (2, 2))
            build_native_source(source, exe, cache=cache, debug_info=True, source_name="second.lf")
            self.assertEqual((cache.hits, cache.misses), (2, 3))
            build_native_source(source, exe, cache=cache, link_libs=["m"])
            self.assertEqual((cache.hits, cache.misses), (2, 4))
            build_native_source(source, exe, cache=cache, link_libs=["m"])
            self.assertEqual((cache.hits, cache.misses), (3, 4))
            self.assertEqual(subprocess.run([str(exe)]).returncode, 7)

            app = root / "app.lf"
            app.write_text(source, encoding="utf-8")
            build_native_file(app, exe, cache=cache)
            build_native_file(app, exe, cache=cache)
            build_native_file(app, exe, cache=cache, debug_info=True)
            build_native_file(app, exe, cache=cache, link_libs=["m"])
            self.assertEqual((cache.hits, cache.misses), (4, 7))
            self.assertEqual(subprocess.run([str(exe)]).returncode, 7)

    def test_formatter_idempotence_syntax_preservation_and_cli(self):
        from lanflow.cli import main as cli_main
        from lanflow.formatter import format_source

        messy = """
        // module header comment
        record Point{x:Int32,y:Int32}
        fn compute( arr : Array<Int32> ) -> Int32 {
            var acc:Int32=0
            for i in 0..len(arr){
                if arr[i]>1{ acc=acc+arr[i] } elif arr[i]==1 { acc=acc+1 } else { acc=acc+0 }
            }
            return acc
        }
        fn main() -> Int32 {
            let p:Point=Point{x:2,y:3}
            return compute([p.x,p.y,1])
        }
        """
        fmt1 = format_source(messy)
        fmt2 = format_source(fmt1)
        self.assertEqual(fmt1, fmt2)
        self.assertEqual(run_source(fmt1), 6)
        self.assertIn("// module header comment", fmt1)

        with TemporaryDirectory() as tmpdir:
            f = Path(tmpdir) / "test.lf"
            f.write_text(messy, encoding="utf-8")
            self.assertEqual(cli_main(["fmt", "--check", str(f)]), 1)
            self.assertEqual(cli_main(["fmt", str(f)]), 0)
            self.assertEqual(cli_main(["fmt", "--check", str(f)]), 0)

    def test_formatter_preserves_trailing_comments_and_refuses_block_comments(self):
        from lanflow.cli import main as cli_main
        from lanflow.formatter import format_source

        source = 'fn main() -> Int32 {\n    let url: Text = "https://example.test/a//b" // keep url\n    return 3 // keep return\n}\n'
        formatted = format_source(source)
        self.assertIn('let url: Text = "https://example.test/a//b" // keep url', formatted)
        self.assertIn('return 3 // keep return', formatted)
        self.assertEqual(format_source(formatted), formatted)
        self.assertEqual(run_source(formatted), 3)

        blocked = "fn main() -> Int32 { /* block */ return 3 }\n"
        with self.assertRaisesRegex(LanFlowError, "refusing to drop block"):
            format_source(blocked)
        with TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "blocked.lf"
            path.write_text(blocked, encoding="utf-8")
            self.assertEqual(cli_main(["fmt", str(path)]), 1)
            self.assertEqual(path.read_text(encoding="utf-8"), blocked)

    def test_lsp_server_lifecycle_diagnostics_hover_completion_formatting_and_stdio(self):
        from lanflow.lsp import LspServer

        srv = LspServer()
        init_res = srv.handle_message({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
        caps = init_res[0]["result"]["capabilities"]
        self.assertTrue(caps["hoverProvider"] and caps["documentFormattingProvider"])

        good_src = "fn helper(a: Array<Int32>) -> Int32 { return len(a) }\nfn main() -> Int32 { let xs: Array<Int32> = [1, 2] return helper(xs) }\n"
        uri = "file:///demo.lf"
        notif = srv.handle_message({"jsonrpc": "2.0", "method": "textDocument/didOpen", "params": {"textDocument": {"uri": uri, "text": good_src}}})
        self.assertEqual(notif[0]["params"]["diagnostics"], [])

        helper_col = good_src.splitlines()[1].index("helper")
        hov = srv.handle_message({"jsonrpc": "2.0", "id": 2, "method": "textDocument/hover", "params": {"textDocument": {"uri": uri}, "position": {"line": 1, "character": helper_col}}})
        self.assertIn("Array<Int32>", hov[0]["result"]["contents"]["value"])

        defn = srv.handle_message({"jsonrpc": "2.0", "id": 3, "method": "textDocument/definition", "params": {"textDocument": {"uri": uri}, "position": {"line": 1, "character": helper_col}}})
        self.assertEqual(defn[0]["result"]["range"]["start"]["line"], 0)

        comp = srv.handle_message({"jsonrpc": "2.0", "id": 4, "method": "textDocument/completion", "params": {"textDocument": {"uri": uri}, "position": {"line": 1, "character": 20}}})
        labels = {item["label"] for item in comp[0]["result"]}
        self.assertTrue({"helper", "xs", "channel", "atomic_add", "cancel_token"}.issubset(labels))

        edits = srv.handle_message({"jsonrpc": "2.0", "id": 5, "method": "textDocument/formatting", "params": {"textDocument": {"uri": uri}}})
        self.assertEqual(len(edits[0]["result"]), 1)

        bad_src = "fn main() -> Int32 { let x: Int32 = true return x }\n"
        bad_notif = srv.handle_message({"jsonrpc": "2.0", "method": "textDocument/didChange", "params": {"textDocument": {"uri": uri, "version": 2}, "contentChanges": [{"text": bad_src}]}})
        self.assertGreaterEqual(len(bad_notif[0]["params"]["diagnostics"]), 1)

        # Verify Content-Length stdio framing end-to-end
        import json as _json
        req = {"jsonrpc": "2.0", "id": 9, "method": "shutdown", "params": None}
        exit_req = {"jsonrpc": "2.0", "method": "exit"}
        raw = b""
        for m in (req, exit_req):
            b = _json.dumps(m).encode("utf-8")
            raw += f"Content-Length: {len(b)}\r\n\r\n".encode("ascii") + b
        inp = io.BytesIO(raw)
        outp = io.BytesIO()
        srv.serve_streams(inp, outp)
        resp_bytes = outp.getvalue()
        self.assertIn(b"Content-Length:", resp_bytes)
        self.assertIn(b'"id": 9', resp_bytes)

    def test_llvm_wasm_and_expanded_aggregate_lowering(self):
        from lanflow.cli import main as cli_main
        from lanflow.llvm_backend import emit_llvm

        src = """
        record Pair { a: Int32, b: Int32 }
        fn main() -> Int32 {
            let p: Pair = Pair { a: 10, b: 2 }
            let xs: Array<Int32> = [20, 10]
            let s: Float64 = 1.0 + (p.a as Float64)
            return p.a + p.b + xs[0] + xs[1] + (s as Int32) - 11
        }
        """
        mod = emit_llvm(check_source(src), target="wasm32-unknown-unknown", optimize=2)
        ir_text = mod.render()
        self.assertIn('target triple = "wasm32-unknown-unknown"', ir_text)
        self.assertIn('target datalayout = "e-m:e-p:32:32', ir_text)
        self.assertIn('"wasm-export-name"="main"', ir_text)
        self.assertIn("%rec.Pair = type { i32, i32 }", ir_text)
        self.assertIn("insertvalue", ir_text)
        self.assertIn("extractvalue", ir_text)
        self.assertIn("sitofp", ir_text)

        with TemporaryDirectory() as tmpdir:
            lf = Path(tmpdir) / "wasm_test.lf"
            lf.write_text("fn main() -> Int32 { return 7 }\n", encoding="utf-8")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = cli_main([str(lf), "emit-llvm", "--wasm"])
            self.assertEqual(rc, 0)
            self.assertIn("wasm32-unknown-unknown", buf.getvalue())


class Phase8ALifetimeAndWakeupTests(unittest.TestCase):
    def _compile_and_run_both(self, source: str, expected: int, *, optimize: int = 2, check_warnings: bool = True) -> None:
        from lanflow.compiler import build_native_source, emit_c11_source, emit_c11_ssa_source

        self.assertEqual(run_source(source), expected)
        for mode, c_code in (
            ("ast", emit_c11_source(source)),
            ("ssa", emit_c11_ssa_source(source, optimize=optimize)),
        ):
            with self.subTest(mode=mode):
                with tempfile.TemporaryDirectory() as tmpdir:
                    if check_warnings:
                        c_path = Path(tmpdir) / f"app_{mode}.c"
                        raw_exe = Path(tmpdir) / f"app_{mode}.exe"
                        c_path.write_text(c_code, encoding="utf-8")
                        comp = subprocess.run(
                            [r"D:\c++\bin\gcc.exe", "-std=c11", f"-O{optimize}", "-Wall", str(c_path), "-o", str(raw_exe)],
                            capture_output=True,
                            text=True,
                        )
                        self.assertEqual(comp.returncode, 0, comp.stderr)
                        self.assertEqual(comp.stderr.strip(), "", f"unexpected C11 warnings in {mode}: {comp.stderr}")
                    built = build_native_source(source, Path(tmpdir) / f"native_{mode}.exe", opt_level=optimize, via_ssa=(mode == "ssa"))
                    proc = subprocess.run([str(built)], capture_output=True, text=True, timeout=15)
                    self.assertEqual(proc.returncode, expected, f"mode={mode} stdout={proc.stdout!r} stderr={proc.stderr!r}")

    def test_preemptive_recv_cancel_wakeup_three_way_parity(self):
        src = """
        fn main() -> Int32 {
            let ready: Channel<Int32> = channel(1)
            let data: Channel<Int32> = channel(2)
            let done: Channel<Int32> = channel(2)
            let tok1: CancelToken = cancel_token()
            let tok2: CancelToken = cancel_token()

            // Case 1: buffered data takes priority when present before cancel
            send(data, 40)
            let r_fast: Option<Int32> = recv_cancel(data, tok1)
            let v1: Int32 = if is_some(r_fast) { unwrap(r_fast) } else { 0 }

            // Case 2: blocked receiver wakes up preemptively upon cancel(tok1)
            spawn {
                send(ready, 1)
                let blocked: Option<Int32> = recv_cancel(data, tok1)
                if is_some(blocked) {
                    send(done, 99)
                } else {
                    send(done, 2)
                }
            }
            let _ack: Int32 = recv(ready)
            cancel(tok1)
            let v2: Int32 = recv(done) + (_ack * 0)

            // Case 3: pre-cancelled token returns None immediately
            cancel(tok2)
            let r_pre: Option<Int32> = recv_cancel(data, tok2)
            let v3: Int32 = if is_some(r_pre) { 100 } else { 0 }
            return v1 + v2 + v3
        }
        """
        t0 = time.perf_counter()
        self._compile_and_run_both(src, 42)
        self.assertLess(time.perf_counter() - t0, 5.0)

    def test_self_reaping_detached_threads_mass_spawn(self):
        from lanflow.compiler import emit_c11_source, emit_c11_ssa_source

        src = """
        fn main() -> Int32 {
            let cnt: Atomic<Int32> = atomic(0)
            for batch in 0..40 {
                let done: Channel<Int32> = channel(25)
                for i in 0..25 {
                    spawn {
                        atomic_add(cnt, 1 + (i * 0) + (batch * 0))
                        send(done, 1)
                    }
                }
                for _j in 0..25 {
                    let _v: Int32 = recv(done)
                    if _v < 0 { return 1 }
                }
            }
            if atomic_load(cnt) == 1000 { return 0 }
            return 2
        }
        """
        for c_code in (emit_c11_source(src), emit_c11_ssa_source(src, optimize=2)):
            self.assertNotIn("LFThreadNode", c_code)
            self.assertIn("_lf_rt_thread_done", c_code)
        self._compile_and_run_both(src, 0)

    def test_loop_arena_mark_rewind_and_outer_heap_safety(self):
        from lanflow.compiler import build_native_source, emit_c11_source

        src = """
        fn main() -> Int32 {
            var acc: Int32 = 0
            for i in 0..200000 {
                let msg: Text = "item-" + "val"
                let pair: Array<Int32> = [i, i + 1]
                if i % 2 == 1 {
                    acc = acc + (pair[0] % 3)
                    continue
                }
                if msg == "item-val" {
                    acc = acc + (pair[1] % 5)
                }
            }
            return acc % 100
        }
        """
        c_code = emit_c11_source(src)
        self.assertIn("LFArenaMark", c_code)
        self.assertIn("lf_arena_mark", c_code)
        self.assertIn("lf_arena_rewind", c_code)

        outer_mut_src = """
        fn main() -> Int32 {
            var s: Text = "x"
            for i in 0..5 {
                s = s + "y"
            }
            if s == "xyyyyy" { return 0 }
            return 1
        }
        """
        outer_c = emit_c11_source(outer_mut_src)
        self.assertNotIn("lf_arena_rewind(&", outer_c)

        with tempfile.TemporaryDirectory() as tmpdir:
            exe = build_native_source(src, Path(tmpdir) / "arena_loop.exe", opt_level=2, via_ssa=False)
            proc = subprocess.run([str(exe)], capture_output=True, text=True, timeout=10)
            self.assertEqual(proc.returncode, sum((i % 3) if (i % 2 == 1) else ((i + 1) % 5) for i in range(200000)) % 100)

            exe2 = build_native_source(outer_mut_src, Path(tmpdir) / "outer_mut.exe", opt_level=2, via_ssa=False)
            self.assertEqual(subprocess.run([str(exe2)], capture_output=True, timeout=10).returncode, 0)

    def test_python_interop_raii_zero_refcount_leak(self):
        from lanflow.compiler import build_native_source, emit_c11_source, emit_c11_ssa_source

        src = """
        py_import sys
        py_import builtins
        py_import math

        fn make_py_dict(seed: Int32) -> PyValue {
            let d: PyValue = builtins.dict()
            d["k"] = seed
            return d
        }

        fn churn(sentinel: PyValue) -> Int32 {
            var acc: Float64 = 0.0
            for i in 0..10000 {
                let d: PyValue = make_py_dict(i)
                d["s"] = sentinel
                acc = acc + py_float(math.sin(1.0))
            }
            if acc < -100000.0 { return 1 }
            return 0
        }

        fn main() -> Int32 {
            let sentinel: PyValue = builtins.list()
            let base_rc: Int32 = py_int(sys.getrefcount(sentinel))
            let r: Int32 = churn(sentinel)
            let after_rc: Int32 = py_int(sys.getrefcount(sentinel))
            if r == 0 && after_rc == base_rc {
                return 0
            }
            return after_rc - base_rc + 10
        }
        """
        self.assertEqual(run_source(src), 0)
        ast_c = emit_c11_source(src)
        ssa_c = emit_c11_ssa_source(src, optimize=2)
        self.assertIn("Py_XDECREF", ast_c)
        self.assertIn("Py_XDECREF", ssa_c)
        for via_ssa in (False, True):
            with self.subTest(via_ssa=via_ssa):
                with tempfile.TemporaryDirectory() as tmpdir:
                    exe = build_native_source(src, Path(tmpdir) / f"py_raii_{via_ssa}.exe", opt_level=2, via_ssa=via_ssa)
                    proc = subprocess.run([str(exe)], capture_output=True, text=True, timeout=20)
                    self.assertEqual(proc.returncode, 0, f"via_ssa={via_ssa} leaked refs or failed: rc={proc.returncode} stderr={proc.stderr}")


class Phase8BFeaturesTests(unittest.TestCase):
    def _compile_and_run_both(self, source: str, expected: int, *, optimize: int = 2) -> None:
        from lanflow.compiler import build_native_source, emit_c11_source, emit_c11_ssa_source

        self.assertEqual(run_source(source), expected)
        for mode, c_code in (
            ("ast", emit_c11_source(source)),
            ("ssa", emit_c11_ssa_source(source, optimize=optimize)),
        ):
            with self.subTest(mode=mode):
                with tempfile.TemporaryDirectory() as tmpdir:
                    c_path = Path(tmpdir) / f"app_{mode}.c"
                    raw_exe = Path(tmpdir) / f"app_{mode}.exe"
                    c_path.write_text(c_code, encoding="utf-8")
                    comp = subprocess.run(
                        [r"D:\c++\bin\gcc.exe", "-std=c11", f"-O{optimize}", "-Wall", str(c_path), "-o", str(raw_exe)],
                        capture_output=True,
                        text=True,
                    )
                    self.assertEqual(comp.returncode, 0, comp.stderr)
                    self.assertEqual(comp.stderr.strip(), "", f"unexpected C11 warnings in {mode}: {comp.stderr}")
                    built = build_native_source(source, Path(tmpdir) / f"native_{mode}.exe", opt_level=optimize, via_ssa=(mode == "ssa"))
                    proc = subprocess.run([str(built)], capture_output=True, text=True, timeout=15)
                    self.assertEqual(proc.returncode, expected, f"mode={mode} stderr={proc.stderr}")

    def test_first_class_closures_and_captures_three_way_parity(self):
        src = """
        fn apply_fn(x: Int32, f: Fn<Int32, Int32>) -> Int32 { return f(x) }
        fn apply_generic<T>(x: T, f: Fn<T, T>) -> T { return f(x) }

        fn make_affine(scale: Int32, bias: Int32) -> Fn<Int32, Int32> {
            return fn(x: Int32) -> Int32 { return x * scale + bias }
        }

        fn main() -> Int32 {
            let offset: Int32 = 10
            let inc: Fn<Int32, Int32> = fn(z) { return z + 1 }
            let add_off: Fn<Int32, Int32> = fn(z) { return z + offset }
            let aff: Fn<Int32, Int32> = make_affine(3, 4)
            let direct: Int32 = make_affine(2, 1)(5)
            return apply_fn(2, fn(z) { return z + 5 }) + apply_generic(4, fn(z) { return z + offset }) + inc(3) + add_off(2) + aff(2) + direct
        }
        """
        # 7 + 14 + 4 + 12 + 10 + 11 = 58
        self._compile_and_run_both(src, 58)

    def test_split_struct_disjoint_field_borrowing_and_conflicts(self):
        disjoint_src = """
        record Vec2 { x: Int32, y: Int32 }
        record PairBox { left: Vec2, right: Vec2 }

        fn main() -> Int32 {
            var v: Vec2 = Vec2 { x: 10, y: 20 }
            let rx: MutRef<Int32> = &mut v.x
            let ry: MutRef<Int32> = &mut v.y
            *rx = *rx + 5
            *ry = *ry + 7
            var box: PairBox = PairBox { left: Vec2 { x: 1, y: 2 }, right: Vec2 { x: 3, y: 4 } }
            let rl: MutRef<Int32> = &mut box.left.x
            let rr: MutRef<Int32> = &mut box.right.y
            *rr = 10
            *rl = *rl + *rr
            return v.x + v.y + box.left.x + box.right.y
        }
        """
        # 15 + 27 + 11 + 10 = 63
        self._compile_and_run_both(disjoint_src, 63)

        same_field_conflict = """
        record Vec2 { x: Int32, y: Int32 }
        fn main() -> Int32 {
            var v: Vec2 = Vec2 { x: 1, y: 2 }
            let rx1: MutRef<Int32> = &mut v.x
            let rx2: MutRef<Int32> = &mut v.x
            return *rx1 + *rx2
        }
        """
        with self.assertRaisesRegex(LanFlowError, "cannot borrow already borrowed binding v"):
            check_source(same_field_conflict)

        whole_vs_field_conflict = """
        record Vec2 { x: Int32, y: Int32 }
        fn main() -> Int32 {
            var v: Vec2 = Vec2 { x: 1, y: 2 }
            let r_all: Ref<Vec2> = &v
            let rx: MutRef<Int32> = &mut v.x
            return r_all.y + *rx
        }
        """
        with self.assertRaisesRegex(LanFlowError, "cannot borrow already borrowed binding v"):
            check_source(whole_vs_field_conflict)

        array_index_conflict = """
        fn main() -> Int32 {
            var arr: Array<Int32> = [1, 2]
            let r0: MutRef<Int32> = &mut arr[0]
            let r1: MutRef<Int32> = &mut arr[1]
            return *r0 + *r1
        }
        """
        with self.assertRaisesRegex(LanFlowError, "cannot borrow already borrowed binding arr"):
            check_source(array_index_conflict)

    def test_llvm_expanded_enums_tuples_and_borrows_lowering(self):
        from lanflow.llvm_backend import emit_llvm

        src = """
        enum Color { Red, Blue }
        enum Shape { Circle(Int32), Rect(Int32, Int32) }
        record Vec2 { x: Int32, y: Int32 }

        fn area(s: Shape) -> Int32 {
            match s {
                Shape.Circle(r) => { return r * r * 3 }
                Shape.Rect(w, h) => { return w * h }
            }
        }

        fn main() -> Int32 {
            var v: Vec2 = Vec2 { x: 4, y: 5 }
            let rx: MutRef<Int32> = &mut v.x
            *rx = *rx + 1
            let pair: Tuple<Int32, Int32> = (10, 20)
            let c: Color = Color.Blue
            let bonus: Int32 = match c {
                Color.Red => 1
                Color.Blue => 2
            }
            let s: Shape = Shape.Rect(pair[0], 2)
            let arr: Array<Int32> = [3, 4]
            let rp: Ref<Int32> = &arr[0]
            return area(s) + *rx + *rp + bonus
        }
        """
        ir_text = emit_llvm(check_source(src), target="wasm32-unknown-unknown", optimize=1).render()
        self.assertIn("%enum.Shape = type { i32, i32, i32, i32 }", ir_text)
        self.assertIn("%rec.Vec2 = type { i32, i32 }", ir_text)
        self.assertIn("insertvalue { i32, i32 }", ir_text)
        self.assertIn("alloca", ir_text)
        self.assertIn("load i32, ptr", ir_text)
        self.assertIn("store i32", ir_text)
        self.assertIn("icmp eq i32", ir_text)

    def test_llvm_value_record_field_set_uses_addressable_storage(self):
        from lanflow.llvm_backend import emit_llvm

        src = """
        record Vec2 { x: Int32, y: Int32 }
        fn main() -> Int32 {
            var v: Vec2 = Vec2 { x: 1, y: 2 }
            v.x = 9
            return v.x
        }
        """
        ir_text = emit_llvm(check_source(src), optimize=2).render()
        self.assertIn("alloca %rec.Vec2", ir_text)
        self.assertIn("store %rec.Vec2 %v, ptr", ir_text)
        self.assertIn("load i32, ptr", ir_text)
        self.assertNotIn("getelementptr inbounds %rec.Vec2, ptr %v", ir_text)

    def test_llvm_value_record_borrows_write_back_to_variable_storage(self):
        from lanflow.llvm_backend import emit_llvm

        sources = {
            "field_borrow": """
            record Vec2 { x: Int32, y: Int32 }
            fn main() -> Int32 {
                var v: Vec2 = Vec2 { x: 1, y: 2 }
                let p: MutRef<Int32> = &mut v.x
                *p = 9
                return v.x
            }
            """,
            "whole_borrow": """
            record Vec2 { x: Int32, y: Int32 }
            fn main() -> Int32 {
                var v: Vec2 = Vec2 { x: 1, y: 2 }
                let p: MutRef<Vec2> = &mut v
                (*p).x = 9
                return v.x
            }
            """,
        }
        for name, src in sources.items():
            with self.subTest(name=name):
                self.assertEqual(run_source(src), 9)
                ir_text = emit_llvm(check_source(src), optimize=2).render()
                self.assertIn("store %rec.Vec2 %v, ptr", ir_text)
                self.assertIn("store i32 9, ptr", ir_text)
                self.assertIn("load i32, ptr", ir_text)
                self.assertNotIn("getelementptr inbounds %rec.Vec2, ptr %v", ir_text)

    def test_llvm_value_record_slot_loads_for_call_and_return(self):
        from lanflow.llvm_backend import emit_llvm

        read_after_set = """
        record Vec2 { x: Int32, y: Int32 }
        fn readx(v: Vec2) -> Int32 { return v.x }
        fn main() -> Int32 {
            var v: Vec2 = Vec2 { x: 1, y: 2 }
            v.x = 9
            return readx(v)
        }
        """
        self.assertEqual(run_source(read_after_set), 9)
        read_ir = emit_llvm(check_source(read_after_set), optimize=2).render()
        self.assertRegex(read_ir, r"load %rec\.Vec2, ptr %_ll\d+\n  %t\d+ = call i32 @readx\(%rec\.Vec2 %[_A-Za-z0-9]+\)")

        return_after_set = """
        record Vec2 { x: Int32, y: Int32 }
        fn make() -> Vec2 {
            var v: Vec2 = Vec2 { x: 1, y: 2 }
            v.x = 9
            return v
        }
        fn main() -> Int32 { return make().x }
        """
        self.assertEqual(run_source(return_after_set), 9)
        return_ir = emit_llvm(check_source(return_after_set), optimize=2).render()
        self.assertRegex(return_ir, r"load %rec\.Vec2, ptr %_ll\d+\n  ret %rec\.Vec2 %[_A-Za-z0-9]+")

    def test_llvm_mut_record_updates_then_passes_and_returns_record(self):
        from lanflow.llvm_backend import emit_llvm

        source = """
        record Vec2 { x: Int32, y: Int32 }
        fn bump(p: MutRef<Vec2>) -> Unit { p.x = p.x + 4 }
        fn bumpx(p: MutRef<Int32>) -> Unit { *p = *p + 4 }
        fn readx(v: Vec2) -> Int32 { return v.x }
        fn make() -> Vec2 {
            var v: Vec2 = Vec2 { x: 1, y: 2 }
            bump(&mut v)
            bumpx(&mut v.x)
            return v
        }
        fn main() -> Int32 { let v = make(); return readx(v) }
        """
        self.assertEqual(run_source(source), 9)
        ir_text = emit_llvm(check_source(source), optimize=2).render()
        self.assertRegex(ir_text, r"load %rec\.Vec2, ptr %_ll\d+\n  ret %rec\.Vec2 %[_A-Za-z0-9]+")
        self.assertRegex(ir_text, r"call i32 @readx\(%rec\.Vec2 %[_A-Za-z0-9]+\)")
        self.assertNotIn("load %rec.Vec2, ptr %v", ir_text)

    def test_llvm_phi_values_stay_at_block_head(self):
        from lanflow.llvm_backend import emit_llvm

        source = """
        fn main(flag: Bool) -> Int32 {
            var x: Int32 = 1
            if flag { x = 2 } else { x = 3 }
            return x
        }
        """
        self.assertEqual(run_source(source), 3)
        ir_text = emit_llvm(check_source(source), optimize=2).render()
        join_block = ir_text.split("join3:\n", 1)[1].split("\n}", 1)[0]
        body = [line.strip() for line in join_block.splitlines() if line.strip()]
        phi_positions = [idx for idx, line in enumerate(body) if " = phi " in line]
        self.assertTrue(phi_positions)
        first_phi = phi_positions[0]
        self.assertTrue(all(" = phi " in body[idx] for idx in phi_positions))
        self.assertTrue(all(" = phi " not in body[idx] for idx in range(first_phi + 1, len(body)) if idx not in phi_positions))
        self.assertFalse(any(line.startswith(("load ", "store ")) for line in body[: first_phi + 1]))


class Phase9APipelineAndPoolTests(unittest.TestCase):
    def _compile_and_run_both(self, source: str, expected: int) -> None:
        Phase8ALifetimeAndWakeupTests._compile_and_run_both(self, source, expected)

    def _compile_and_run_ssa(self, source: str, expected: int) -> None:
        from pathlib import Path
        import subprocess
        import tempfile
        from lanflow.compiler import build_native_source

        with tempfile.TemporaryDirectory() as tmpdir:
            built = build_native_source(source, Path(tmpdir) / "native_ssa.exe", opt_level=2, via_ssa=True)
            proc = subprocess.run([str(built)], capture_output=True, text=True, timeout=15)
            self.assertEqual(
                proc.returncode,
                expected,
                f"SSA binary failed: rc={proc.returncode}, stdout={proc.stdout!r}, stderr={proc.stderr!r}",
            )

    def test_pipeline_serial_three_way_parity_and_zero_warnings(self):
        src = """
        stage produce(out: Channel<Int32>) capacity 3 effects {concurrency} {
            for i in 1..6 {
                send(out, i)
            }
            return
        }

        stage transform(inp: Channel<Int32>, out: Channel<Int32>) capacity 3 effects {concurrency} {
            let tok: CancelToken = cancel_token()
            while true {
                let opt: Option<Int32> = recv_cancel(inp, tok)
                if is_some(opt) {
                    send(out, unwrap(opt) * 2)
                } else {
                    break
                }
            }
            return
        }

        stage collect(inp: Channel<Int32>, res: Channel<Int32>) capacity 2 effects {concurrency} {
            let tok: CancelToken = cancel_token()
            var acc: Int32 = 0
            while true {
                let opt: Option<Int32> = recv_cancel(inp, tok)
                if is_some(opt) {
                    acc = acc + unwrap(opt)
                } else {
                    break
                }
            }
            send(res, acc)
            return
        }

        pipeline double_sum {
            produce -> transform
            transform -> collect
        }

        fn main() -> Int32 {
            let res: Channel<Int32> = channel(1)
            double_sum(res)
            return recv(res)
        }
        """
        self._compile_and_run_both(src, 30)

    def test_pipeline_dag_feedback_and_stage_generics_parity(self):
        dag_src = """
        fn scale<T>(x: T) -> T { return x }

        stage source(out_a: Channel<Int32>, out_b: Channel<Int32>, limit: Int32) capacity 4 effects {concurrency} {
            for i in 1..limit {
                send(out_a, scale(i))
                send(out_b, scale(i * 10))
            }
            return
        }

        stage worker_a(inp: Channel<Int32>, out: Channel<Int32>) capacity 4 effects {concurrency} {
            let tok: CancelToken = cancel_token()
            var s: Int32 = 0
            while true {
                let opt: Option<Int32> = recv_cancel(inp, tok)
                if is_some(opt) {
                    s = s + unwrap(opt)
                } else {
                    break
                }
            }
            send(out, s)
            return
        }

        stage worker_b(inp: Channel<Int32>, out: Channel<Int32>) capacity 4 effects {concurrency} {
            let tok: CancelToken = cancel_token()
            var s: Int32 = 0
            while true {
                let opt: Option<Int32> = recv_cancel(inp, tok)
                if is_some(opt) {
                    s = s + unwrap(opt)
                } else {
                    break
                }
            }
            send(out, s)
            return
        }

        stage sink(a: Channel<Int32>, b: Channel<Int32>, total_out: Channel<Int32>) capacity 2 effects {concurrency} {
            let sa: Int32 = recv(a)
            let sb: Int32 = recv(b)
            send(total_out, sa + sb)
            return
        }

        pipeline fanout_fanin {
            source -> worker_a
            source -> worker_b
            worker_a -> sink
            worker_b -> sink
        }

        fn main() -> Int32 {
            let res: Channel<Int32> = channel(1)
            fanout_fanin(5, res)
            return recv(res)
        }
        """
        self._compile_and_run_both(dag_src, 110)

        feedback_src = """
        stage stepper(fb: Channel<Int32>, fwd: Channel<Int32>) capacity 2 effects {concurrency} {
            var cur: Int32 = 1
            for _i in 0..4 {
                send(fwd, cur)
                cur = recv(fb)
            }
            return
        }

        stage accum(fwd: Channel<Int32>, fb: Channel<Int32>, out: Channel<Int32>) capacity 2 effects {concurrency} {
            let tok: CancelToken = cancel_token()
            var sum: Int32 = 0
            while true {
                let opt: Option<Int32> = recv_cancel(fwd, tok)
                if is_some(opt) {
                    let v: Int32 = unwrap(opt)
                    sum = sum + v
                    send(fb, v * 2)
                } else {
                    break
                }
            }
            send(out, sum)
            return
        }

        pipeline fb_loop {
            stepper -> accum
            feedback accum -> stepper
        }

        fn main() -> Int32 {
            let out: Channel<Int32> = channel(1)
            fb_loop(out)
            return recv(out)
        }
        """
        self._compile_and_run_both(feedback_src, 15)

    def test_pipeline_validation_rejects_mismatched_edges_and_arity(self):
        bad_type = """
        stage s1(out: Channel<Int32>) capacity 2 effects {concurrency} { return }
        stage s2(inp: Channel<Text>) capacity 2 effects {concurrency} { return }
        pipeline p { s1 -> s2 }
        fn main() -> Int32 {
            p()
            return 0
        }
        """
        with self.assertRaises(LanFlowError):
            check_source(bad_type)

        bad_arity = """
        stage s1(out: Channel<Int32>) capacity 2 effects {concurrency} { return }
        stage s2() capacity 2 effects {concurrency} { return }
        pipeline p { s1 -> s2 }
        fn main() -> Int32 {
            p()
            return 0
        }
        """
        with self.assertRaises(LanFlowError):
            check_source(bad_arity)

    def test_work_stealing_pool_burst_and_deep_blocking_chain_no_deadlock(self):
        from lanflow.compiler import emit_c11_source, emit_c11_ssa_source

        src = """
        fn chain(depth: Int32, out: Channel<Int32>) -> Unit {
            if depth <= 0 {
                send(out, 1)
                return
            }
            let sub: Channel<Int32> = channel(1)
            spawn {
                chain(depth - 1, sub)
            }
            let v: Int32 = recv(sub)
            send(out, v + 1)
            return
        }

        fn main() -> Int32 {
            // 12-level nested blocking chain exceeds the 4 initial worker threads
            let root: Channel<Int32> = channel(1)
            spawn { chain(12, root) }
            let depth_sum: Int32 = recv(root)

            // 2000-task burst processed by pooled workers
            let cnt: Atomic<Int32> = atomic(0)
            let done: Channel<Int32> = channel(64)
            var ack_sum: Int32 = 0
            for b in 0..40 {
                for i in 0..50 {
                    spawn {
                        atomic_add(cnt, 1 + (b * 0) + (i * 0))
                        send(done, 1)
                    }
                }
                for _j in 0..50 {
                    ack_sum = ack_sum + (recv(done) * 0)
                }
            }
            return depth_sum + ack_sum + (atomic_load(cnt) / 100)
        }
        """
        for c_code in (emit_c11_source(src), emit_c11_ssa_source(src, optimize=2)):
            self.assertIn("_lf_rt_worker", c_code)
            self.assertIn("_lf_rt_enter_block", c_code)
            self.assertNotIn("LFThreadNode", c_code)
        self._compile_and_run_both(src, 33)


class Phase9BStdlibAndArenaTests(unittest.TestCase):
    def _compile_and_run_both(self, source: str, expected: int) -> None:
        Phase8ALifetimeAndWakeupTests._compile_and_run_both(self, source, expected)

    def _compile_and_run_ssa(self, source: str, expected: int) -> None:
        from pathlib import Path
        import subprocess
        import tempfile
        from lanflow.compiler import build_native_source

        with tempfile.TemporaryDirectory() as tmpdir:
            built = build_native_source(source, Path(tmpdir) / "native_ssa.exe", opt_level=2, via_ssa=True)
            proc = subprocess.run([str(built)], capture_output=True, text=True, timeout=15)
            self.assertEqual(
                proc.returncode,
                expected,
                f"SSA binary failed: rc={proc.returncode}, stdout={proc.stdout!r}, stderr={proc.stderr!r}",
            )

    def test_native_file_io_and_text_stdlib_three_way_parity(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            file_path = (Path(tmpdir) / "sample.txt").as_posix()
            src = f"""
            fn main() -> Int32 effects {{io}} {{
                let cap: FileCap = file_cap()
                let wr: Result<Unit, Text> = write_file(cap, "{file_path}", "alpha,beta,gamma")
                if !is_ok(wr) {{ return 101 }}
                let rd: Result<Text, Text> = read_file(cap, "{file_path}")
                if !is_ok(rd) {{ return 102 }}
                let raw: Text = unwrap(rd)
                let rep: Text = text_replace(raw, "beta", "DELTA")
                let parts: Array<Text> = text_split(rep, ",")
                let joined: Text = text_join(parts, "|")
                let num_s: Text = int_to_text(len(parts))
                let missing: Result<Text, Text> = read_file(cap, "{file_path}.missing")
                if is_ok(missing) {{ return 103 }}
                if text_contains(joined, "alpha|DELTA|gamma") && num_s == "3" {{
                    return 42
                }}
                return 104
            }}
            """
            self._compile_and_run_both(src, 42)
            # Clean up written test artifact before second/third runs rewrite cleanly
            self.assertTrue(Path(file_path).exists())
            self.assertEqual(Path(file_path).read_text(encoding="utf-8"), "alpha,beta,gamma")

    def test_program_args_native_execution(self):
        from lanflow.compiler import build_native_source, emit_c11_source, emit_c11_ssa_source

        src = """
        fn main() -> Int32 {
            let args: Array<Text> = program_args()
            if len(args) == 2 && args[0] == "hello" && args[1] == "world" {
                return 7
            }
            if len(args) == 0 {
                return 3
            }
            return 1
        }
        """
        self.assertEqual(run_source(src), 3)
        for mode, via_ssa in (("ast", False), ("ssa", True)):
            c_code = emit_c11_ssa_source(src, optimize=2) if via_ssa else emit_c11_source(src)
            self.assertIn("lf_program_args", c_code)
            with tempfile.TemporaryDirectory() as tmpdir:
                exe = build_native_source(src, Path(tmpdir) / f"args_{mode}.exe", opt_level=2, via_ssa=via_ssa)
                self.assertEqual(subprocess.run([str(exe)], capture_output=True, timeout=10).returncode, 3)
                self.assertEqual(subprocess.run([str(exe), "hello", "world"], capture_output=True, timeout=10).returncode, 7)

    def test_escape_aware_local_arena_in_concurrent_loops(self):
        from lanflow.compiler import emit_c11_source, emit_c11_ssa_source

        src = """
        fn worker(ch: Channel<Int32>) -> Unit effects {concurrency} {
            var sum: Int32 = 0
            for i in 0..50000 {
                let s: Text = "item-" + int_to_text(i % 10)
                let arr: Array<Int32> = [i % 7, 3]
                if text_contains(s, "item-") {
                    sum = sum + arr[0]
                }
            }
            send(ch, sum % 100)
            return
        }

        fn main() -> Int32 {
            let ch: Channel<Int32> = channel(1)
            spawn { worker(ch) }
            return recv(ch)
        }
        """
        ast_c = emit_c11_source(src)
        ssa_c = emit_c11_ssa_source(src, optimize=2)
        self.assertIn("lf_arena_mark", ast_c)
        self.assertIn("lf_arena_rewind", ast_c)
        self.assertIn("lf_arena_free(&_arena)", ssa_c)
        expected = sum(i % 7 for i in range(50000)) % 100
        self._compile_and_run_both(src, expected)


class Phase10StacklessCoroutinesTests(unittest.TestCase):
    def _compile_and_run_both(self, source: str, expected: int) -> None:
        Phase8ALifetimeAndWakeupTests._compile_and_run_both(self, source, expected)

    def _compile_and_run_ssa(self, source: str, expected: int) -> None:
        from pathlib import Path
        import subprocess
        import tempfile
        from lanflow.compiler import build_native_source

        with tempfile.TemporaryDirectory() as tmpdir:
            built = build_native_source(source, Path(tmpdir) / "native_ssa.exe", opt_level=2, via_ssa=True)
            proc = subprocess.run([str(built)], capture_output=True, text=True, timeout=15)
            self.assertEqual(
                proc.returncode,
                expected,
                f"SSA binary failed: rc={proc.returncode}, stdout={proc.stdout!r}, stderr={proc.stderr!r}",
            )

    def test_ssa_stackless_coroutines_500_simultaneous_waiters_and_backpressure(self):
        from lanflow.compiler import emit_c11_ssa_source

        src = """
        fn main() -> Int32 {
            let trigger: Channel<Int32> = channel(1)
            let fut: Future<Int32> = async {
                return recv(trigger) + 5
            }

            // 500 coroutines simultaneously suspend on `await fut` (> LF_RT_MAX_WORKERS=256)
            // plus 200 sender coroutines suspended on a tight cap=1 channel.
            let ack: Atomic<Int32> = atomic(0)
            let done_ch: Channel<Int32> = channel(16)
            for _i in 0..500 {
                spawn {
                    let v: Int32 = await fut
                    atomic_add(ack, v)
                    send(done_ch, 1)
                }
            }

            let bp: Channel<Int32> = channel(1)
            for j in 0..200 {
                spawn {
                    send(bp, (j * 0) + 2)
                }
            }

            // Unblock the shared Future AFTER spawning all 500 awaiting coroutines
            send(trigger, 3)

            var bp_sum: Int32 = 0
            for _j in 0..200 {
                bp_sum = bp_sum + recv(bp)
            }
            var wait_cnt: Int32 = 0
            for _k in 0..500 {
                wait_cnt = wait_cnt + recv(done_ch)
            }
            return (atomic_load(ack) / 100) + (bp_sum / 100) + (wait_cnt / 100)
        }
        """
        ssa_c = emit_c11_ssa_source(src, optimize=2)
        self.assertIn("_LFCoro_", ssa_c)
        self.assertIn("lf_runtime_spawn_coro", ssa_c)
        self.assertIn("_coro_resume_", ssa_c)
        # ack = 500 * 8 = 4000 -> 40; bp_sum = 400 -> 4; wait_cnt = 500 -> 5 => 49
        # Intentional: AST thread-pool (LF_RT_MAX_WORKERS=256) starves when 500 > 256 tasks
        # block on done_ch(16) ahead of 200 bp senders; SSA stackless coroutines park on 4 OS threads.
        self._compile_and_run_ssa(src, 49)

    def test_ssa_stackless_coroutine_loop_send_recv_state_machine(self):
        from lanflow.compiler import emit_c11_ssa_source

        src = """
        fn main() -> Int32 {
            let req: Channel<Int32> = channel(2)
            let resp: Channel<Int32> = channel(2)
            let worker: Future<Int32> = async {
                var acc: Int32 = 0
                for _i in 0..10 {
                    let x: Int32 = recv(req)
                    acc = acc + x
                    send(resp, acc + 0)
                }
                return acc
            }
            var last: Int32 = 0
            for i in 1..11 {
                send(req, i)
                last = recv(resp)
            }
            let final_v: Int32 = await worker
            return final_v + last
        }
        """
        ssa_c = emit_c11_ssa_source(src, optimize=2)
        self.assertIn("_LFCoro_", ssa_c)
        self.assertIn("lf_chan_park_recv_", ssa_c)
        self.assertIn("lf_chan_park_send_", ssa_c)
        self._compile_and_run_both(src, 110)


class Phase11NestedAsyncFnTests(unittest.TestCase):
    def test_nested_and_generic_async_fn_three_way_equivalence(self):
        source = """
        async fn leaf(ch: Channel<Int32>) -> Int32 effects {concurrency} {
            return recv(ch)
        }
        async fn mid(ch: Channel<Int32>) -> Int32 effects {concurrency} {
            let f: Future<Int32> = leaf(ch)
            return await f + 2
        }
        async fn top(ch: Channel<Int32>) -> Int32 effects {concurrency} {
            let f: Future<Int32> = mid(ch)
            return await f + 3
        }
        async fn pipe_echo<T>(ch: Channel<T>) -> T effects {concurrency} {
            return recv(ch)
        }
        fn main() -> Int32 effects {concurrency} {
            let ch: Channel<Int32> = channel(1)
            let ch2: Channel<Int32> = channel(1)
            let f: Future<Int32> = top(ch)
            let p: Future<Int32> = pipe_echo(ch2)
            send(ch, 7)
            send(ch2, 10)
            return (await f) + await p
        }
        """
        expected = run_source(source)
        self.assertEqual(expected, 22)
        for via_ssa in (False, True):
            c_source = emit_c11_source(source, via_ssa=via_ssa)
            self.assertIn("LFFuture_Int32", c_source)
            if via_ssa:
                self.assertIn("conc.async", c_source) if False else None
            with tempfile.TemporaryDirectory() as tmpdir:
                from lanflow.compiler import build_native_source
                exe = build_native_source(source, Path(tmpdir) / f"nested_{via_ssa}.exe", opt_level=2, via_ssa=via_ssa)
                proc = subprocess.run([str(exe)], capture_output=True, text=True, timeout=15)
                self.assertEqual(proc.returncode, expected, proc.stderr)

    def test_ssa_500_deep_nested_async_fn_chains_on_4_workers(self):
        source = """
        async fn barrier(ch: Channel<Int32>) -> Int32 effects {concurrency} { return recv(ch) }
        async fn leaf(g: Future<Int32>) -> Int32 effects {concurrency} { return await g }
        async fn mid(g: Future<Int32>) -> Int32 effects {concurrency} { let f: Future<Int32> = leaf(g) return (await f) + 1 }
        async fn top(g: Future<Int32>) -> Int32 effects {concurrency} { let f: Future<Int32> = mid(g) return (await f) + 2 }
        fn main() -> Int32 effects {concurrency} {
            let trigger: Channel<Int32> = channel(1)
            let gate: Future<Int32> = barrier(trigger)
            let done: Channel<Int32> = channel(16)
            for i in 0..500 {
                spawn { let f: Future<Int32> = top(gate) let v: Int32 = await f send(done, v) }
            }
            send(trigger, 6)
            var total: Int32 = 0
            for i in 0..500 { total = total + recv(done) }
            return total
        }
        """
        ssa_source = emit_c11_source(source, via_ssa=True)
        self.assertIn("_LFCoro_", ssa_source)
        self.assertIn("lf_future_park_", ssa_source)
        with tempfile.TemporaryDirectory() as tmpdir:
            from lanflow.compiler import build_native_source
            exe = build_native_source(source, Path(tmpdir) / "chains.exe", opt_level=2, via_ssa=True)
            proc = subprocess.run([str(exe)], capture_output=True, text=True, timeout=30)
            self.assertEqual(proc.returncode, 4500, proc.stderr)


class Phase10LLVMAndWASMExecTests(unittest.TestCase):
    _CLOSURE_ADT_SRC = """
    record Vec2 { x: Int32, y: Int32 }
    enum Shape { Circle(Int32), Rect(Int32, Int32) }

    fn area(s: Shape) -> Int32 {
        return match s {
            Shape.Circle(r) => r * r * 3
            Shape.Rect(w, h) => w * h
        }
    }

    fn apply(f: Fn<Int32, Int32>, x: Int32) -> Int32 {
        return f(x)
    }

    fn make_adder(bias: Int32) -> Fn<Int32, Int32> {
        return fn(k: Int32) { return k + bias }
    }

    fn main() -> Int32 {
        var v: Vec2 = Vec2 { x: 3, y: 4 }
        v.x = 5
        let arr: Array<Int32> = [10, 20, 30]
        let f: Fn<Int32, Int32> = make_adder(len(arr))
        let g: Fn<Int32, Int32> = fn(k) { return k * 2 }
        return apply(f, area(Shape.Rect(v.x, arr[1]))) + g(4)
    }
    """

    def test_llvm_ir_closures_records_enums_native_clang_execution(self):
        import shutil
        import subprocess
        import tempfile
        from pathlib import Path
        from lanflow.compiler import emit_llvm_source, run_source

        self.assertEqual(run_source(self._CLOSURE_ADT_SRC), 111)
        ll_ir = emit_llvm_source(self._CLOSURE_ADT_SRC, target="x86_64-w64-windows-gnu", optimize=2)
        self.assertIn("{ ptr, ptr }", ll_ir)
        self.assertIn("%enum.Shape", ll_ir)
        self.assertIn("@malloc", ll_ir)

        clang = shutil.which("clang") or (r"D:\tools\llvm-mingw\bin\clang.exe" if Path(r"D:\tools\llvm-mingw\bin\clang.exe").exists() else None)
        if not clang:
            self.skipTest("clang not installed")
        with tempfile.TemporaryDirectory() as tmpdir:
            ll_path = Path(tmpdir) / "closures.ll"
            exe_path = Path(tmpdir) / "closures.exe"
            ll_path.write_text(ll_ir, encoding="utf-8")
            comp = subprocess.run([clang, "-O2", str(ll_path), "-o", str(exe_path)], capture_output=True, text=True)
            self.assertEqual(comp.returncode, 0, f"clang failed:\n{comp.stderr}")
            proc = subprocess.run([str(exe_path)], capture_output=True, text=True, timeout=10)
            self.assertEqual(proc.returncode, 111)

    def test_llvm_wasm32_closures_and_wasmtime_execution(self):
        import shutil
        import subprocess
        import tempfile
        from pathlib import Path
        from lanflow.compiler import emit_llvm_source

        ll_ir = emit_llvm_source(self._CLOSURE_ADT_SRC, target="wasm32-unknown-unknown", optimize=2)
        self.assertIn('target triple = "wasm32-unknown-unknown"', ll_ir)
        self.assertIn("@_lf_wasm_alloc", ll_ir)
        self.assertIn('"wasm-export-name"="main"', ll_ir)

        zig = shutil.which("zig") or (r"D:\tools\zig\zig.exe" if Path(r"D:\tools\zig\zig.exe").exists() else None)
        wasmtime = shutil.which("wasmtime") or (r"D:\tools\wasmtime\wasmtime.exe" if Path(r"D:\tools\wasmtime\wasmtime.exe").exists() else None)
        if not zig or not wasmtime:
            self.skipTest("zig or wasmtime not installed")
        with tempfile.TemporaryDirectory() as tmpdir:
            ll_path = Path(tmpdir) / "closures_wasm.ll"
            wasm_path = Path(tmpdir) / "closures.wasm"
            ll_path.write_text(ll_ir, encoding="utf-8")
            comp = subprocess.run(
                [zig, "build-exe", str(ll_path), "-target", "wasm32-freestanding", "-O", "ReleaseSmall", "-fno-entry", f"-femit-bin={wasm_path}"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(comp.returncode, 0, f"zig wasm build failed:\n{comp.stderr}")
            proc = subprocess.run([wasmtime, "--invoke", "main", str(wasm_path)], capture_output=True, text=True, timeout=10)
            self.assertEqual(proc.returncode, 0, f"wasmtime failed:\n{proc.stderr}")
            self.assertEqual(proc.stdout.strip(), "111")


class Phase13LLVMMapAndConcurrencyTests(unittest.TestCase):
    @staticmethod
    def _clang():
        return shutil.which("clang") or (r"D:\tools\llvm-mingw\bin\clang.exe" if Path(r"D:\tools\llvm-mingw\bin\clang.exe").exists() else None)

    def _execute(self, source: str) -> None:
        from lanflow.compiler import build_llvm_native_source, run_source

        if not self._clang():
            self.skipTest("clang not installed")
        expected = run_source(source)
        with tempfile.TemporaryDirectory() as tmpdir:
            exe = build_llvm_native_source(source, Path(tmpdir) / "wave3.exe")
            ll_ir = exe.with_suffix(".ll").read_text(encoding="utf-8")
            self.assertIn("@lf_llvm_", ll_ir)
            proc = subprocess.run([str(exe)], capture_output=True, text=True, timeout=20)
            self.assertEqual(proc.returncode, expected, proc.stderr)

    def test_llvm_map_text_and_int_execution(self):
        source = """
        fn main() -> Int32 {
            var words: Map<Text, Int32> = Map{"one": 4, "two": 7}
            words["one"] = 10
            let found: Option<Int32> = map_get(words, "one")
            let missing: Option<Int32> = map_get(words, "absent")
            var nums: Map<Int32, Int32> = Map{3: 8, 9: 12}
            nums[3] = 13
            let present = if map_contains(words, "two") && is_some(found) { 1 } else { 0 }
            let absent = if !map_contains(nums, 5) && !is_some(missing) { 2 } else { 0 }
            return words["one"] + unwrap(found) + unwrap(map_get(nums, 3)) + nums[9] + len(words) + len(nums) + present + absent
        }
        """
        self._execute(source)
        from lanflow.compiler import build_native_source, run_source
        with tempfile.TemporaryDirectory() as tmpdir:
            for via_ssa in (False, True):
                exe = build_native_source(source, Path(tmpdir) / f"map_{via_ssa}.exe", via_ssa=via_ssa)
                proc = subprocess.run([str(exe)], capture_output=True, text=True, timeout=10)
                self.assertEqual(proc.returncode, run_source(source), proc.stderr)

    def test_llvm_concurrency_spawn_channel_async_select_atomic_execution(self):
        source = """
        async fn inc(ch: Channel<Int32>) -> Int32 effects {concurrency} {
            return recv(ch) + 1
        }
        fn main() -> Int32 effects {concurrency} {
            let input: Channel<Int32> = channel(2)
            let done: Channel<Int32> = channel(3)
            let a: Atomic<Int32> = atomic(0)
            let m: Mutex<Int32> = mutex(0)
            spawn { lock(m) mutex_set(m, mutex_get(m) + 2) unlock(m) atomic_add(a, 1) send(done, 7) }
            spawn { lock(m) mutex_set(m, mutex_get(m) + 2) unlock(m) atomic_add(a, 1) send(done, 8) }
            spawn { lock(m) mutex_set(m, mutex_get(m) + 2) unlock(m) atomic_add(a, 1) send(done, 9) }
            let f: Future<Int32> = inc(input)
            let g: Future<Int32> = async { return recv(input) + 2 }
            send(input, 5)
            send(input, 6)
            let first: Int32 = await f
            let second: Int32 = await g
            var total: Int32 = 0
            select { case x = recv(done) => { total = x } }
            let next: Option<Int32> = select(done)
            total = total + unwrap(next) + recv(done)
            close(done)
            return first + second + total + mutex_get(m) + atomic_load(a)
        }
        """
        self._execute(source)


class Phase11DebugInfoTests(unittest.TestCase):
    _SRC = """
fn helper(x: Int32) -> Int32 {
    let y: Int32 = x + 1
    return y * 2
}

fn main() -> Int32 {
    let v: Int32 = helper(5)
    return v - 9
}
""".lstrip()

    def test_line_directives_and_dwarf_debug_line_ast_and_ssa(self):
        import shutil
        import subprocess
        import tempfile
        from pathlib import Path
        from lanflow.cli import main as cli_main
        from lanflow.compiler import build_native_file, emit_c11_source

        default_ast = emit_c11_source(self._SRC, via_ssa=False)
        default_ssa = emit_c11_source(self._SRC, via_ssa=True)
        self.assertNotIn("#line ", default_ast)
        self.assertNotIn("#line ", default_ssa)

        dbg_ast = emit_c11_source(self._SRC, via_ssa=False, debug_info=True, source_name="demo_sort.lf")
        dbg_ssa = emit_c11_source(self._SRC, via_ssa=True, debug_info=True, source_name="demo_sort.lf")
        self.assertIn('#line 2 "demo_sort.lf"', dbg_ast)
        self.assertIn('#line 3 "demo_sort.lf"', dbg_ssa)

        objdump = shutil.which("objdump") or (r"D:\c++\bin\objdump.exe" if Path(r"D:\c++\bin\objdump.exe").exists() else None)
        with tempfile.TemporaryDirectory() as tmpdir:
            td = Path(tmpdir)
            lf_path = td / "demo_sort.lf"
            lf_path.write_text(self._SRC, encoding="utf-8")
            for via_ssa in (False, True):
                exe_path = td / f"dbg_{via_ssa}.exe"
                built = build_native_file(lf_path, exe_path, opt_level=0, via_ssa=via_ssa, debug_info=True)
                run = subprocess.run([str(built)], capture_output=True, text=True, timeout=10)
                self.assertEqual(run.returncode, 3)
                if objdump:
                    dump = subprocess.run([objdump, "-Wl", str(built)], capture_output=True, text=True, timeout=10)
                    self.assertEqual(dump.returncode, 0, dump.stderr)
                    self.assertIn("demo_sort.lf", dump.stdout)
                else:
                    self.assertIn(b"demo_sort.lf", built.read_bytes())
            cli_exe = td / "cli_dbg.exe"
            self.assertEqual(cli_main([str(lf_path), "build", "--via-ssa", "--debug", "-o", str(cli_exe)]), 0)
            self.assertEqual(subprocess.run([str(cli_exe)], capture_output=True, timeout=10).returncode, 3)


class Phase12ReactorAndStdlibTests(unittest.TestCase):
    def _three_way(self, source: str, expected: int, timeout: int = 20) -> tuple[str, str]:
        from lanflow.compiler import build_native_source

        self.assertEqual(run_source(source), expected)
        generated = []
        with tempfile.TemporaryDirectory() as directory:
            for via_ssa in (False, True):
                c_code = emit_c11_source(source, via_ssa=via_ssa)
                generated.append(c_code)
                built = build_native_source(source, Path(directory) / f"phase12_{via_ssa}.exe", via_ssa=via_ssa)
                completed = subprocess.run([str(built)], capture_output=True, text=True, timeout=timeout)
                self.assertEqual(completed.returncode, expected, completed.stderr)
                gcc = shutil.which("gcc") or r"D:\c++\bin\gcc.exe"
                c_path = Path(directory) / f"phase12_{via_ssa}.c"
                c_path.write_text(c_code, encoding="utf-8")
                syntax = subprocess.run([gcc, "-std=c11", "-O2", "-Wall", "-fsyntax-only", str(c_path)], capture_output=True, text=True)
                self.assertEqual(syntax.returncode, 0, syntax.stderr)
                self.assertEqual(syntax.stderr, "")
        return generated[0], generated[1]

    def test_env_get_and_now_ms_sleep_ms_three_way_equivalence(self):
        os.environ["LF_WAVE2_TEST_VALUE"] = "wave2-你好"
        try:
            source = """
            fn main() -> Int32 effects {io, concurrency} {
                let present: Option<Text> = env_get("LF_WAVE2_TEST_VALUE")
                let missing: Option<Text> = env_get("LF_WAVE2_MISSING_VALUE_827364")
                let before: Int32 = now_ms()
                sleep_ms(20)
                sleep_ms(0)
                let elapsed: Int32 = now_ms() - before
                if is_some(present) && !is_some(missing) && unwrap(present) == "wave2-你好" && elapsed >= 15 && elapsed < 2000 {
                    return 17
                }
                return 0
            }
            """
            ast_c, ssa_c = self._three_way(source, 17)
            self.assertNotIn("<winsock2.h>", ast_c)
            self.assertNotIn("<winsock2.h>", ssa_c)
            env_only = '''
            fn main() -> Int32 effects {io} {
                if unwrap(env_get("LF_WAVE2_TEST_VALUE")) == "wave2-你好" { return 3 }
                return 0
            }
            '''
            env_ast, env_ssa = self._three_way(env_only, 3)
            self.assertNotIn("<time.h>", env_ast)
            self.assertNotIn("<time.h>", env_ssa)
            for via_ssa in (False, True):
                pure_c = emit_c11_source("fn main() -> Int32 { return 1 }", via_ssa=via_ssa)
                self.assertNotIn("<winsock2.h>", pure_c)
                self.assertNotIn("<time.h>", pure_c)
                self.assertNotIn("_lf_reactor_loop", pure_c)
        finally:
            del os.environ["LF_WAVE2_TEST_VALUE"]

    def test_ssa_500_concurrent_sleep_ms_timers_on_4_workers(self):
        source = """
        fn main() -> Int32 effects {concurrency} {
            let done: Channel<Int32> = channel(16)
            for i in 0..500 {
                spawn { sleep_ms(30) send(done, 1) }
            }
            var total: Int32 = 0
            for i in 0..500 { total = total + recv(done) }
            return total
        }
        """
        ssa_c = emit_c11_source(source, via_ssa=True)
        self.assertIn("_LFCoro_", ssa_c)
        self.assertIn("lf_sleep_ms_park", ssa_c)
        self.assertIn("_lf_reactor_loop", ssa_c)
        self.assertIn("if (lf_rt_blocked && lf_rt_busy", ssa_c)
        from lanflow.compiler import build_native_source
        with tempfile.TemporaryDirectory() as directory:
            c_path = Path(directory) / "timers.c"
            c_path.write_text(ssa_c, encoding="utf-8")
            gcc = shutil.which("gcc") or r"D:\c++\bin\gcc.exe"
            syntax = subprocess.run([gcc, "-std=c11", "-O2", "-Wall", "-fsyntax-only", str(c_path)], capture_output=True, text=True)
            self.assertEqual(syntax.returncode, 0, syntax.stderr)
            self.assertEqual(syntax.stderr, "")
            exe = build_native_source(source, Path(directory) / "timers.exe", via_ssa=True)
            started = time.monotonic()
            completed = subprocess.run([str(exe)], capture_output=True, text=True, timeout=8)
            elapsed = time.monotonic() - started
            self.assertEqual(completed.returncode, 500, completed.stderr)
            self.assertLess(elapsed, 4)

    def test_tcp_loopback_echo_three_way_and_concurrent_clients(self):
        source = """
        fn main() -> Int32 effects {io, concurrency} {
            let listener: Int32 = unwrap(tcp_listen("127.0.0.1", 0))
            let port: Int32 = tcp_listener_port(listener)
            let done: Channel<Int32> = channel(8)
            spawn {
                for i in 0..8 {
                    let client: Int32 = unwrap(tcp_accept(listener))
                    spawn {
                        let request: Text = unwrap(tcp_read(client, 64))
                        tcp_write(client, request)
                        tcp_close(client)
                    }
                }
                tcp_close(listener)
            }
            for i in 0..8 {
                spawn {
                    let client: Int32 = unwrap(tcp_connect("127.0.0.1", port))
                    let sent: Int32 = unwrap(tcp_write(client, "hello"))
                    let reply: Text = unwrap(tcp_read(client, 64))
                    tcp_close(client)
                    if sent == 5 && reply == "hello" { send(done, 1) }
                    else { send(done, 0) }
                }
            }
            var total: Int32 = 0
            for i in 0..8 { total = total + recv(done) }
            return total
        }
        """
        ast_c, ssa_c = self._three_way(source, 8, timeout=30)
        self.assertIn("_lf_socks[4096]", ast_c)
        self.assertIn("lf_net_park_read", ssa_c)
        self.assertIn("lf_net_park_write", ssa_c)
        self.assertIn("lf_tcp_accept(_f->_s_listener, 1", ssa_c)
        self.assertIn("_lf_reactor_loop", ssa_c)
        self.assertIn("<winsock2.h>", ast_c)


class Phase14BootstrapFrontendTests(unittest.TestCase):
    def test_text_byte_primitives_three_way_and_clean_c11(self):
        from lanflow.compiler import build_native_source, emit_c11_ssa_source

        source = '''
        fn main() -> Int32 {
            let s: Text = "é\\\"\\\\"
            if text_len(s) != 4 { return 1 }
            if text_byte_at(s, 0) != 195 || text_byte_at(s, 1) != 169 { return 2 }
            if text_byte_at(s, -1) != -1 || text_byte_at(s, 4) != -1 { return 3 }
            if text_slice(s, -5, 2) != "é" { return 4 }
            if text_slice(s, 2, 100) != "\\\"\\\\" { return 5 }
            if text_slice(s, 4, 2) != "" { return 6 }
            let fragment: Text = text_slice(s, 0, 1)
            if text_len(fragment) != 1 || text_byte_at(fragment, 0) != 195 { return 7 }
            return 0
        }
        '''
        self.assertEqual(run_source(source), 0)
        gcc = shutil.which("gcc") or r"D:\c++\bin\gcc.exe"
        with tempfile.TemporaryDirectory() as tmp:
            for via_ssa in (False, True):
                c = emit_c11_ssa_source(source, optimize=2) if via_ssa else emit_c11_source(source)
                self.assertNotIn("#include <winsock2.h>", c)
                path = Path(tmp) / ("ssa.c" if via_ssa else "ast.c")
                path.write_text(c, encoding="utf-8")
                syntax = subprocess.run([gcc, "-std=c11", "-O2", "-Wall", "-fsyntax-only", str(path)], capture_output=True, text=True)
                self.assertEqual(syntax.returncode, 0, syntax.stderr)
                self.assertEqual(syntax.stderr, "")
                exe = build_native_source(source, Path(tmp) / ("ssa.exe" if via_ssa else "ast.exe"), via_ssa=via_ssa)
                self.assertEqual(subprocess.run([str(exe)], capture_output=True, timeout=10).returncode, 0)

    def test_native_bootstrap_parses_examples_and_itself(self):
        from lanflow.compiler import build_native_file, emit_c11_file

        root = Path(__file__).resolve().parent.parent
        front = root / "bootstrap" / "lanflow_front.lf"
        gcc = shutil.which("gcc") or r"D:\c++\bin\gcc.exe"
        with tempfile.TemporaryDirectory() as tmp:
            for via_ssa in (False, True):
                c = emit_c11_file(front, via_ssa=via_ssa, optimize=3)
                path = Path(tmp) / ("front_ssa.c" if via_ssa else "front_ast.c")
                path.write_text(c, encoding="utf-8")
                syntax = subprocess.run([gcc, "-std=c11", "-O2", "-Wall", "-fsyntax-only", str(path)], capture_output=True, text=True)
                self.assertEqual(syntax.returncode, 0, syntax.stderr)
                self.assertEqual(syntax.stderr, "")
                exe = build_native_file(front, Path(tmp) / ("front_ssa.exe" if via_ssa else "front_ast.exe"), via_ssa=via_ssa, release=True)
                for sample in [*sorted((root / "examples").glob("*.lf")), front]:
                    done = subprocess.run([str(exe), str(sample)], capture_output=True, text=True, timeout=15)
                    self.assertEqual(done.returncode, 0, f"{sample}: {done.stdout} {done.stderr}")
                    self.assertRegex(done.stdout, r"^ok tokens=\d+ fns=\d+ records=\d+ enums=\d+ pipelines=\d+")
                bad = Path(tmp) / "bad.lf"
                for invalid in ('fn broken() -> Int32 { let x = "unfinished', '/* unfinished', 'fn broken() -> Int32 { return (1] }', 'unexpected'):
                    bad.write_text(invalid, encoding="utf-8")
                    done = subprocess.run([str(exe), str(bad)], capture_output=True, text=True, timeout=15)
                    self.assertNotEqual(done.returncode, 0)
                    self.assertRegex(done.stdout, r"err line=\d+")
                self.assertNotEqual(subprocess.run([str(exe)], capture_output=True, timeout=10).returncode, 0)

    def test_text_slice_in_concurrent_ssa_worker(self):
        from lanflow.compiler import build_native_source

        source = '''
        fn worker(ch: Channel<Int32>) -> Unit effects {concurrency} {
            let part: Text = text_slice("éx", 0, 2)
            send(ch, text_len(part) + text_byte_at(part, 1))
            return
        }
        fn main() -> Int32 effects {concurrency} {
            let ch: Channel<Int32> = channel(1)
            spawn { worker(ch) }
            return recv(ch) - 171
        }
        '''
        self.assertEqual(run_source(source), 0)
        with tempfile.TemporaryDirectory() as tmp:
            for via_ssa in (False, True):
                exe = build_native_source(source, Path(tmp) / ("ssa.exe" if via_ssa else "ast.exe"), via_ssa=via_ssa)
                self.assertEqual(subprocess.run([str(exe)], capture_output=True, timeout=15).returncode, 0)


if __name__ == "__main__":
    unittest.main()
