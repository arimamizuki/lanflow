"""Run the same source and expected output as the direct LLVM harness."""
import shutil
import subprocess

import pytest

from bootstrap.check_direct import HERE, ROOT, Case, cases, prepare
from lanflow.compiler import build_llvm_native_source, build_native_source, run_file, run_source

CASES = {case.name: case for case in cases(HERE / "codegen_cases.json", "codegen")}
EDGES = {case.name: case for case in cases(HERE / "semantic_edges.json", "codegen")}
EDGES["rendezvous"] = Case("edge", "rendezvous", 0, "42\n",
                           (HERE / "direct_rendezvous.lf").read_text(encoding="utf-8"))


def test_closed_int_channel_in_fastvm():
    assert run_source(EDGES["closed_int"].source) == 42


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


@pytest.mark.parametrize("mode", ["ast", "ssa", "llvm"])
@pytest.mark.parametrize("level", [0, 3])
@pytest.mark.parametrize("name", [
    "enum_nested", "cancel_future", "generic_borrow_local", "rendezvous",
    "async_interface_order", "async_interface_snapshot", "generic_key_collision",
    "closure_capture_time", "async_capture_time", "async_propagate_error",
    "tcp_stale_handle", "tcp_port_range", "tcp_binary_eof", "tcp_port_busy",
    "tcp_text_eof", "files_capability", "files_utf8", "monotonic_environment",
    "bytes_invalid_and_empty", "stored_rebind", "stored_record_ref", "stored_alias_ref",
    "flow_match_released", "flow_enum_unwrap", "call_store_map_read", "chain_map_ok",
    "chain_rebind_clears", "map_ref_write", "map_ref_read", "map_ref_entry",
])
def test_host_edges(mode, level, name, tmp_path):
    case = EDGES[name]
    prepare(case, tmp_path)
    exe = tmp_path / "edge.exe"
    if mode == "llvm":
        if not (shutil.which("clang") or shutil.which("clang-20")):
            pytest.skip("requires clang")
        build_llvm_native_source(case.source, exe, opt_level=level)
    else:
        if not shutil.which("gcc"):
            pytest.skip("requires gcc")
        build_native_source(case.source, exe, via_ssa=mode == "ssa", opt_level=level)
    done = subprocess.run([exe], cwd=tmp_path, capture_output=True, text=True, timeout=10)
    assert (done.returncode, done.stdout, done.stderr) == (case.status, case.stdout, "")
