"""Contain a trusted compiler or benchmark and its children during large-input probes."""
import argparse
import ctypes
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time


def _windows_limit(pid, limit):
    from ctypes import wintypes as w
    size = ctypes.c_size_t
    wide = ctypes.c_longlong

    class Limits(ctypes.Structure):
        _fields_ = [
            ("process_time", wide), ("job_time", wide), ("flags", w.DWORD),
            ("min_ws", size), ("max_ws", size), ("max_processes", w.DWORD),
            ("affinity", size), ("priority", w.DWORD), ("scheduling", w.DWORD),
            ("io", wide * 6), ("process_memory", size), ("job_memory", size),
            ("peak_process", size), ("peak_job", size),
        ]

    dll = ctypes.WinDLL("kernel32", use_last_error=True)

    def api(name, result, *args):
        fn = getattr(dll, name)
        fn.argtypes, fn.restype = args, result
        def call(*values):
            value = fn(*values)
            if not value:
                raise ctypes.WinError(ctypes.get_last_error())
            return value
        return call

    close = api("CloseHandle", w.BOOL, w.HANDLE)
    job = api("CreateJobObjectW", w.HANDLE, w.LPVOID, w.LPCWSTR)(None, None)
    info = Limits()
    # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE and JOB_OBJECT_LIMIT_JOB_MEMORY
    info.flags = 0x2000 | 0x200
    info.job_memory = limit
    try:
        api("SetInformationJobObject", w.BOOL, w.HANDLE, w.INT, w.LPVOID, w.DWORD)(
            job, 9, ctypes.byref(info), ctypes.sizeof(info))
        proc = api("OpenProcess", w.HANDLE, w.DWORD, w.BOOL, w.DWORD)(0x101, False, pid)
        try:
            api("AssignProcessToJobObject", w.BOOL, w.HANDLE, w.HANDLE)(job, proc)
        finally:
            close(proc)
    except BaseException:
        close(job)
        raise

    def finish():
        try:
            api("QueryInformationJobObject", w.BOOL, w.HANDLE, w.INT, w.LPVOID, w.DWORD, w.LPVOID)(
                job, 9, ctypes.byref(info), ctypes.sizeof(info), None)
            return info.peak_job
        finally:
            close(job)
    return finish


def _worker():
    # Parent installs the Windows job before sending the single start byte.
    if sys.stdin.buffer.read(1) != b"1":
        return 125
    if os.name != "nt":
        import resource
        cap = int(sys.argv[2])
        _, hard = resource.getrlimit(resource.RLIMIT_AS)
        if hard != resource.RLIM_INFINITY:
            cap = min(cap, hard)
        resource.setrlimit(resource.RLIMIT_AS, (cap, cap))
        os.execvp(sys.argv[3], sys.argv[3:])
    rc = subprocess.call(sys.argv[3:], stdin=subprocess.DEVNULL)
    return rc if 0 <= rc <= 255 else 125


def bounded(command, cwd, mib=1536, timeout=90):
    if not command or mib < 1 or timeout <= 0:
        raise ValueError("positive limits and command required")
    argv = list(map(str, command))
    limit = mib * 1024 * 1024
    win = os.name == "nt"
    row = dict(command=argv, limit_bytes=limit, timeout_s=timeout,
               accounting="job_commit" if win else "per_process_address_space")
    start = time.perf_counter_ns()
    with subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--worker", str(limit), *argv],
                          cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, start_new_session=not win) as p:
        finish = None
        try:
            if win:
                finish = _windows_limit(p.pid, limit)
            out, err = p.communicate(b"1", timeout=timeout)
            row["status"] = p.returncode
        except subprocess.TimeoutExpired:
            row["status"] = "timeout"
        finally:
            if finish:
                row["peak_job_bytes"] = finish()
            if not win:
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            if p.poll() is None:
                p.kill()
            if row.get("status") == "timeout":
                out, err = p.communicate()
    row.update(elapsed_ns=time.perf_counter_ns()-start,
               stdout=out.decode("utf8", "replace"), stderr=err.decode("utf8", "replace"))
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mib", type=int, default=1536)
    parser.add_argument("--timeout", type=float, default=90)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    cmd = args.command
    if cmd and cmd[0] == "--":
        cmd = cmd[1:]
    if not cmd:
        parser.error("provide -- COMMAND ...")
    with args.output.open("x", encoding="utf8") as f:
        row = bounded(cmd, Path.cwd(), args.mib, args.timeout)
        json.dump(row, f, indent=2)
        f.write("\n")
    print(row["status"], row.get("peak_job_bytes"), row["elapsed_ns"])
    return int(row["status"] != 0)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--worker"]:
        raise SystemExit(_worker())
    raise SystemExit(main())
