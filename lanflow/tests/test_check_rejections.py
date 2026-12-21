from bootstrap.check_rejections import cases, fixture, host_diagnostic, rejected


def test_checked_diagnostics_match_their_specs(tmp_path):
    rows = list(cases())
    assert rows and len({row["name"] for row in rows}) == len(rows)
    for idx, row in enumerate(rows):
        cwd = tmp_path / str(idx)
        cwd.mkdir()
        assert host_diagnostic(row, cwd / fixture(row, cwd)) == row["expected"], row["name"]


def test_no_partial_output_or_abnormal_exit():
    process = dict(status=1, stdout="err bad value\n", stderr="", reason="exit")
    assert rejected(process, "bad value")
    for changes in ({"status": 0}, {"status": 70}, {"reason": "timeout"}, {"stderr": "panic"},
                    {"stdout": "err bad value\ndefine i32 @main() {}\n"}):
        assert not rejected({**process, **changes}, "bad value")
