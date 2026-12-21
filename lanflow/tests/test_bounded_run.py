import sys

from benchmarks.bounded_run import bounded


def test_limited_command(tmp_path):
    ok = bounded([sys.executable, "-c", "print(42)"], tmp_path, 256, 10)
    assert ok["status"] == 0 and ok["stdout"].strip() == "42"
    failed = bounded([sys.executable, "-c", "raise SystemExit(42)"], tmp_path, 256, 10)
    assert failed["status"] == 42


def test_limited_memory_and_time(tmp_path):
    mem = bounded([sys.executable, "-c", "x = bytearray(512*1024*1024)"], tmp_path, 128, 10)
    assert mem["status"] != 0 and "MemoryError" in mem["stderr"]
    slow = bounded([sys.executable, "-c", "import time; time.sleep(30)"], tmp_path, 256, 1)
    assert slow["status"] == "timeout"
