"""Full cold-from-reset verification runner for R16 (tick 0 -> stop=1, rc=0).
Starts from CPU reset vector (0xffff0) with no initial snapshot, runs in
bounded 200k-step segments using rolling snapshots, collects every UART byte,
and verifies all expected Rattle KVM experiment lines.
"""
from pathlib import Path
import os, sys, json, hashlib, subprocess as sp, time, psutil

R = Path(__file__).resolve().parents[1]
IM = R / "images"
EXE = R / "bin" / "boot_raw.exe"

EXPECTED_SUBSTRINGS = [
    "host| Linux 7.0.0 starts a virtual machine",
    "guest| Linux 7.0.0",
    "guest| Hypervisor detected: KVM",
    "guest| d632eba71107bf7bc3ec423eab256d78  -",
    "reboot: Restarting system",
    "reboot: machine restart",
    "host| the guest has reset",
    "reboot: System halted",
]

def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()

def main():
    tag = sys.argv[1] if len(sys.argv) > 1 else "r16-cold"
    chunk = int(sys.argv[2]) if len(sys.argv) > 2 else 200000
    max_ticks = int(sys.argv[3]) if len(sys.argv) > 3 else 55000000

    out = R / "logs" / tag
    out.mkdir(parents=True, exist_ok=True)
    uart_path = out / "uart.bin"
    uart_bytes = bytearray()
    uart_line = bytearray()

    exe_sha = sha256(EXE)
    saved = None
    cur_ticks = 0
    seg = 0
    t0 = time.monotonic()
    max_peak = 0
    last_stop = ""
    final_rc = -1

    while cur_ticks < max_ticks:
        target = min(cur_ticks + chunk, max_ticks)
        end_snap = out / f"rolling-{seg % 2}.snap"
        log_path = out / f"seg-{seg:04d}.txt"
        env = {k: v for k, v in os.environ.items() if not k.startswith("LANFLOW_")}
        env.update(
            LANFLOW_RAM_BLOB=str(IM / "kernel.raw"),
            LANFLOW_SNAP_WRITE=str(end_snap),
        )
        if saved is not None:
            env["LANFLOW_SNAP_READ"] = str(saved)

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
        max_peak = max(max_peak, peak)

        text = log_path.read_text(encoding="utf-8", errors="replace")
        lines = text.splitlines()
        last_stop = next((x for x in reversed(lines) if x.startswith("stop=")), "")
        last_conf = next((x for x in reversed(lines) if x.startswith("confirmed=")), "")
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
        if seg % 20 == 0 or rr != "normal" or not last_stop.startswith("stop=4 "):
            print(
                f"[seg {seg:03d}] target={target} rc={rc} rr={rr} wall={time.monotonic()-t_seg:.2f}s "
                f"peak={peak//(1024*1024)}MiB | {last_conf or last_stop[:120]}",
                flush=True,
            )
        final_rc = rc
        if rr != "normal" or rc not in (0, 2) or not last_stop:
            print("=== ABNORMAL EXIT ===", flush=True)
            for x in lines[-25:]:
                print(x, flush=True)
            sys.exit(1)
        if not (last_stop.startswith("stop=4 ") and "explicit safety step budget" in last_stop):
            break
        saved = end_snap
        cur_ticks = target
        seg += 1

    if uart_line:
        print("[UART]", uart_line.decode("utf-8", errors="replace"), flush=True)
    uart_text = uart_bytes.decode("utf-8", errors="replace")
    matched = {s: (s in uart_text) for s in EXPECTED_SUBSTRINGS}
    summary = {
        "executable_sha256": exe_sha,
        "uart_sha256": sha256(uart_path),
        "uart_bytes": len(uart_bytes),
        "segments": seg + 1,
        "elapsed_s": round(time.monotonic() - t0, 2),
        "max_peak_mib": max_peak // (1024 * 1024),
        "final_rc": final_rc,
        "terminal": last_stop,
        "expected_matched": matched,
        "all_expected_ok": all(matched.values()) and final_rc == 0 and last_stop.startswith("stop=1 "),
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("=== COLD VERIFICATION SUMMARY ===", flush=True)
    print(json.dumps(summary, indent=2), flush=True)
    sys.exit(0 if summary["all_expected_ok"] else 2)

if __name__ == "__main__":
    main()
