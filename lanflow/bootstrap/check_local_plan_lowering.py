"""Non-timed, independent ABI/semantics gate for local resumable regions."""
import argparse
import os
from pathlib import Path
import re
import subprocess as sp
import tempfile

HERE=Path(__file__).resolve().parent
BASE=(HERE/"experimental_local_plan.lf").read_text(encoding="utf8")
CALL="fold(raw,n,k,n,k,n,k,total,hits)"
GRAPH="pipeline another {feed -> relay\n relay -> tally}"
def status(command):
    return sp.run(list(map(str,command)),capture_output=True,timeout=90)
def ok(command):
    p=status(command)
    assert p.returncode==0,(command,p.returncode,p.stdout[:300],p.stderr[:400])
    return p.stdout
def expected(data):
    n=len(data)
    def body(bound,bias):
        values=[(data[i*2+1] if i*2+1<len(data) else -1)*3+bias*2 for i in range(max(0,bound))]
        return [sum(x>=bias for x in values),sum(values)]
    return [*body(n+2,7),*body(-n-1,31),*body(n+1,2)]
def check(build,cc,lto):
    ext=".exe" if os.name=="nt" else ""
    driver=build/("lanflow-native"+ext); front=build/("lanflow-front"+ext)
    valid={
        "ordinary-function":(BASE,1,False),
        "two-distinct-graphs":(BASE.replace("fn measure(",GRAPH+"\nfn measure(").replace(CALL,CALL+"\n    "+CALL.replace("fold(","another(")),2,False),
        "same-region-fallback":(BASE.replace(CALL,CALL+"\n    "+CALL.replace("n,k,n,k,n,k","n+0,k,n,k,n,k")),1,True)}
    invalid={
        "narrow":BASE.replace("let x: Int32 = recv(src)","let x: UInt8 = recv(src)").replace("acc = acc+x","acc = acc+1").replace("if x >= bias","if 0 >= bias"),
        "error-helper":BASE.replace("i*2+1","i/(i-1)"),
        "impure-helper":BASE.replace("fn sample(raw: Bytes, i: Int32) -> Int32 {","fn sample(raw: Bytes, i: Int32) -> Int32 effects {io} { print(i)").replace("capacity 2 effects {concurrency}", "capacity 2 effects {io,concurrency}"),
        "extra-recv":BASE.replace("let x = recv(src)","let x = recv(src)+recv(src)"),
        "early-publication":BASE.replace("acc = acc+x","acc = acc+x atomic_store(total,acc)"),
        "stage-observer":BASE.replace("let x: Int32 = recv(src)","let x: Int32 = recv(src) let viewed = atomic_load(total)"),
        "not-private":BASE.replace("    "+CALL,"    let alias = total\n    "+CALL),
        "result-alias":BASE.replace(CALL,CALL.replace("total,hits","total,total")),
        "mismatched-extent":BASE.replace(CALL,CALL.replace("n,k,n,k,n,k","n,k,n,k,n+1,k")),
        "wrong-update":BASE.replace("atomic_store(count,hits)","atomic_store(count,acc)"),
        "timed-in-stage":BASE.replace("let b = sample(raw,i)","let b = now_ms()").replace("capacity 2 effects {concurrency}", "capacity 2 effects {io,concurrency}")}
    with tempfile.TemporaryDirectory(prefix="local-plan-") as tmp:
        d=Path(tmp);src=d/"program.lf";ir=d/"program.ll";exe=d/("app"+ext)
        for name,(code,graphs,mixed) in valid.items():
            src.write_bytes(code.encode())
            ordinary=ok([front,src,"--emit-llvm"])
            assert b"@lf_plan_run_v2(" not in ordinary
            plan=ok([front,src,"--emit-pipeline-plan"])
            assert plan==ok([front,src,"--probe-pipeline-plan"])
            assert plan.count(b"call i32 @lf_plan_run_v2(")==graphs and plan.count(b"call void @lf_v2_call_")==graphs,(name,graphs)
            if mixed: assert re.search(rb"call ptr @lf_stage\(",plan)
            for opt,flags in [("0",[]),("3",[])]+([("3",["--lto"])] if lto else []):
                for choice in ([],["--pipeline-plan"]):
                    ok([driver,src,"build","--opt",opt,"--clang",cc,*flags,*choice,"-o",exe])
                    assert status([exe]).returncode==2
                    for value in ("","A","abc","xyz012","x"*256):
                        p=ok([exe,value])
                        assert [int(x) for x in p.splitlines()]==expected(value.encode()),(name,opt,value[:10],p)
            print(name,"threaded/selected/independent-oracle correct",flush=True)
        for name,code in invalid.items():
            src.write_bytes(code.encode())
            ordinary=ok([front,src,"--emit-llvm"])
            result=status([front,src,"--probe-pipeline-plan"])
            assert (result.returncode,result.stdout)==(3,b""),(name,result.returncode,result.stdout[:200])
            ok([driver,src,"emit-llvm","--pipeline-auto","-o",ir])
            assert ir.read_bytes().splitlines()==ordinary.splitlines(),name
            print(name,"not scheduled",flush=True)
        src.write_bytes(BASE.replace("let b = sample(raw,i)","let b = missing").encode())
        bad=status([front,src,"--probe-pipeline-plan"])
        assert bad.returncode==1 and b"err " in bad.stdout
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--build",type=Path,required=True);p.add_argument("--clang",required=True);p.add_argument("--lto",action="store_true");a=p.parse_args()
    check(a.build.resolve(),a.clang,a.lto)

