"""Regression cases shared with the self-hosted compiler."""
import pytest

from bootstrap.check_direct import HERE, cases, prepare
from lanflow.compiler import check_file, run_file
from lanflow.monomorph import monomorphize_program


EDGES = {c.name: c for c in cases(HERE / "semantic_edges.json", "codegen")}


@pytest.mark.parametrize("name", [
    "async_interface_snapshot", "async_interface_order", "async_interface_error",
    "generic_module_recursion", "returned_generic_closure", "generic_key_collision",
    "closure_capture_time", "async_capture_time", "async_propagate_error",
])
def test_methods_and_specializations(name, tmp_path, capsys):
    case = EDGES[name]
    path = tmp_path / prepare(case, tmp_path)
    assert run_file(path) == case.status
    assert capsys.readouterr().out == case.stdout


@pytest.mark.parametrize("name,prefix,count", [
    ("generic_module_recursion", "recurse__", 3),
    ("returned_generic_closure", "keep__", 2),
    ("generic_key_collision", "first__", 2),
])
def test_distinct_specializations(name, prefix, count, tmp_path):
    path = tmp_path / prepare(EDGES[name], tmp_path)
    program = monomorphize_program(check_file(path))
    names = [fn.name for fn in program.functions if fn.name.startswith(prefix)]
    assert len(names) == len(set(names)) == count
