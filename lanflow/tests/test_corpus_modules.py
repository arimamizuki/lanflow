from bootstrap import check_borrows, check_semantics


def test_borrow_inputs_resolve_modules_before_eligibility(monkeypatch, tmp_path):
    # The real module resolves relative to examples, the identical snippet
    # must produce a missing-module diagnostic in its isolated directory.
    src=(check_semantics.ROOT/"examples"/"module_main.lf").read_text(encoding="utf8")
    pairs=[("module_main.lf",src),("example.py:1",src),
           ("example.py:2","import missing\nfn main() -> Int32 { return 0 }"),
           ("example.py:3","fn main() -> Int32 { return 42 }")]
    monkeypatch.setattr(check_semantics,"corpus",lambda:(pairs,0))
    selected=dict(check_borrows.corpus())
    assert "module_main.lf" in selected and "example.py:3" in selected
    assert "example.py:1" not in selected and "example.py:2" not in selected
    check_semantics.copy_samples(tmp_path)
    path=check_semantics.materialize(tmp_path,*pairs[2])
    assert "cannot read module" in check_semantics.host(pairs[2][1],path=path)
