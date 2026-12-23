"""Segmented resume runner for R16 inner Linux boot iteration.
Resumes from a verified snapshot (e.g. logs/entry-run/pre.snap) in bounded
chunks so per-process arena memory stays low, extracts live UART bytes, and
stops cleanly on completion (stop=1) or any model stop (stop=2/3).
"""
from pathlib import Path
import os, sys, subprocess as sp, time, psutil

R = Path(__file__).resolve().parents[1]
IM = R / "images"
EXE = R / "bin" / "boot_raw.exe"

def main():
    if len(sys.argv) < 5:
        print("usage: run_resume.py <tag> <start_snap> <start_ticks> <chunk> [max_ticks]")
        sys.exit(64)
    tag = sys.argv[1]
    start_snap = Path(sys.argv[2]).resolve()
    cur_ticks = int(sys.argv[3])
    chunk = int(sys.argv[4])
    max_ticks = int(sys.argv[5]) if len(sys.argv) > 5 else 60000000

    out = R / "logs" / tag
    out.mkdir(parents=True, exist_ok=True)
    uart_path = out / "uart.bin"
    uart_bytes = bytearray()
    uart_line = bytearray()

    saved = start_snap
    seg = 0
    t0 = time.monotonic()

    while cur_ticks < max_ticks:
        target = min(cur_ticks + chunk, max_ticks)
        end_snap = out / f"rolling-{seg % 2}.snap"
        log_path = out / f"seg-{seg:04d}.txt"
        env = {k: v for k, v in os.environ.items() if not k.startswith("LANFLOW_")}
        env.update(
            LANFLOW_RAM_BLOB=str(IM / "kernel.raw"),
            LANFLOW_SNAP_READ=str(saved),
            LANFLOW_SNAP_WRITE=str(end_snap),
        )
        t_seg = time.monotonic()
        peak = 0
        rr = "normal"
        with log_path.open("wb") as f:
            p = sp.Popen(
                [str(EXE), str(IM / "kernel.map"), "quiet", str(target)],
                stdout=f,
                stderr=sp.STDOUT,
                env=env,
            )
            proc = psutil.Process(p.pid)
            while p.poll() is None:
                try:
                    m = proc.memory_info()
                    peak = max(peak, getattr(m, "peak_pagefile", m.rss))
                except psutil.NoSuchProcess:
                    break
                if peak > 900 * 2**20 or time.monotonic() - t_seg > 120:
                    rr = "guard"
                    p.kill()
                    break
                time.sleep(0.02)
            rc = p.wait()

        text = log_path.read_text(encoding="utf-8", errors="replace")
        lines = text.splitlines()
        last_stop = next((x for x in reversed(lines) if x.startswith("stop=")), "")
        last_conf = next((x for x in reversed(lines) if x.startswith("confirmed=")), "")
        exits_seen = [x for x in lines if x.startswith("event=NESTED_EXIT")]
        for x in lines:
            if x.startswith("uart_byte="):
                b = int(x.split("=", 1)[1].strip()) & 0xFF
                uart_bytes.append(b)
                if b == 10:
                    print("[UART]", uart_line.decode("utf-8", errors="replace"), flush=True)
                    uart_line.clear()
                elif b != 13:
                    uart_line.append(b)
        uart_path.write_bytes(uart_bytes)
        dt = time.monotonic() - t_seg
        print(
            f"[seg {seg:03d}] target={target} rc={rc} rr={rr} wall={dt:.2f}s peak={peak//(1024*1024)}MiB "
            f"exits_logged={len(exits_seen)} | {last_conf or last_stop[:120]}",
            flush=True,
        )
        if rr != "normal" or rc not in (0, 2) or not last_stop:
            print("=== ABNORMAL EXIT ===", flush=True)
            for x in lines[-30:]:
                print(x, flush=True)
            sys.exit(1)
        if not (last_stop.startswith("stop=4 ") and "explicit safety step budget" in last_stop):
            print("=== TERMINAL STOP ===", flush=True)
            if uart_line:
                print("[UART]", uart_line.decode("utf-8", errors="replace"), flush=True)
            for x in lines[-25:]:
                print(x, flush=True)
            print(f"Total elapsed: {time.monotonic() - t0:.1f}s, UART bytes: {len(uart_bytes)}", flush=True)
            sys.exit(0 if last_stop.startswith("stop=1 ") else 2)
        saved = end_snap
        cur_ticks = target
        seg += 1

    print(f"Reached max_ticks={max_ticks} in {time.monotonic() - t0:.1f}s", flush=True)

if __name__ == "__main__":
    main()
