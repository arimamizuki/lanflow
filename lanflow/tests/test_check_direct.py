"""Failure paths for the self-hosted compiler runner, without a prebuilt compiler."""
import json
from pathlib import Path
import subprocess
from types import SimpleNamespace
import sys

import pytest

from bootstrap import check_direct as direct


def options():
    return SimpleNamespace(compiler="stage3", runtime="runtime.o", clang="clang",
                           verifier="opt", timeout=3, opt=[0, 3])


IR = b'@msg = private constant [2 x i8] c"x\\00"\n; LanFlow direct SSA\n' \
     b'define i32 @main() { ret i32 42 }\n'


@pytest.mark.parametrize("failure", ["emit", "invalid_ir_output", "verify_ssa", "verify", "link", "timeout"])
def test_stops_at_failed_step(monkeypatch, failure):
    calls = []

    def run(cmd, **opts):
        tool = str(cmd[0])
        calls.append(tool)
        assert tool in ("stage3", "verify-ssa", "opt", "clang"), "ran a program after a failed build"
        if tool == "verify-ssa":
            return subprocess.CompletedProcess(cmd, 1, b"err line=4 phi predecessor\n", b"")
        if failure == "timeout":
            raise subprocess.TimeoutExpired(cmd, opts["timeout"], output=b"partial")
        status = int(failure == {"stage3": "emit", "opt": "verify", "clang": "link"}[tool])
        data = b"err bad input\n" if failure == "invalid_ir_output" else IR
        return subprocess.CompletedProcess(cmd, status, data if tool == "stage3" else b"", b"")

    monkeypatch.setattr(direct, "subprocess", SimpleNamespace(
        run=run, TimeoutExpired=subprocess.TimeoutExpired))
    args = options()
    if failure == "verify_ssa":
        args.ssa_verifier = "verify-ssa"
    rows = direct.check(direct.Case("codegen", "bad", 42, "", "source"), args)
    assert len(rows) == 2
    assert all(row["run"]["reason"] == "not_run" for row in rows)
    assert all(row["result"] == ("emit" if failure == "timeout" else failure) for row in rows)
    assert calls.count("stage3") == 1
    if failure == "verify_ssa":
        assert calls == ["stage3", "verify-ssa"]
    if failure == "timeout":
        assert rows[0]["emit"]["reason"] == "timeout"
        assert rows[0]["emit"]["stdout"] == "partial"
    if failure != "link":
        assert "clang" not in calls


def test_nonzero_status_and_wrong_expectation(monkeypatch, tmp_path):
    corpus = tmp_path / "source.json"
    output = tmp_path / "result.json"
    case = dict(name="status", source="source", status=42, stdout="correct\n")
    tools = iter(["stage3", "opt", "clang", "program"] * 2)

    def run(cmd, **opts):
        step = next(tools)
        if step == "clang":
            (opts["cwd"] / cmd[cmd.index("-o") + 1]).touch()
        if step == "program":
            assert Path(cmd[0]).is_file()
            return subprocess.CompletedProcess(cmd, 42, b"correct\r\n", b"")
        return subprocess.CompletedProcess(cmd, 0, IR if step == "stage3" else b"", b"")

    monkeypatch.setattr(direct, "subprocess", SimpleNamespace(run=run))
    args = ["--suite", "codegen", "--compiler", sys.executable, "--runtime", sys.executable,
            "--clang", sys.executable, "--verifier", sys.executable, "--opt", "0",
            "--cases", str(corpus), "--output", str(output)]
    for expected in ("pass", "mismatch"):
        corpus.write_text(json.dumps([case]), encoding="utf-8")
        assert direct.main(args) == int(expected == "mismatch")
        report = json.loads(output.read_text(encoding="utf-8"))
        assert report["totals"] == {expected: 1}
        assert report["rows"][0]["run"]["status"] == 42
        case["stdout"] = "incorrect\n"
