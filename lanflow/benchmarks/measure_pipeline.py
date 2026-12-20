"""Run W7 with interleaved timings and separate instrumented SSA binaries."""

import argparse
import json
import random
import statistics
import subprocess
import tempfile
import time
from pathlib import Path

from run_benchmarks import W7_PIPELINE_SOURCE, emit_c11_source, emit_c11_ssa_source


TRACE_HEADER = """
#include <stdatomic.h>
static atomic_uint trace_send, trace_recv, trace_park_send, trace_park_recv, trace_requeue;
#define LF_CHANNEL_TRACE(event) atomic_fetch_add_explicit(&trace_##event, 1u, memory_order_relaxed)
#define main w7_main
"""

TRACE_FOOTER = r"""
#undef main
int main(void) {
    int status = w7_main();
    fprintf(stderr, "%u %u %u %u %u\n", atomic_load(&trace_send), atomic_load(&trace_recv),
            atomic_load(&trace_park_send), atomic_load(&trace_park_recv), atomic_load(&trace_requeue));
    return status;
}
"""


def build(folder, name, code, retries=None, trace=False, disable_batch=False, enable_recv=False):
    source = folder / (name + ".c")
    exe = source.with_suffix(".exe")
    if trace:
        code = TRACE_HEADER + code + TRACE_FOOTER
    source.write_text(code, encoding="utf-8")
    flags = [] if retries is None else [f"-DLF_STAGE_RETRIES={retries}"]
    if enable_recv:
        flags.append("-DLF_ENABLE_STAGE_RECV_BATCH")
    if disable_batch:
        flags.append("-DLF_DISABLE_STAGE_BATCH")
    subprocess.run(["gcc", "-std=c11", "-O3", "-Wall", "-Werror", "-pthread", *flags,
                    str(source), "-o", str(exe)], check=True)
    return exe


def run(exe, checksum):
    start = time.perf_counter()
    result = subprocess.run([str(exe)], capture_output=True, timeout=15, check=True)
    elapsed = (time.perf_counter() - start) * 1000
    if result.stdout.strip() != str(checksum).encode():
        raise RuntimeError(f"{exe.name} returned {result.stdout!r}, expected {checksum}")
    return elapsed, result.stderr


def measure(folder, capacity, messages, runs, batch_sends=False, batch_recvs=False):
    source = W7_PIPELINE_SOURCE.replace("capacity 64", f"capacity {capacity}").replace("10000", str(messages))
    checksum = 3 * messages * (messages + 1) // 2 + messages
    if batch_sends:
        original = """for i in 0..n {
        send(out_ch, i + 1)
    }"""
        declarations = [f"let value{i}: Int32 = base + {i + 1}" for i in range(8)]
        sends = [f"send(out_ch, value{i})" for i in range(8)]
        body = "\n".join(["let base: Int32 = group * 8", *declarations, *sends])
        source = source.replace(original, "for group in 0..(n / 8) {\n" + body + "\n}")
    if batch_recvs:
        original = f"""for _i in 0..{messages} {{
        acc = acc + recv(in_ch)
    }}"""
        reads = [f"let v{i}: Int32 = recv(in_ch)" for i in range(8)]
        total = " + ".join(f"v{i}" for i in range(8))
        body = "\n".join([*reads, f"acc = acc + {total}"])
        source = source.replace(original, f"for group in 0..{messages // 8} {{\n{body}\n}}")
    ssa = emit_c11_source(source, via_ssa=True)
    if batch_recvs and "goto _lf_batch_received_" not in ssa:
        raise RuntimeError("W7 with adjacent receives requires a generated batch")
    if batch_sends and "goto _lf_batch_sent_" not in ssa:
        raise RuntimeError("W7 with adjacent sends requires a generated batch")
    from lanflow.stage_fusion import DEFAULT_STAGE_FUSION
    alternate = emit_c11_ssa_source(source, fuse_stages=not DEFAULT_STAGE_FUSION)
    spawn = "lf_runtime_spawn_coro(_lf_ssa_task_stage_"
    stages = 2 if DEFAULT_STAGE_FUSION and not batch_recvs else 3
    other_stages = 2 if not DEFAULT_STAGE_FUSION and not batch_recvs else 3
    if ssa.count(spawn) != stages or alternate.count(spawn) != other_stages:
        raise RuntimeError("Unexpected W7 stackless stage count")
    variants = {"ssa_zero": 0, "ssa_default": None}
    if batch_recvs:
        variants["ssa_recv_enabled"] = None
    code = dict.fromkeys(variants, ssa)
    if stages != other_stages:
        comparison = "ssa_unfused" if DEFAULT_STAGE_FUSION else "ssa_fused"
        variants[comparison] = None
        code[comparison] = alternate
    binaries = {"ast": build(folder, "ast", emit_c11_source(source))}
    for name, retries in variants.items():
        binaries[name] = build(folder, name, code[name], retries, enable_recv=name == "ssa_recv_enabled")
    if batch_sends or batch_recvs:
        binaries["ssa_no_batch"] = build(folder, "ssa_no_batch", ssa, disable_batch=True)
    times = {name: [] for name in binaries}
    order = list(binaries)
    rng = random.Random(7)
    for iteration in range(runs + 1):
        rng.shuffle(order)
        for name in order:
            ms, _ = run(binaries[name], checksum)
            if iteration:
                times[name].append(ms)

    counters = {}
    fields = ["send", "recv", "park_send", "park_recv", "requeue"]
    for name, retries in variants.items():
        exe = build(folder, name + "_trace", code[name], retries, trace=True, enable_recv=name == "ssa_recv_enabled")
        samples = []
        for _ in range(5):
            _, err = run(exe, checksum)
            counts = list(map(int, err.split()))
            sent, received, full, empty, resumed = counts
            if sent != (code[name].count(spawn) - 1) * messages or received != sent or full + empty != resumed:
                raise RuntimeError(f"Unexpected W7 counts {counts}")
            samples.append(counts)
        counters[name] = dict(zip(fields, map(statistics.median, zip(*samples))))
    return {"ssa_stages": stages, "capacity": capacity, "messages": messages, "checksum": checksum, "runs": runs,
            "median_ms": {k: round(statistics.median(v), 3) for k, v in times.items()},
            "trace_medians": counters}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capacity", type=int, nargs="+", default=[64])
    parser.add_argument("--messages", type=int, default=10000)
    parser.add_argument("--runs", type=int, default=15)
    parser.add_argument("--batch-sends", action="store_true", help="send in groups of eight and time an SSA build with batching disabled")
    parser.add_argument("--batch-recvs", action="store_true", help="receive in groups of eight and compare with batching disabled")
    args = parser.parse_args()
    if (args.batch_sends or args.batch_recvs) and args.messages % 8:
        parser.error("batch mode requires a multiple of eight messages")
    if not 1 <= args.messages <= 37000 or min(args.capacity) < 1 or args.runs < 1:
        parser.error("use positive capacities and runs, and 1..37000 messages for an Int32 checksum")
    with tempfile.TemporaryDirectory() as tmp:
        for capacity in args.capacity:
            print(json.dumps(measure(Path(tmp), capacity, args.messages, args.runs, args.batch_sends, args.batch_recvs)), flush=True)
