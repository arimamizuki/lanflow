"""Run the same source and expected output as the direct LLVM harness."""
import shutil
import subprocess

import pytest

from bootstrap.check_direct import HERE, ROOT, cases
from lanflow.compiler import build_llvm_native_source, run_file

CASES = {case.name: case for case in cases(HERE / "codegen_cases.json", "codegen")}


def test_print_float_uses_native_precision(capsys):
    assert run_file(ROOT / "examples" / "types_and_index.lf") == 0
    assert capsys.readouterr().out == "item=x\n3\n3\n"


@pytest.mark.skipif(not (shutil.which("clang") or shutil.which("clang-20")), reason="requires clang")
@pytest.mark.parametrize("level", [0, 3])
@pytest.mark.parametrize("name", [
    "map_growth", "map_reference_update", "nested_record_and_container_writes",
    "select_and_cancel_and_text_ops",
])
def test_llvm_aggregate_cases(name, level, tmp_path):
    case = CASES[name]
    exe = tmp_path / "app.exe"
    build_llvm_native_source(case.source, exe, opt_level=level)
    done = subprocess.run([exe], capture_output=True, text=True, timeout=10)
    assert (done.returncode, done.stdout, done.stderr) == (case.status, case.stdout, "")
