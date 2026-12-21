import hashlib
import json
from pathlib import Path
import subprocess
import sys

from benchmarks import run_rattle_eval as replay


def test_existing_outputs_are_never_replaced(tmp_path):
    history=Path(replay.__file__).with_name("rattle_eval_results.json")
    digest=hashlib.sha256(history.read_bytes()).digest()
    sentinel=tmp_path/"keep.txt"
    sentinel.write_text("keep")
    for path in (history,tmp_path):
        proc=subprocess.run([sys.executable,replay.__file__,"--output",str(path)],
                            capture_output=True,timeout=30)
        assert proc.returncode==2 and b"already exists" in proc.stderr
    assert hashlib.sha256(history.read_bytes()).digest()==digest
    assert sentinel.read_text()=="keep"


def test_missing_backend_cannot_generate_a_score(tmp_path):
    proc=subprocess.run([sys.executable,replay.__file__,"--output",str(tmp_path/"new"),
                         "--group","direct","--build",str(tmp_path),"--check-only"],
                        capture_output=True,timeout=30)
    assert proc.returncode==2 and b"missing self-hosted component" in proc.stderr
    assert not (tmp_path/"new").exists()


def test_kernel_sizes_and_reference_answers():
    old=json.loads(Path(replay.__file__).with_name("rattle_eval_results.json").read_bytes())
    tasks=replay.kernels()
    for name,key in [("life","game_of_life_64x64x200"),("scan","soa_hot_scan_100k"),
                     ("sort","quicksort_200k")]:
        py,c,lf,expected=tasks[name]
        assert old["experiment3"][key]["checksum"]==expected
        assert py and c and lf
    assert "0..128" in tasks["scan"][2]
    assert "0..200000" in tasks["sort"][2]
    assert "0..100" in tasks["life"][2]
