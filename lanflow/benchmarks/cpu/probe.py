"""Assemble a non-executable i386 data fixture and check LanFlow device state."""
import argparse
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from lanflow.compiler import run_source

FIXTURE = bytes.fromhex("b8 00000000 05 00010000 3d 00030000 75 f4 e410 e611 f4")
# Expected columns are reason, next pc, EAX, zero flag, ticks, last byte, writes.
CASES = [
    ("clock_loop", FIXTURE, 20, (0,22,778,1,13,10,1)),
    ("budget_before_halt", FIXTURE, 12, (1,21,778,1,12,10,1)),
    ("wrap_and_skip", bytes.fromhex("b8 00ffffff 05 00010000 75 01 f4 00"), 6, (0,13,0,1,4,-1,0)),
    ("positive_jump", bytes.fromhex("eb 01 90 f4"), 5, (0,4,0,0,2,-1,0)),
    ("negative_target",bytes.fromhex("eb fd"),4,(2,-1,0,0,1,-1,0)),
    ("timeout",bytes.fromhex("eb fe"),255,(1,0,0,0,255,-1,0)),
    ("immediate_eof",bytes.fromhex("b8 00 01 02"),4,(3,0,0,0,0,-1,0)),
    ("port_eof",bytes.fromhex("e4"),4,(3,0,0,0,0,-1,0)),
    ("unknown_device",bytes.fromhex("e6 12 f4"),10,(4,0,0,0,0,-1,0)),
    ("unsupported",bytes.fromhex("90 f4"),1,(5,0,0,0,0,-1,0)),
    ("two_writes",bytes.fromhex("b8 78563412 e611 e410 e611 f4"),10,(0,12,305419778,0,5,2,2)),
    ("no_budget",bytes.fromhex("f4"),0,(1,0,0,0,0,-1,0)),
]


def program():
    parts=[(HERE/"step.lf").read_text(encoding="utf8"),"fn main() -> Int32 {"]
    for i,(_,code,budget,_) in enumerate(CASES):
        parts.append(f'    let code{i}: Array<UInt8> = [{", ".join(map(str,code))}]')
        parts.append(f'    show(execute(code{i}, {budget}))')
    return "\n".join(parts)+"\n    return 0\n}\n"


def expected():
    return "".join(f"{x}\n" for *_,state in CASES for x in state)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--build",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    p.add_argument("--clang",default=shutil.which("clang") or shutil.which("clang-20"))
    p.add_argument("--objcopy",default=shutil.which("llvm-objcopy") or shutil.which("objcopy"))
    args=p.parse_args()
    if not args.clang or not args.objcopy:
        p.error("clang and objcopy required")
    b=args.build.resolve(strict=True)
    out=args.output.resolve()
    out.mkdir(parents=True,exist_ok=False)
    ext=".exe" if os.name=="nt" else ""
    data=dict(kind="IA-32 device probe only",cases=[],checks={})
    def save():
        (out/"states.json").write_bytes((json.dumps(data,indent=2)+"\n").encode())
    def run(cmd):
        r=subprocess.run(cmd,cwd=out,capture_output=True,encoding="utf8",errors="replace",timeout=60)
        with (out/"commands.jsonl").open("a",encoding="utf8") as fp:
            fp.write(json.dumps(dict(args=list(map(str,cmd)),status=r.returncode,
                                     stdout=r.stdout,stderr=r.stderr))+"\n")
        if r.returncode:
            raise RuntimeError(r.stderr[:1200] or r.stdout[:1200])
        return r
    def check(label,output):
        fields=list(map(int,output.splitlines()))
        for i,case in enumerate(data["cases"]):
            case[label]=fields[i*7:i*7+7]
        data["checks"][label]=output==expected()
        save()
        if not data["checks"][label]:
            raise ValueError(label)
    run([args.clang,"-target","i386-unknown-none-elf","-c",HERE/"device.s","-o","device.o"])
    run([args.objcopy,"-O","binary","-j",".text","device.o","device.bin"])
    if (out/"device.bin").read_bytes()!=FIXTURE:
        raise ValueError("different instruction encoding")
    for name,code,budget,state in CASES:
        data["cases"].append(dict(name=name,code=code.hex(),budget=budget,expected=list(state)))
    source=program()
    path=out/"probe.lf"
    path.write_bytes(source.encode())
    data["source_sha256"]=hashlib.sha256(path.read_bytes()).hexdigest()
    save()
    buf=io.StringIO()
    with contextlib.redirect_stdout(buf):
        status=run_source(source)
    if status!=0:
        raise ValueError(status)
    check("interpreter",buf.getvalue())
    r=run([b/("lanflow-native"+ext),path,"emit-llvm","--verbose","-o",out/"probe.ll"])
    if "backend: selfhost SSA -> LLVM" not in r.stderr:
        raise ValueError("unconfirmed direct backend")
    for level in ("O0","O3"):
        exe=out/(level+ext)
        run([args.clang,"-"+level,"-Wno-override-module","probe.ll",b/"llvm_runtime.o",
             *([] if ext else ["-pthread","-lm"]),"-o",exe])
        check(level,run([exe]).stdout)
    print(len(CASES),data["checks"])


if __name__ == "__main__":
    main()
