"""Windows native memory regression benchmark. Run in a fresh process per sample."""

from pathlib import Path
import subprocess, tempfile, time, sys, csv, ctypes, statistics, argparse
from ctypes import wintypes as wt

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lanflow.compiler import build_llvm_native_file


class Counters(ctypes.Structure):
    _fields_ = [
        ("cb", wt.DWORD),
        ("faults", wt.DWORD),
        ("peak", ctypes.c_size_t),
        ("working", ctypes.c_size_t),
        ("other", ctypes.c_size_t * 6),
    ]


def run(exe, expected):
    start = time.perf_counter()
    with subprocess.Popen(
        [str(exe)], stdout=subprocess.PIPE, stderr=subprocess.PIPE
    ) as p:
        stdout, stderr = p.communicate(timeout=30)
        ms = (time.perf_counter() - start) * 1000
        if p.returncode or stdout.strip() != str(expected).encode():
            raise RuntimeError((p.returncode, stdout, stderr))
        info = Counters()
        info.cb = ctypes.sizeof(info)
        if not ctypes.windll.psapi.GetProcessMemoryInfo(
            wt.HANDLE(int(p._handle)), ctypes.byref(info), info.cb
        ):
            raise ctypes.WinError()
        return ms, info.peak / 1048576


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--runs", type=int, default=5)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as d, open(args.output, "w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(
            ["case", "iterations", "trial", "ms", "peak_working_set_MiB", "checksum"]
        )
        for name, expr, factor in [
            ("length", "sum = sum + text_len(a+b)", 128),
            ("compare", "if a+b == expected { sum = sum+1 }", 0.5),
        ]:
            for n in (100000, 1000000):
                source = Path(d) / "text.lf"
                source.write_text(
                    f"""fn main() -> Int32 {{
                    var a = "{'a'*64}"
                    let b = "{'b'*64}"
                    let expected = "{'a'*64+'b'*64}"
                    var i = 0
                    var sum = 0
                    while i < {n} {{ if i % 2 == 0 {{ a = "{'a'*64}" }} else {{ a = "{'c'*64}" }} {expr} i = i+1 }}
                    print(sum)
                    return 0
                }}""",
                    encoding="utf8",
                )
                exe = build_llvm_native_file(source, opt_level=2)
                run(exe, int(n * factor))
                samples = []
                for trial in range(args.runs):
                    pair = run(exe, int(n * factor))
                    samples.append(pair)
                    writer.writerow([name, n, trial + 1, *pair, int(n * factor)])
                print(
                    name,
                    n,
                    *[round(statistics.median(col), 3) for col in zip(*samples)],
                )


if __name__ == "__main__":
    main()
