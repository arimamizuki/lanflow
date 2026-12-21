import pytest

from bootstrap.width_cases import cases, zero_cases
from lanflow.compiler import run_file, run_source


@pytest.mark.parametrize("case", [c for bits in (8, 16, 32, 64) for c in cases(bits)], ids=lambda c: c.name)
def test_unsigned_cases(case, tmp_path, capsys):
    for name, source in case.modules:
        (tmp_path / (name + ".lf")).write_text(source, encoding="utf8")
    path = tmp_path / "input.lf"
    path.write_text(case.source, encoding="utf8")
    assert run_file(path) == case.status
    assert capsys.readouterr().out == case.stdout


@pytest.mark.parametrize("case", list(zero_cases()), ids=lambda c: c.name)
def test_unsigned_division_by_zero(case):
    with pytest.raises(ZeroDivisionError):
        run_source(case.source)
