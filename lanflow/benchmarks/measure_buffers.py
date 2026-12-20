"""Measure peak memory of short-lived buffers in native LanFlow programs.

Run with Python and psutil from this checkout. Each sample is a fresh binary.
Windows reports the peak working set observed by the OS up to the last poll.
Other platforms report sampled RSS, a lower bound on the true peak.
"""

from __future__ import annotations

import argparse
import json
import socket
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lanflow.compiler import build_native_source  # noqa: E402


PAYLOAD = "abcdefgh12345678" * 6
CASES = {
    "slice": """
fn main() -> Int32 {
    var total: Int32 = 0
    for i in 0..N {
        let piece: Text = text_slice("RAW", i % 2, 95)
        total = total + text_len(piece)
    }
    return total % 113
}
""",
    "decode": """
fn main() -> Int32 effects {concurrency} {
    let done: Channel<Int32> = channel(1)
    spawn {
        var total: Int32 = 0
        for i in 0..N {
            let b: Bytes = bytes_slice(bytes_from_text("RAW"), i % 2, 95)
            let t: Text = unwrap(text_from_utf8(b))
            total = total + text_len(t)
        }
        send(done, total % 113)
    }
    return recv(done)
}
""",
    "pass": """
fn main() -> Int32 effects {concurrency} {
    let q: Channel<Bytes> = channel(128)
    let done: Channel<Int32> = channel(1)
    spawn {
        for i in 0..N {
            let b: Bytes = bytes_slice(bytes_from_text("RAW"), i % 2, 95)
            let t: Text = unwrap(text_from_utf8(b))
            send(q, bytes_from_text(t))
        }
    }
    spawn {
        var total: Int32 = 0
        for i in 0..N {
            let data: Bytes = recv(q)
            total = total + bytes_len(data)
        }
        send(done, total % 113)
    }
    return recv(done)
}
""",
    "packet": """
record Packet { label: Text, data: Bytes }
fn main() -> Int32 effects {concurrency} {
    let q: Channel<Packet> = channel(128)
    let done: Channel<Int32> = channel(1)
    spawn {
        for i in 0..N {
            let s: Text = text_slice("RAW", i % 2, 95)
            send(q, Packet { label: s, data: bytes_from_text(s) })
        }
    }
    spawn {
        var total: Int32 = 0
        for i in 0..N {
            let p: Packet = recv(q)
            if text_byte_at(p.label, 0) == bytes_at(p.data, 0) {
                total = total + bytes_len(p.data)
            }
        }
        send(done, total % 113)
    }
    return recv(done)
}
""",
    "tcp": """
fn main() -> Int32 effects {io, concurrency} {
    let fd: Int32 = unwrap(tcp_connect("127.0.0.1", PORT))
    let done: Channel<Int32> = channel(1)
    spawn {
        var total: Int32 = 0
        while total < LIMIT {
            let data: Bytes = unwrap(tcp_read_bytes(fd, 96))
            if bytes_len(data) == 0 { break }
            total = total + bytes_len(data)
        }
        tcp_close(fd)
        send(done, total % 113)
    }
    return recv(done)
}
""",
}


def measure(exe: Path, expected: int) -> float:
    peak = 0
    with subprocess.Popen([str(exe)]) as child:
        try:
            process = psutil.Process(child.pid)
            deadline = time.monotonic() + 60
            while child.poll() is None:
                info = process.memory_info()
                peak = max(peak, getattr(info, "peak_wset", info.rss))
                if time.monotonic() > deadline:
                    raise TimeoutError(f"{exe.name} exceeded 60 seconds")
                time.sleep(0.002)
        except psutil.NoSuchProcess:
            pass
        finally:
            if child.poll() is None:
                child.kill()
            child.wait()
        if child.returncode != expected:
            raise RuntimeError(f"{exe.name} exited with {child.returncode}, expected {expected}")
        if not peak:
            raise RuntimeError("Process finished before sampling. Increase the iteration count.")
    return round(peak / (1024 * 1024), 2)


def measure_tcp(exe: Path, ssa: bool, n: int) -> float:
    # TCP can split any write. Read exactly 96*n bytes using at least n receives.
    size = 96 * n
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        server.settimeout(60)
        server.listen(1)
        source = CASES["tcp"].replace("PORT", str(server.getsockname()[1])).replace("LIMIT", str(size))
        build_native_source(source, exe, via_ssa=ssa, opt_level=2)

        def stream():
            conn, _ = server.accept()
            with conn:
                conn.settimeout(60)
                chunk = bytes(range(256)) * 256
                for offset in range(0, size, len(chunk)):
                    conn.sendall(chunk[:size - offset])

        with ThreadPoolExecutor(max_workers=1) as pool:
            sender = pool.submit(stream)
            peak = measure(exe, size % 113)
            sender.result()
            return peak


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iterations", nargs="+", type=int, default=[100_000, 1_000_000])
    parser.add_argument("--case", choices=CASES, nargs="+", default=list(CASES))
    args = parser.parse_args()
    if not all(1 <= n <= 20_000_000 for n in args.iterations):
        parser.error("iterations must be between 1 and 20,000,000 to fit the Int32 checksum")
    for name in args.case:
        for ssa in (False, True):
            for n in args.iterations:
                with tempfile.TemporaryDirectory() as tmp:
                    exe = Path(tmp) / "buffers.exe"
                    if name == "tcp":
                        expected = 96 * n % 113
                        peak = measure_tcp(exe, ssa, n)
                    else:
                        source = CASES[name].replace("RAW", PAYLOAD).replace("..N", f"..{n}")
                        expected = (n // 2 * 189 + n % 2 * 95) % 113
                        build_native_source(source, exe, via_ssa=ssa, opt_level=2)
                        peak = measure(exe, expected)
                print(json.dumps({
                    "case": name, "backend": "SSA" if ssa else "AST", "iterations": n,
                    "metric": "peak_wset" if sys.platform == "win32" else "sampled_rss",
                    "peak_mib": peak, "checksum": expected,
                }), flush=True)


if __name__ == "__main__":
    main()
