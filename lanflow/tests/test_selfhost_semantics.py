from pathlib import Path

from lanflow.compiler import run_source
from lanflow.numeric import saturating_i32


def test_record_literal_first_field_after_newline(capsys):
    from bootstrap.check_direct import HERE, cases
    case = next(c for c in cases(HERE / "semantic_edges.json", "codegen") if c.name == "multiline_record")
    assert run_source(case.source) == case.status
    assert capsys.readouterr().out == case.stdout


def test_direct_backend_regressions_on_interpreter(capsys):
    source = Path(__file__).resolve().parents[1] / "bootstrap" / "direct_regressions.lf"
    assert run_source(source.read_text(encoding="utf-8")) == 0
    assert capsys.readouterr().out.strip() == "42"


def test_uint32_fast_path():
    assert run_source("""fn main() -> Int32 {
        let u: UInt32 = 4294967295
        if u + 1 != 0 || u >> 32 != u { return 1 }
        return 42
    }""") == 42


def test_float_special_values():
    assert saturating_i32(float("nan")) == 0
    assert saturating_i32(float("inf")) == 2147483647
    assert saturating_i32(float("-inf")) == -2147483648
