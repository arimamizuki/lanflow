"""Map operand scratch and caller-owned lookup. No timing; exact requested arena bytes."""
import argparse
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

EXE = ".exe" if os.name == "nt" else ""
HERE = Path(__file__).resolve().parent
STATS = """
#define LF_ARENA_STATS
#include "llvm_runtime.c"
int32_t arena_bytes(void){size_t n=0;for(BBlock *p=b_blocks;p;p=p->prev)n+=p->requested;return (int32_t)n;}
"""
CASES = {
    "warm-loop": ("""extern "C" fn arena_bytes()->Int32
fn main()->Int32{
 let k:UInt64=0x100000001 var m:Map<UInt64,Int32>=Map{} m[k]=8
 let a=arena_bytes()
 for i in 0..10000{ if !map_contains(m,k){return 1} m[k]=m[k]+1 }
 let z=arena_bytes()
 print(m[k]) print(z-a) return 0 }""",[10008],0,""),
    "order": ("""fn pick(m:Map<UInt64,UInt64>,k:UInt64)->UInt64 {return m[k]}
fn main()->Int32{ let a:UInt64=1 let b:UInt64=2 let c:UInt64=3
 var t=Map{a:b,b:c,c:a} t[t[a]]=t[t[b]]
 print(t[a] as Int32) print(t[b] as Int32) print(t[c] as Int32) return 0}""",[2,1,1],0,""),
    "snapshots": ("""record R {x:Int32}
fn esc(m:Map<Int32,R>,k:Int32)->R{return m[k]}
fn main()->Int32{var m=Map{1:R{x:7}} let a=m[1] let b=esc(m,1)
 m[1]=R{x:8} print(a.x) print(b.x) print(m[1].x) return 0}""",[7,7,8],0,""),
    "missing": ("""fn main()->Int32{var m:Map<UInt64,Int32>=Map{} let a:UInt64=17 print(m[a]) return 0}""",[],70,"missing key"),
    "widths": ("""fn main()->Int32{
 let a:UInt8=251 let b:UInt16=65530 let c:UInt32=0xfffffffe let d:UInt64=0xf000000000000001
 let x=Map{d:a} let y=Map{c:b} let z=Map{b:c} let w=Map{a:d} let q=Map{d:true} let f=Map{d:0.75}
 if x[d]!=a || y[c]!=b || z[b]!=c || w[a]!=d || !q[d] || f[d]!=0.75{return 1} print(42) return 0 }""",[42],0,""),
}
def run(*args,ok=True):
    p=subprocess.run(list(map(str,args)),capture_output=True,timeout=90)
    if ok and p.returncode: raise ValueError((args,p.returncode,p.stderr[-800:],p.stdout[-250:]))
    return p
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--kit",required=True,type=Path)
    ap.add_argument("--reference",type=Path);a=ap.parse_args()
    kits=[a.kit.resolve()]+([a.reference.resolve()] if a.reference else [])
    cc=(kits[0]/"clang-path.txt").read_text().strip()
    stats=[]
    with tempfile.TemporaryDirectory() as temp:
        d=Path(temp);probe=d/"arena.c";probe.write_text(STATS)
        rt=d/"arena.o";run(cc,"-O2","-std=c11","-pthread","-I",HERE,"-c",probe,"-o",rt)
        for rev,kit in enumerate(kits):
            for name,(src,expect,rc,err) in CASES.items():
                f=d/"test.lf";f.write_text(src.replace(">=","> =") if name in ("warm-loop","missing") else src)
                ll=d/"test.ll";run(kit/("lanflow-native"+EXE),f,"emit-llvm","--locations","-o",ll)
                run(kit/("verify-ssa"+EXE),ll)
                user=ll.read_text().split("define private ")[0]
                if not rev:
                    assert "call void @lf_map_read_into(" in user,(name,"no caller-slot")
                    if name=="warm-loop":
                        assert not re.search(r"call ptr @lf_(?:int|uint|uint64|at)\(",user),name
                        assert user.count("alloca %BV")<=3,(name,user.count("alloca %BV"))
                    if name=="snapshots": assert "call ptr @lf_at(" in user, "escaping record must not be a stack descriptor"
                for opt in ("-O0","-O3"):
                    exe=d/("test"+EXE);run(cc,opt,"-Wno-override-module","-pthread",ll,rt,"-o",exe)
                    p=run(exe,ok=False);out=list(map(int,p.stdout.splitlines()))
                    assert p.returncode==rc and err in p.stderr.decode() and (err or not p.stderr),(name,opt,p)
                    if name=="warm-loop":
                        delta=out.pop()
                        assert delta==0 if not rev else delta>=10000*16,(rev,opt,delta)
                        stats.append({"compiler":"baseline" if rev else "candidate","opt":opt,"requested_bytes_delta":delta})
                    assert out==expect,(name,opt,out,expect)
            print("passed",len(CASES),"cases at O0/O3:", "baseline" if rev else "candidate",flush=True)
    print(json.dumps(stats,indent=2))
if __name__=="__main__":main()
