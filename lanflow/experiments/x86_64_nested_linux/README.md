# Pure-LanFlow x86-64 Software CPU Emulator (Nested Linux 7.0.0 inside KVM)

## Overview

This directory contains a complete x86-64 software CPU, MMU, LAPIC, UART, and Intel VT-x (VMX/VMCS/EPT) emulator written in **LanFlow** (`model/machine.lf` + `model/execute.lf`, ~5,066 lines of `.lf` code).

Starting from CPU reset (`0xffff0`, tick 0) with zero guest kernel patches and zero host KVM acceleration, it boots:

1. **Outer Linux 7.0.0** inside the LanFlow x86-64 emulator;
2. **KVM** (`kvm_intel` VMX non-root mode with two-stage EPT paging and virtual APIC);
3. **Inner Linux 7.0.0** running inside the outer Linux KVM guest;
4. Inner busybox `/init` (`mount`, `uname -sr`, `dmesg | grep`, `seq 100 | md5sum`, `reboot -f`), triple-fault VM exit (`KVM_EXIT_SHUTDOWN`), and clean outer Linux `reboot: System halted` (`exit status 0`).

## Architecture Highlights

- **Unified VMX Non-Root Execution (`model/machine.lf` + `model/execute.lf`)**:
  - Fast two-stage paging walk (4-level guest page tables + 4/5-level EPT with A/D bit updates) with bit-exact fallback on guest `#PF` and EPT violations/misconfigurations.
  - Full VMCS guest-state save / host-state restore, VM-entry event injection, Posted-Interrupt Descriptor (`PID`) PIR drain, virtual-APIC (`vIRR`/`vISR`/`vTPR`/`vPPR`, `RVI`/`SVI`), EOI virtualization, VMX preemption timer, host external-interrupt exits (`ACK_INTR_ON_EXIT`), interrupt-window exits, and guest exception / IST / CPL3→CPL0 / triple-fault delivery.
  - VMX non-root intercepts: `CPUID`, `RDMSR`/`WRMSR` (with MSR bitmap and virtualized x2APIC MSRs), `IN`/`OUT`/`INS`/`OUTS`, `MOV CR0/CR3/CR4/CR8`, `CLTS`, `MOV DR`, `HLT`, `RDTSC`/`RDTSCP`, `XSETBV`, `WBINVD`/`INVD`, `VMCALL`, `INVLPG`, `PAUSE`.
- **x86-64 User, Vector & Floating-Point Support**:
  - Full x86-64 integer/system instructions, `0x67` (`addr32`), `0x64` (`FS:` TLS), string ops (`REPE`/`REPNE`), BMI1/BMI2.
  - Pure-LanFlow SSE2 / SSSE3 / SSE4.1 / SSE4.2, pure-integer IEEE-754 binary64 scalar FP, and VEX/EVEX AVX2 / AVX-512 subset required by inner busybox/glibc.
- **Two Identical-Semantics RAM Backings**:
  - **Pure LanFlow (`-Mode pure`)**: Compiles `machine.lf + execute.lf` into a standalone binary (`bin/boot.exe`) with zero C source files.
  - **Optional Sparse RAM Backing (`-Mode raw`)**: Uses `model/raw_variant.py` + `model/rawbuf.c` (a 52-line generic 32-bit sparse byte buffer with zero x86/MMU/device logic) and `model/snapshot.inc` for fast, checkpointed cold-from-reset verification runs.

## File Layout

- `model/machine.lf` — CPU state, paging, VMX/VMCS/EPT, LAPIC, UART, interrupts, and system helpers (~3,958 lines).
- `model/execute.lf` — x86-64 instruction decoder and execution engine (~1,108 lines).
- `model/rawbuf.c`, `model/snapshot.inc` — Optional generic sparse physical byte buffer and checkpoint I/O (no x86 semantics).
- `model/raw_variant.py`, `model/snapshot.py` — Generates the sparse-RAM variant from the identical `.lf` sources.
- `model/image.py` — Packages guest firmware ROM + Linux ELF + initramfs into `images/kernel.hex`.
- `model/run_cold.py`, `model/run_resume.py` — Cold-from-reset and checkpoint-resume verification drivers.
- `build.ps1` — Portable PowerShell build script for Windows.
- `logs/r16-cold/summary.json`, `logs/r16-cold/uart.bin` — Verified cold-from-reset run summary and 1,256-byte UART transcript.

> **Excluded Large / Third-Party Artifacts**: Prebuilt `.exe` binaries, Linux 7.0.0 `vmlinux` / `host.cpio` / `kernel.hex` / `kernel.raw` images, 52 MiB rolling `.snap` checkpoints, and verbose per-segment trace logs (`seg-*.txt`) are intentionally excluded from Git. To run locally, place the guest Linux 7.0.0 `vmlinux`, `host.cpio`, and firmware `Image.lean` under `images/` and `reference/`, then build `images/kernel.hex` with `python -B model/image.py`.

## Building

First build the native LanFlow compiler from `lanflow/` (see `lanflow/bootstrap/README.md`), then run:

```powershell
# Pure LanFlow build (zero C files -> bin/boot.exe)
.\build.ps1 -LanFlow ..\..\build\selfhost\lanflow-native.exe -Clang clang -Mode pure

# Both pure LanFlow and optional sparse-RAM build (-> bin/boot.exe + bin/boot_raw.exe)
.\build.ps1 -LanFlow ..\..\build\selfhost\lanflow-native.exe -Clang clang -Mode both
```

## Verified Cold-From-Reset Results (`logs/r16-cold/summary.json`)

- **Pure LanFlow Build**: `bin/boot.exe` compiled cleanly (`484,352` bytes, zero C files).
- **Cold-From-Reset Run (`python -B model/run_cold.py r16-cold 200000 55000000`)**:
  - **Retired Instructions**: `48,170,543` total (`18,879,789` inner Linux instructions, `2,006` VM exits)
  - **Segments**: `241` × 200,000 steps | **Wall Time**: `382.21 s` (~6m 22s) | **Max Peak Memory**: `631 MiB`
  - **Terminal State**: `stop=1`, `final_rc=0`, `pc=0xffffffff80495644` (`HLT reached`)
  - **UART Output (`logs/r16-cold/uart.bin`, 1,256 bytes, SHA-256 `fc4b0243e35d8fe5a380661cfbddfb42b30c4d391adc3ada1cbe20c08c8bb7a5`)**:

```text
[    0.000000] Linux version 7.0.0 (user@x86) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.2) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #1 SMP PREEMPT Thu Jan  1 00:00:00 UTC 2026
[    0.020432] Kernel command line: console=ttyS0 noapic reboot=t panic=-1 loglevel=6 retain_initrd thp_anon=2M:always kvm_intel.nested=0 kvm_amd.nested=0
[    0.021528] random: crng init done
[    0.090920] kvm_amd: CPU 0 isn't AMD or Hygon
host| Linux 7.0.0 starts a virtual machine
guest| [    0.000000] Linux version 7.0.0 (user@x86) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.2) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #1 SMP PREEMPT Thu Jan  1 00:00:00 UTC 2026
guest| [    0.006825] CPU topo: CPU limit of 1 reached. Ignoring further CPUs
guest| [    0.029028] Kernel command line: console=ttyS0 loglevel=6 nosmp retain_initrd reboot=t panic=-1
guest| [    0.029883] random: crng init done
guest| [    0.074566] kvm_intel: VMX not supported by CPU 0
guest| [    0.078217] kvm_amd: CPU 0 isn't AMD or Hygon
guest| Linux 7.0.0
guest| Hypervisor detected: KVM
guest| d632eba71107bf7bc3ec423eab256d78  -
guest| [    0.179702] reboot: Restarting system
guest| [    0.181317] reboot: machine restart
host| the guest has reset
[    0.440966] reboot: System halted
```
