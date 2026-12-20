"""Contract checks, structured diagnostics and common generated-code defects."""

import json

import pytest

from lanflow import compiler
from lanflow.audit import audit_file, audit_source
from lanflow.cli import main
from lanflow.errors import LanFlowError, diagnostic_to_dict, format_diagnostic_text
from lanflow.typesys import TypeChecker


PURE = "fn main() -> Int32 effects {} { return 0 }"
IO = "fn main() -> Int32 { print(1) return 0 }"
PIPE = """
stage first(out: Channel<Int32>) capacity 2 { print(1) }
stage last(inp: Channel<Int32>) capacity 4 effects {} { return }
pipeline flow { first -> last }
"""
METHOD = """
record Point { x: Int32 }
interface Show { fn show(self: Point) -> Int32 }
impl Show for Point {
    fn show(self: Point) -> Int32 effects {io} { print(self.x) return self.x }
}
fn main() -> Int32 effects {cpu} { let p = Point { x: 2 } return p.show() }
"""
CONFLICT = """
fn conflict() -> Int32 {
    var x = 1
    let a = &x
    let b = &mut x
    *b = 2
    return *a
}
"""


@pytest.mark.parametrize("operation", [
    "py_from(1)", "py_int(p)", "py_float(p)", "py_bool(p)", "py_text(p)", "py_len(p)",
    "p(1)", "p.sqrt(1)", "p.attr", "p[1]", "p[1] = 2", "p[1](2)", "math.sqrt(4)",
])
def test_python_boundary(operation):
    source = f"""py_import math
fn wrap(p: PyValue) -> Unit effects {{cpu}} {{ {operation} }}
{PURE}"""
    with pytest.raises(LanFlowError, match="effect ffi"):
        compiler.check_source(source)
    compiler.check_source(source.replace("{cpu}", "{ffi}"), strict_effects=True)


@pytest.mark.parametrize("operation", ["file_cap()", "program_args()"])
def test_io_capabilities(operation):
    with pytest.raises(LanFlowError, match="effect io"):
        compiler.check_source(PURE.replace("return", operation + " return"))


@pytest.mark.parametrize("declaration", ["effects {io}", ""])
def test_method_contract(declaration):
    source = METHOD.replace("effects {io}", declaration)
    report = audit_source(source)
    assert report.verdict == "FAIL"
    rows = {r["name"]: r for r in report.contracts}
    assert rows["Point.show"]["kind"] == "method"
    assert rows["main"]["inferred_effects"] == ["io"]
    assert rows["main"]["status"] == "VIOLATION"
    compiler.check_source(source.replace("{cpu}", "{io}"))


@pytest.mark.parametrize("clause", ["", "effects {io}"])
def test_pipeline_stage_effects(clause):
    source = PIPE.replace("capacity 2", "capacity 2 " + clause)
    source += "fn main() -> Int32 effects {concurrency} { flow() return 0 }"
    with pytest.raises(LanFlowError, match="effect io"):
        compiler.check_source(source)
    report = audit_source(source.replace("{concurrency}", "{concurrency, io}"))
    row = next(r for r in report.contracts if r["name"] == "main")
    assert row["inferred_effects"] == ["concurrency", "io"]
    assert report.pipelines == [dict(name="flow", stages=["first", "last"], edge_count=1,
                                     feedback_edges=0, has_feedback=False, min_capacity=2,
                                     max_capacity=4, all_bounded=True)]


def test_recursive_fixed_point():
    source = """
fn main() -> Int32 effects {} { return a() }
fn a() -> Int32 { return b() }
fn b() -> Int32 { print(2) return a() }
"""
    report = audit_source(source)
    assert report.verdict == "FAIL"
    assert all(row["inferred_effects"] == ["io"] for row in report.contracts)
    assert report.diagnostics[0]["line"] == 2


def test_strict_defaults():
    compiler.check_source(PURE, strict_effects=True)
    compiler.check_source(IO)
    compiler.check_source(IO.replace("Int32", "Int32 effects {io}"), strict_effects=True)
    compiler.check_source("async fn wait(f: Future<Int32>) -> Int32 { return await f }\n" + PURE,
                          strict_effects=True)
    for source in (IO, PIPE + PURE, METHOD.replace("effects {io}", "").replace("{cpu}", "{io}")):
        with pytest.raises(LanFlowError, match="effect io"):
            compiler.check_source(source, strict_effects=True)


@pytest.mark.parametrize("api", ["run", "emit_c11", "emit_c11_ssa", "emit_ssa", "emit_llvm", "build_native"])
def test_strict_compiler_entry_points(api, tmp_path):
    path = tmp_path / "app.lf"
    path.write_text(IO)
    for suffix, arg in [("source", IO), ("file", path)]:
        kwargs = {"output_path": tmp_path / "app.exe"} if api == "build_native" else {}
        with pytest.raises(LanFlowError, match="effect io"):
            getattr(compiler, api + "_" + suffix)(arg, strict_effects=True, **kwargs)


def test_diagnostic_compatibility_and_collection():
    source = """fn bad() -> Int32 { return false }
fn other() -> Unit { let x = 1 x = 2 }
fn main() -> Int32 { return comptime print(1) }"""
    errors = TypeChecker(compiler.parse_source(source)).collect_errors()
    assert [(e.code, e.category) for e in errors] == [
        ("LF-E101", "type"), ("LF-E103", "mutability"), ("LF-E202", "comptime")]
    err = errors[0]
    assert str(err) == f"1:{err.span.column}: {err.message}"
    assert str(LanFlowError("bad")) == "bad"
    text = format_diagnostic_text(err, source, "demo.lf")
    assert all(part in text for part in ("error:", "LF-E101", "--> demo.lf:1:", "return false", "^", "= hint:"))
    assert diagnostic_to_dict(err, source)["snippet"] == source.splitlines()[0]


def test_inventory_and_memory():
    source = """py_import math as m
extern "C" fn external(x: Int32) -> Int32
fn main() -> Int32 effects {} { let x = 1 let r = &x return *r }"""
    report = audit_source(source)
    assert report.verdict == "WARN"
    assert report.py_imports == [dict(module="math", alias="m", line=1)]
    assert report.externs == [dict(name="external", abi="C", line=2)]
    assert report.memory == dict(total_borrows=1, per_function={"main": 1},
                                 violation_count=0, memory_safe=True)
    assert report.contracts[0]["declared_effects"] == []
    assert report.render_text().isascii()


@pytest.mark.parametrize("command", ["audit", "check"])
@pytest.mark.parametrize("first", [True, False])
def test_cli(command, first, tmp_path, capsys):
    path = tmp_path / "demo.lf"
    args = [command, str(path)] if first else [str(path), command]
    for source, strict, verdict in [(PURE, False, "PASS"), (IO, False, "WARN"),
                                     (IO, True, "FAIL"), ("fn ?", False, "FAIL")]:
        path.write_text(source)
        flags = ["--strict-effects"] if strict else []
        assert main(args + flags + ["--json"]) == int(verdict == "FAIL")
        data = json.loads(capsys.readouterr().out)
        assert data["strict_effects"] == strict
        assert data["error_count"] == len(data["diagnostics"]) == int(verdict == "FAIL")
        if command == "audit":
            assert data == audit_file(path, strict_effects=strict).to_dict()
            assert data["verdict"] == verdict
        else:
            assert data["ok"] == (verdict != "FAIL")
        if strict:
            assert "effects {io}" in data["diagnostics"][0]["hint"]
        if source == "fn ?":
            assert data["diagnostics"][0]["code"] == "LF-E001"
        assert main(args + flags) == int(verdict == "FAIL")
        text = capsys.readouterr().out
        if command == "audit":
            assert "Verdict: " + verdict in text
        if verdict == "FAIL":
            assert "error:" in text


class TestCommonDefectInterception:
    def test_incomplete_match(self):
        report = audit_source("""
enum State { Ready, Failed }
fn main() -> Int32 {
    let s = State.Ready
    match s { State.Ready => { return 1 } }
    return 0
}""")
        assert report.diagnostics[0]["code"] == "LF-E102"
        assert "Failed" in report.diagnostics[0]["hint"]

    def test_hidden_io_and_ffi(self):
        report = audit_source("""
fn helper() -> Unit { print(1) py_from(1) }
fn main() -> Int32 effects {cpu} { helper() return 0 }
""")
        assert {d["code"] for d in report.diagnostics} == {"LF-E201"}
        assert report.contracts[1]["inferred_effects"] == ["ffi", "io"]

    def test_async_escape(self):
        source = "fn main() -> Int32 effects {cpu} { return await async { print(1) return 0 } }"
        with pytest.raises(LanFlowError, match="effect concurrency"):
            compiler.check_source(source)
        with pytest.raises(LanFlowError, match="effect io"):
            compiler.check_source(source.replace("{cpu}", "{concurrency}"))
        compiler.check_source(source.replace("{cpu}", "{concurrency, io}"))

    def test_local_escape_and_aliasing(self):
        report = audit_source("fn bad() -> &Int32 { let x = 1 return &x }\n" + CONFLICT + PURE)
        assert {"LF-E301", "LF-E302"} <= {d["code"] for d in report.diagnostics}
        assert report.memory["violation_count"] >= 2
        assert not report.memory["memory_safe"]

    def test_capture_and_move(self):
        report = audit_source("""
fn race() -> Unit { var x = 1 spawn { x = 2 } }
fn main() -> Int32 {
    let ch: Channel<Int32> = channel(1)
    let x = 1
    send(ch, x)
    return x
}""")
        assert {d["code"] for d in report.diagnostics} == {"LF-E401", "LF-E303"}

    def test_pipeline_cycle(self):
        cycle = PIPE.replace("first -> last", "first -> last\nlast -> first") + PURE
        assert audit_source(cycle).diagnostics[0]["code"] == "LF-E402"
        fixed = audit_source(cycle.replace("last -> first", "feedback last -> first"))
        assert fixed.pipelines[0]["has_feedback"]
        assert fixed.verdict == "WARN"


def test_formatter_preserves_empty_contracts():
    from lanflow.formatter import format_source

    formatted = format_source(PIPE + PURE)
    assert formatted.count("effects {}") == 2
    assert audit_source(formatted).contracts[0]["declared_effects"] == []


def test_module_diagnostic_origin(tmp_path):
    helper = tmp_path / "helper.lf"
    helper.write_text("fn bad() -> Unit effects {} { print(1) }")
    path = tmp_path / "main.lf"
    path.write_text("import helper\n" + PURE)
    diagnostic, = audit_file(path).diagnostics
    assert diagnostic["file"] == str(helper)
    assert diagnostic["snippet"] == helper.read_text()


def test_cached_binary_cannot_bypass_strict_mode(tmp_path):
    from lanflow.cache import IncrementalCache

    cache = IncrementalCache(tmp_path / "cache")
    key = cache.make_key(source=IO, backend="ast")
    artifact = tmp_path / "app.exe"
    artifact.write_bytes(b"cached")
    cache.put_binary(key, artifact)
    with pytest.raises(LanFlowError, match="effect io"):
        compiler.build_native_source(IO, tmp_path / "out.exe", cache=cache, strict_effects=True)


def test_async_method_and_await_require_concurrency():
    source = """
record Point { x: Int32 }
impl Point { async fn read(self: Point) -> Int32 { return self.x } }
fn main() -> Int32 effects {} { let p = Point { x: 1 } let f = p.read() return 0 }
"""
    with pytest.raises(LanFlowError, match="effect concurrency"):
        compiler.check_source(source)
    with pytest.raises(LanFlowError, match="effect concurrency"):
        compiler.check_source("fn wait(f: Future<Int32>) -> Int32 effects {} { return await f }\n" + PURE)


@pytest.mark.parametrize("broken", [
    PIPE.replace("capacity 2", "capacity 0"),
    PIPE.replace("inp: Channel<Int32>", "inp: Channel<Text>"),
])
def test_invalid_pipeline(broken):
    report = audit_source(broken + "fn main() -> Int32 { flow() return 0 }")
    assert report.diagnostics[0]["code"] == "LF-E402"
