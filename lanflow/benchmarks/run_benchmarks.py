"""Reproducible LanFlow performance benchmark runner (W1-W9)."""

from __future__ import annotations

import json
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lanflow.compiler import check_source, emit_c11_source, emit_c11_ssa_source, parse_source, run_source  # noqa: E402


W1_SOURCE = """
fn main() -> Int32 {
    var i: Int32 = 0
    var sum: Int32 = 0
    while i < 50000 {
        sum = sum + (i & 7)
        i = i + 1
    }
    return sum
}
"""

W1_C11_HEAVY = """
fn main() -> Int32 {
    var i: Int32 = 0
    var sum: Int32 = 0
    while i < 100000000 {
        sum = sum + (i & 7)
        i = i + 1
    }
    print(sum)
    return 0
}
"""

W2_SOURCE = """
fn main() -> Int32 {
    var counts: Map<Text, Int32> = Map{"api": 0, "auth": 0, "db": 0}
    for i in 0..300 {
        let mod: Int32 = i % 3
        if mod == 0 { counts["api"] = counts["api"] + 1 }
        elif mod == 1 { counts["auth"] = counts["auth"] + 1 }
        else { counts["db"] = counts["db"] + 1 }
    }
    if map_contains(counts, "api") {
        let api_opt: Option<Int32> = map_get(counts, "api")
        return unwrap(api_opt) + counts["auth"] + counts["db"]
    }
    return 0
}
"""

W3_SOURCE = """
fn main() -> Int32 {
    let q: Channel<Int32> = channel(32)
    spawn {
        var i: Int32 = 0
        while i < 2000 {
            let msg: Int32 = i
            send(q, msg)
            i = i + 1
        }
        close(q)
    }
    var count: Int32 = 0
    while count < 2000 {
        let x: Int32 = recv(q)
        count = count + 1
    }
    return count
}
"""

W1_BOUNDS_ELIM = """
fn main() -> Int32 {
    let arr: Array<Int32> = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16]
    var acc: Int32 = 0
    for round in 0..200000 {
        for i in 0..len(arr) {
            acc = acc + arr[i]
        }
    }
    print(acc)
    return 0
}
"""

W2_HASH_HEAVY = """
fn main() -> Int32 {
    var table: Map<Int32, Int32> = Map{0: 0}
    for k in 0..2000 {
        table[k] = (k * 3) + 1
    }
    var acc: Int32 = 0
    for round in 0..20 {
        for k in 0..2000 {
            acc = acc + table[k]
        }
    }
    print(acc)
    return 0
}
"""


def _measure_ms(fn, runs: int = 5) -> dict:
    samples = []
    out = None
    for _ in range(runs):
        t0 = time.perf_counter()
        out = fn()
        samples.append((time.perf_counter() - t0) * 1000.0)
    return {
        "median_ms": round(statistics.median(samples), 3),
        "min_ms": round(min(samples), 3),
        "max_ms": round(max(samples), 3),
        "result": out,
    }


def _make_big_record_soa_source() -> str:
    items = ", ".join(
        "Particle { "
        + ", ".join(f"k{j}: seed + {i + j}" for j in range(14))
        + f", weight: (seed + {i * 3}) & 15, bias: (seed + {i}) & 7 }}"
        for i in range(64)
    )
    fields = ", ".join(f"k{j}: Int32" for j in range(14))
    return f"""
record Particle {{ {fields}, weight: Int32, bias: Int32 }}
fn scan_batch(seed: Int32) -> Int32 {{
    let particles: Array<Particle> = [{items}]
    var acc: Int32 = 0
    for r in 0..40 {{
        let mask = (seed + r) & 3
        for i in 0..len(particles) {{
            acc = acc + (particles[i].weight ^ mask) + particles[i].bias
        }}
    }}
    return acc
}}
fn main() -> Int32 {{
    var total: Int32 = 0
    for k in 0..120000 {{
        total = total + scan_batch(k + (total & 3))
    }}
    print(total)
    return 0
}}
"""


W3_C11_50K = """
fn main() -> Int32 {
    let q: Channel<Int32> = channel(256)
    spawn {
        for i in 0..25000 {
            send(q, 1)
        }
    }
    spawn {
        for i in 0..25000 {
            send(q, 1)
        }
    }
    var sum: Int32 = 0
    for _k in 0..50000 {
        sum = sum + recv(q)
    }
    close(q)
    print(sum)
    return 0
}
"""

def _large_soa_source():
    # A period of 16 distinct records keeps the checked-in source small.
    fields = ", ".join(f"k{j}: Int32" for j in range(14))
    bindings = []
    for i in range(16):
        cold = ", ".join(f"k{j}: seed + {i + j}" for j in range(14))
        bindings.append(f"let p{i} = Particle {{ {cold}, weight: seed + {i}, bias: {i % 8} }}")
    items = ", ".join([f"p{i}" for i in range(16)] * 6250)
    return f"""
record Particle {{ {fields}, weight: Int32, bias: Int32 }}
fn scan(seed: Int32) -> Int32 {{
    {chr(10).join(bindings)}
    let particles: Array<Particle> = [{items}]
    var total: Int32 = 0
    for r in 0..128 {{
        let mask = r & 15
        for i in 0..len(particles) {{
            let row = particles[i]
            total = total + (row.weight ^ mask) + row.bias
        }}
    }}
    return total
}}
fn main() -> Int32 {{
    print(scan(0))
    return 0
}}
"""


def measure_large_soa(gcc, runs=9):
    """Same O2 SSA pipeline and O3 compiler, toggling only the layout pass."""
    from lanflow.ssa_backend import emit_c11_from_ssa
    source = _large_soa_source()
    expected = 100000 * 128 * 11
    samples = {"aos": [], "soa": []}
    with tempfile.TemporaryDirectory() as tmp:
        binaries = {}
        for mode in samples:
            code = emit_c11_from_ssa(check_source(source), auto_soa=mode == "soa")
            if ("_soa_block_" in code) != (mode == "soa"):
                raise RuntimeError(f"unexpected W5 {mode} layout")
            c = Path(tmp) / f"{mode}.c"
            c.write_text(code, encoding="utf-8")
            binaries[mode] = c.with_suffix(".exe")
            subprocess.run([gcc, "-std=c11", "-O3", "-Wall", "-Werror", str(c),
                            "-o", str(binaries[mode])], check=True, timeout=90)
        for turn in range(runs + 1):
            for mode in (list(samples) if turn % 2 else list(reversed(samples))):
                start = time.perf_counter()
                result = subprocess.run([str(binaries[mode])], capture_output=True, check=True, timeout=30)
                elapsed = (time.perf_counter() - start) * 1000
                if result.stdout.strip() != str(expected).encode():
                    raise RuntimeError(f"W5 {mode} checksum mismatch: {result.stdout!r}")
                if turn:
                    samples[mode].append(elapsed)
    medians = {name: round(statistics.median(values), 3) for name, values in samples.items()}
    return {"elements": 100000, "passes": 128, "runs": runs, "checksum": expected,
            "median_ms": medians, "speedup": round(medians["aos"] / medians["soa"], 3)}



W5_AUTOSOA_SOURCE = _make_big_record_soa_source()

W6_STACK_ARRAY_SOURCE = """
fn score4(x: Int32, y: Int32) -> Int32 {
    let tmp: Array<Int32> = [x, y, x + 1, y + 2]
    return tmp[0] + tmp[1] + tmp[2] + tmp[3]
}
fn main() -> Int32 {
    var acc: Int32 = 0
    for i in 0..3000000 {
        acc = acc + score4(i, acc & 7)
    }
    print(acc)
    return 0
}
"""

W7_PIPELINE_SOURCE = """
stage gen(out_ch: Channel<Int32>, n: Int32) capacity 64 {
    for i in 0..n {
        send(out_ch, i + 1)
    }
    close(out_ch)
    return
}

stage xform(in_ch: Channel<Int32>, out_ch: Channel<Int32>) capacity 64 {
    for _i in 0..10000 {
        let v: Int32 = recv(in_ch)
        send(out_ch, (v * 3) + 1)
    }
    close(out_ch)
    return
}

stage sink(in_ch: Channel<Int32>, total: Atomic<Int32>) capacity 64 {
    var acc: Int32 = 0
    for _i in 0..10000 {
        acc = acc + recv(in_ch)
    }
    atomic_add(total, acc)
    return
}

pipeline StreamPipe {
    gen -> xform
    xform -> sink
}

fn main() -> Int32 {
    let total: Atomic<Int32> = atomic(0)
    StreamPipe(10000, total)
    print(atomic_load(total))
    return 0
}
"""

W8_CORO_SOURCE = """
fn main() -> Int32 {
    let gate: Channel<Int32> = channel(1)
    let fut: Future<Int32> = async {
        return recv(gate) + 7
    }
    let sum: Atomic<Int32> = atomic(0)
    let done: Channel<Int32> = channel(2048)
    for _i in 0..2000 {
        spawn {
            let v: Int32 = await fut
            atomic_add(sum, v)
            send(done, 1)
        }
    }
    send(gate, 5)
    var ack: Int32 = 0
    for _j in 0..2000 {
        ack = ack + recv(done)
    }
    print(atomic_load(sum) + ack)
    return 0
}
"""


def _compile_and_bench_c11(source: str, gcc: str, runs: int = 5, via_ssa: bool = False, optimize: int = 2, *, fuse_stages: bool | None = None) -> dict | None:
    options = {} if fuse_stages is None else {"fuse_stages": fuse_stages}
    c_src = emit_c11_ssa_source(source, optimize=optimize, **options) if via_ssa else emit_c11_source(source)
    c_src = c_src.replace("int32_t main(void) {", "int main(void) {").replace("int32_t main(void);", "int main(void);")
    with tempfile.TemporaryDirectory() as td:
        c_path = Path(td) / "bench.c"
        exe_path = Path(td) / "bench.exe"
        c_path.write_text(c_src, encoding="utf-8")
        comp = subprocess.run([gcc, "-std=c11", "-O3", str(c_path), "-o", str(exe_path)], capture_output=True, text=True)
        if comp.returncode != 0:
            return {"compile_error": comp.stderr}
        subprocess.run([str(exe_path)], capture_output=True)
        samples = []
        last = None
        for _ in range(runs):
            t0 = time.perf_counter()
            last = subprocess.run([str(exe_path)], capture_output=True, text=True)
            samples.append((time.perf_counter() - t0) * 1000.0)
        return {
            "median_ms": round(statistics.median(samples), 3),
            "min_ms": round(min(samples), 3),
            "max_ms": round(max(samples), 3),
            "exit_code": last.returncode,
            "stdout": last.stdout.strip(),
        }


def measure_llvm_map(cc, runs=9, *, runtime=None):
    """Measure the C ABI directly, including process startup, without LLVM compile time."""
    from lanflow.llvm_rt import LLVM_RUNTIME_C
    if runtime is None:
        runtime = LLVM_RUNTIME_C
    probe = r"""
int main(void) {
    LFMap *m = lf_llvm_map_new(0, sizeof(int32_t));
    for (int32_t i = 0; i < 100000; ++i) {
        int32_t v = i + 3;
        lf_llvm_map_set(m, &i, &v);
    }
    for (int32_t i = 0; i < 100000; ++i) {
        int32_t v = i + 7;
        lf_llvm_map_set(m, &i, &v);
    }
    int64_t sum = 0;
    for (int32_t i = 99999; i >= 0; --i) {
        int32_t v;
        if (!lf_llvm_map_get(m, &i, &v) || v != i + 7) return 1;
        sum += v;
    }
    if (lf_llvm_map_len(m) != 100000) return 2;
    printf("%lld %zu\n", (long long)sum, allocation_count);
    return 0;
}
"""
    marker = "static void *lf_alloc(size_t n) {"
    if runtime.count(marker) != 1:
        raise RuntimeError("LLVM allocation instrumentation unavailable")
    code = runtime.replace(marker, "static size_t allocation_count;\n" + marker + " ++allocation_count;")
    with tempfile.TemporaryDirectory() as tmp:
        c = Path(tmp) / "map.c"
        exe = c.with_suffix(".exe")
        c.write_text(code + probe, encoding="utf-8")
        flags = [] if sys.platform == "win32" else ["-pthread"]
        subprocess.run([cc, "-std=c11", "-O3", "-Wall", "-Werror", *flags, str(c),
                        "-o", str(exe)], check=True, timeout=90)
        times = []
        for turn in range(runs + 1):
            start = time.perf_counter()
            out = subprocess.check_output([exe], timeout=30)
            elapsed = (time.perf_counter() - start) * 1000
            checksum, allocations = map(int, out.split())
            if checksum != 5000650000:
                raise RuntimeError(f"LLVM map checksum mismatch: {checksum}")
            if turn:
                times.append(elapsed)
    return {"keys": 100000, "runs": runs, "checksum": checksum, "allocations": allocations,
            "median_ms": round(statistics.median(times), 3)}



def main() -> int:
    gcc = shutil.which("gcc") or (r"D:\c++\bin\gcc.exe" if Path(r"D:\c++\bin\gcc.exe").exists() else None)
    report: dict = {"gcc": gcc}

    report["W1_interp_50k"] = _measure_ms(lambda: run_source(W1_SOURCE), runs=3)
    report["W2_map_interp_300"] = _measure_ms(lambda: run_source(W2_SOURCE), runs=5)
    report["W3_channel_2000"] = _measure_ms(lambda: run_source(W3_SOURCE), runs=5)
    report["W4_frontend_check_ms"] = _measure_ms(lambda: (check_source(W2_SOURCE), None)[1], runs=5)
    report["W4_parse_ms"] = _measure_ms(lambda: (parse_source(W2_SOURCE), None)[1], runs=5)
    front_source = ROOT / "bootstrap" / "lanflow_front.lf"
    if front_source.exists():
        source = front_source.read_text(encoding="utf-8")
        w9: dict = {"source": str(front_source), "source_bytes": len(source.encode("utf-8"))}
        w9["host_parse_source"] = _measure_ms(lambda: (parse_source(source), None)[1], runs=5)
        native = next((p for p in (ROOT / "bootstrap" / "lanflow_front.exe", ROOT / "bootstrap" / "lanflow_front_ssa.exe", ROOT / "bootstrap" / "lanflow_front_ast.exe") if p.exists()), None)
        if native is not None:
            t0 = time.perf_counter()
            done = subprocess.run([str(native), str(front_source)], capture_output=True, text=True, timeout=30)
            w9["native_single_run"] = {
                "exe": str(native), "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 3),
                "exit_code": done.returncode, "stdout": done.stdout.strip(), "stderr": done.stderr.strip(),
            }
        report["W9_bootstrap_parse"] = w9

    if gcc:
        report["W1_c11_100M_O3"] = _compile_and_bench_c11(W1_C11_HEAVY, gcc, runs=5)
        report["W1_c11_bounds_elim_O3"] = _compile_and_bench_c11(W1_BOUNDS_ELIM, gcc, runs=5)
        report["W1_ssa_c11_100M_O3"] = _compile_and_bench_c11(W1_C11_HEAVY, gcc, runs=5, via_ssa=True)
        report["W1_ssa_c11_bounds_elim_O3"] = _compile_and_bench_c11(W1_BOUNDS_ELIM, gcc, runs=5, via_ssa=True)
        report["W2_c11_map_300_O3"] = _compile_and_bench_c11(W2_SOURCE, gcc, runs=5)
        report["W2_c11_hash_heavy_O3"] = _compile_and_bench_c11(W2_HASH_HEAVY, gcc, runs=5)
        report["W3_c11_channel_50k_O3"] = _compile_and_bench_c11(W3_C11_50K, gcc, runs=5, via_ssa=False)
        report["W3_ssa_c11_channel_50k_O3"] = _compile_and_bench_c11(W3_C11_50K, gcc, runs=5, via_ssa=True, optimize=2)
        report["W5_aos_bigrecord_64_O3"] = _compile_and_bench_c11(W5_AUTOSOA_SOURCE, gcc, runs=5, via_ssa=False)
        report["W5_ssa_opt1_aos_64_O3"] = _compile_and_bench_c11(W5_AUTOSOA_SOURCE, gcc, runs=5, via_ssa=True, optimize=1)
        report["W5_ssa_opt2_autosoa_64_O3"] = _compile_and_bench_c11(W5_AUTOSOA_SOURCE, gcc, runs=5, via_ssa=True, optimize=2)
        report["W5_soa_large_100k_O3"] = measure_large_soa(gcc)
        report["W6_ast_arena_arr_O3"] = _compile_and_bench_c11(W6_STACK_ARRAY_SOURCE, gcc, runs=5, via_ssa=False)
        report["W6_ssa_opt1_arena_arr_O3"] = _compile_and_bench_c11(W6_STACK_ARRAY_SOURCE, gcc, runs=5, via_ssa=True, optimize=1)
        report["W6_ssa_opt2_stack_arr_O3"] = _compile_and_bench_c11(W6_STACK_ARRAY_SOURCE, gcc, runs=5, via_ssa=True, optimize=2)
        report["LLVM_map_100k_O3"] = measure_llvm_map(gcc)
        report["W7_pipeline_c11_O3"] = _compile_and_bench_c11(W7_PIPELINE_SOURCE, gcc, runs=5, via_ssa=False)
        from lanflow.stage_fusion import DEFAULT_STAGE_FUSION
        alternate = "unfused" if DEFAULT_STAGE_FUSION else "fused"
        report[f"W7_pipeline_{alternate}_ssa_O3"] = _compile_and_bench_c11(
            W7_PIPELINE_SOURCE, gcc, runs=5, via_ssa=True, fuse_stages=not DEFAULT_STAGE_FUSION)
        report["W7_pipeline_via_ssa_O3"] = _compile_and_bench_c11(W7_PIPELINE_SOURCE, gcc, runs=5, via_ssa=True, optimize=2)
        report["W8_coro_pool_O3"] = _compile_and_bench_c11(W8_CORO_SOURCE, gcc, runs=5, via_ssa=False)
        report["W8_ssa_stackless_coro_O3"] = _compile_and_bench_c11(W8_CORO_SOURCE, gcc, runs=5, via_ssa=True, optimize=2)

    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
