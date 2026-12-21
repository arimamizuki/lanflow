import json
from types import SimpleNamespace

import pytest

from bootstrap import semantic_matrix as matrix


def test_case_journal_preserves_interrupted_run(tmp_path, monkeypatch):
    args = SimpleNamespace(output=tmp_path, jobs=1, target="test", progress=True, modes=["direct"])
    path = tmp_path / "progress.jsonl"

    def compare(item, args):
        if item == "stop":
            raise RuntimeError("interrupted")
        return {"case": item, "results": {"direct-O0": {"result": "pass"}}}

    monkeypatch.setattr(matrix, "compare", compare)
    with pytest.raises(RuntimeError, match="interrupted"):
        matrix.collect(["one", "stop"], args)
    saved = path.read_bytes()
    events = [json.loads(line) for line in saved.splitlines()]
    assert [e["event"] for e in events] == ["start", "case"]
    assert events[1]["row"]["case"] == "one"
    with pytest.raises(FileExistsError):
        matrix.collect(["two"], args)
    args.progress = False
    assert matrix.collect(["two"], args)[0]["case"] == "two"
    assert path.read_bytes() == saved


def test_case_journal_counts_completed_cases(tmp_path, monkeypatch):
    args = SimpleNamespace(output=tmp_path, jobs=1, target="test", progress=True, modes=["host-c"])
    monkeypatch.setattr(matrix, "compare", lambda item, args: {"case": item})
    rows = matrix.collect(["样例", "next"], args)
    raw = (tmp_path / "progress.jsonl").read_text(encoding="utf8")
    events = [json.loads(line) for line in raw.splitlines()]
    assert [event["row"] for event in events[1:-1]] == rows
    assert events[-1] == {"event": "end", "cases": 2}
