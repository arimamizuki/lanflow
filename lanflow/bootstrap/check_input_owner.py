"""Test the owner of a dynamic byte plan, using the source language not injected data.

python bootstrap/check_input_owner.py --front FRONT --fallback DRIVER --clang CLANG
    --rt LLVM_RUNTIME --plan-rt PLAN_RUNTIME [--proof-only]
"""
from pathlib import Path
import argparse
import os
import subprocess
import tempfile

GRAPH="""stage feed(q:Channel<Int32>, data:Bytes,n:Int32) capacity 4 effects {concurrency} {
 for i in 0..n { send(q,bytes_at(data,i)) }
}
stage relay(q:Channel<Int32>,out:Channel<Int32>,n:Int32) capacity 3 effects {concurrency} {
 for i in 0..n {let x=recv(q) send(out,x+1)}
}
stage finish(q:Channel<Int32>,n:Int32,answer:Atomic<Int32>) capacity 2 effects {concurrency} {
 var acc:Int32=0
 for i in 0..n {let x:Int32=recv(q) acc=acc+x}
 atomic_store(answer,acc)
}
pipeline flow {feed -> relay
 relay -> finish}
"""
GUARD='let args=program_args() if len(args)<1 {print("need path") return 2}'
FILE=GUARD+" let path=args[0] let cap=file_cap() let txt=unwrap(read_file(cap,path)) let raw=bytes_from_text(txt)"
CLI=GUARD+" let raw=bytes_from_text(args[0])"
SLICE=FILE.replace("let raw=bytes_from_text(txt)","let base=bytes_from_text(txt) let raw=bytes_slice(base,1,4)")
POST=" let n=bytes_len(raw) let dst=atomic(0) flow(raw,n,n,n,dst) print(atomic_load(dst)) return 0"
def source(body,extra=""):
    return GRAPH+extra+"\nfn main()->Int32 effects {io,concurrency}{"+body+"}\n"
POS={"file":source(FILE+POST),"slice":source(SLICE+POST),"cli":source(CLI+POST),
     "return":source(CLI+POST.replace("print(atomic_load(dst)) return 0","return atomic_load(dst)"))}
NEG={key:source(CLI+body) for key,body in {
 "different_extent":POST.replace("flow(raw,n,n,n,dst)","let other=bytes_from_text(\"x\") let m=bytes_len(other) flow(raw,m,m,m,dst)"),
 "out_alias":POST.replace("flow(raw","let alias=dst flow(raw"),
 "narrow_annotation":POST.replace("let n=bytes_len(raw)", "let narrow:UInt8=bytes_len(raw) let n=bytes_len(raw)"),
 "early_load":POST.replace("flow(raw","print(atomic_load(dst)) flow(raw"),
 "early_store":POST.replace("flow(raw","atomic_store(dst,2) flow(raw"),
 "twice":POST.replace("print(atomic_load","flow(raw,n,n,n,dst) print(atomic_load"),
 "mixed_counts":POST.replace("flow(raw,n,n,n,dst)","flow(raw,n,n,1,dst)"),
 "observer":POST.replace("flow(raw","let f=fn()->Int32{return atomic_load(dst)} flow(raw"),
 "two_results":POST.replace("flow(raw","let unused=atomic(0) flow(raw"),
 }.items()}
NEG["ffi"]=source(CLI+POST,'extern "C" fn foreign_probe(x:Int32)->Int32')
NEG["unknown_helper"]=source(CLI+POST,'fn other(a:Int32)->Int32{return a}')

def run(argv):
    return subprocess.run(list(map(str,argv)),capture_output=True,timeout=60)
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--front",required=True);ap.add_argument("--proof-only",action="store_true")
    for key in ["fallback","clang","rt","plan-rt"]:ap.add_argument("--"+key)
    ap.add_argument("--plan-driver",help="also verify explicit production driver emission")
    a=ap.parse_args()
    with tempfile.TemporaryDirectory() as wd:
        d=Path(wd);p=d/"case.lf";ir=d/"case.ll";exe=d/("a.exe" if os.name=="nt" else "a")
        for key,code in {**POS,**NEG}.items():
            p.write_bytes(code.encode())
            # The original proof-only harness tests v1. In production v2
            # four formerly ineligible graphs have a stronger *different*
            # proof; exercise them versus default instead of removing tests.
            upgraded=not a.proof_only and key in ("different_extent","twice","two_results","unknown_helper")
            denied=key in NEG and not upgraded
            ordinary=run([a.front,p,"--emit-llvm","--locations"])
            assert not ordinary.returncode,(key,ordinary.stdout[:300],ordinary.stderr[:200])
            mode="--emit-pipeline-plan"
            exp=run([a.front,p,mode,"--locations"])
            if a.plan_driver and not a.proof_only:
                packed=d/("owner-"+key+".ll")
                native=run([a.plan_driver,p,"emit-llvm","--pipeline-plan","-o",packed])
                if denied: assert native.returncode!=0,key
                else:
                    assert not native.returncode,(key,native.stderr)
                    assert packed.read_bytes().splitlines()==exp.stdout.splitlines(),key
            if denied:
                assert exp.returncode!=0,(key,exp.stdout[:200])
                print("deny",key,flush=True);continue
            assert not exp.returncode,(key,exp.stdout[:300],exp.stderr[:200])
            if a.proof_only:
                assert exp.stdout.strip()==b"accepted",key
                print("prove",key,flush=True);continue
            assert (b"lf_plan_run_v2" if upgraded else b"lf_plan_run_bytes") in exp.stdout
            data=d/"dyn.bin";data.write_bytes(bytes([65,10,66,67,68]))
            # Empty, interior NUL, offset slice, UTF-8 command line, usage and
            # missing files must observe the real main's output and status.
            empty=d/"empty";empty.write_bytes(b""); nul=d/"embedded-nul.txt";nul.write_bytes(b"A\0B")
            kind="cli" if upgraded else key
            calls=[[],["AZ"],[""]] if kind in ("cli","return") else [[],[data],[empty],[d/"missing"],[nul]]
            expected=({"file":[(2,b"need path"),(0,b"281"),(0,b"0"),None,None],
                       "slice":[(2,b"need path"),(0,b"146"),(0,b"0"),None,None],
                       "cli":[(2,b"need path"),(0,b"157"),(0,b"0")],
                       "return":[(2,b"need path"),(157,b""),(0,b"")]})[kind]
            if kind=="cli":
                calls.append(["é"]);expected.append((0,b"366"))
            if key=="different_extent":
                # count = len(other) == 1; access uses the real raw backing,
                # whose length can be zero (-1+1=0), or high-bit UTF-8.
                expected=[(2,b"need path"),(0,b"66"),(0,b"0"),(0,b"196")]
            rawrun=run([a.fallback,p,"emit-llvm","-o",ir]);assert not rawrun.returncode,(key,rawrun.stderr)
            baseline=ir.read_bytes()
            for opt in ["-O0","-O3"]:
                logs=[]
                for code,libs in [(baseline,[a.rt]),(exp.stdout,[a.rt,a.plan_rt])]:
                    ir.write_bytes(code);z=run([a.clang,"-w",opt,"-pthread",ir,*libs,"-o",exe]);assert not z.returncode,z.stderr[:400]
                    rows=[]
                    for args in calls:
                        r=run([exe,*args]);rows.append((r.returncode,r.stdout,r.stderr))
                    logs.append(rows)
                assert logs[0]==logs[1],(key,opt,logs)
                for out,want in zip(logs[0],expected):
                    if want is None:assert out[0]!=0
                    else:assert (out[0],out[1].strip())==want,(key,opt,out,want)
            print("pass",key,flush=True)

if __name__=="__main__": main()
