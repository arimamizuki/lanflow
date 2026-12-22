"""Validate symbolic plan metadata and real explicitly scheduled applications. No timings."""
import argparse
from pathlib import Path
import os
import subprocess as sp
import sys
import tempfile
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/"experimental"))
from plan_work import evaluate,read_tables
BASE=(HERE/"experimental_local_plan.lf").read_text(encoding="utf8")
HEAD=BASE.index("fn sample(")
TAIL=BASE.index("stage feed")
def program(body,actual="bias"):
    helper="fn sample(raw:Bytes,i:Int32,k:Int32)->Int32 {"+body+"}\n"
    return BASE[:HEAD]+helper+BASE[TAIL:].replace("sample(raw,i)","sample(raw,i,"+actual+")")
INIT="var v:Int32=bytes_at(raw,i) "
RET=" return v"
LOOP="for j in 0..k {v=v+1}"
EXACT=program(INIT+LOOP+RET)
def run(args):
    return sp.run(list(map(str,args)),capture_output=True,timeout=90)
def ok(args):
    p=run(args)
    if p.returncode:raise AssertionError((args,p.returncode,p.stdout[:200],p.stderr[:500]))
    return p.stdout
def gate(build,cc):
    ext=".exe" if os.name=="nt" else ""
    front=build/("lanflow-front"+ext);driver=build/("lanflow-native"+ext)
    with tempfile.TemporaryDirectory(prefix="work-env-") as td:
        d=Path(td);src=d/"local.lf";exe=d/("app"+ext);dest=d/"out.ll"
        def artifact(src_text):
            src.write_bytes(src_text.encode())
            p=ok([front,src,"--emit-parallel-pipeline-plan"])
            assert p==ok([front,src,"--probe-parallel-pipeline-plan"])
            serial=ok([front,src,"--emit-pipeline-plan"])
            assert b"call i32 @lf_plan_run_v2_parallel(" in p and b"@lf_plan_run_v2_parallel(" not in serial
            assert read_tables(serial.decode())==read_tables(p.decode())
            return p.decode()
        cases={
            "direct-capture":(EXACT,lambda k:[max(0,k)+1,max(0,k)+1],1,1),
            "literal":(program(INIT+LOOP+RET,"3"),lambda k:[4,4],1,1),
            "unknown-wrapping-bound":(program(INIT+LOOP.replace("0..k","0..(k-1)")+RET),lambda k:[2,None],1,1),
            "nonlinear":(program(INIT+"for a in 0..k {"+LOOP+"}"+RET),lambda k:[1,None],1,1),
            "conditional":(program(INIT+"if i>=0 && bytes_at(raw,i)>1 {v=v+1}"+RET),lambda k:[3,5],1,2),
            "checked-overflow":(program(INIT+LOOP.replace("0..k","0..2147483647")+LOOP.replace("0..k","0..2147483647").replace("for j","for h")+RET),lambda k:[2147483647,None],1,1)}
        for name,(source,expected,lo,hi) in cases.items():
            ir=artifact(source)
            for n,k in [(0,2),(-4,3),(7,-1),(500,5),(2147483647,2147483647)]:
                stage=evaluate(ir,[n,k])["stages"]
                per=stage[0]["per_item"];whole=stage[0]["whole_stage"]
                assert per["operators"]==expected(k),(name,n,k,per)
                assert per["byte_at_queries"]==[lo,hi]
                assert stage[1]["per_item"]["operators"]==[2,2]
                assert stage[2]["per_item"]["operators"]==[2,3]
                assert whole["byte_at_queries"]==[max(n,0)*lo,max(n,0)*hi]
                if n<=0:assert all(v==[0,0] for v in whole.values())
            print(name,"conservative source-work bounds verified")
        ir=artifact(program("return bytes_len(raw)"))
        assert evaluate(ir,[1,1])["stages"][0]["per_item"]["byte_length_queries"]==[1,1]
        for args in ([1],[1,2**31]):
            try:evaluate(ir,args)
            except ValueError:pass
            else:raise AssertionError(args)
        for bad in (ir.replace("workshape1_","noshape_"),ir.replace("i32 -1,i32 1,i32 1","i32 -7,i32 1,i32 1",1)):
            try:read_tables(bad)
            except ValueError:pass
            else:raise AssertionError("accepted malformed metadata")
        for rejected in ((HERE/"experimental_plan.lf").read_text(encoding="utf8"),program("return 1/(i-1)")):
            src.write_bytes(rejected.encode())
            assert run([front,src,"--probe-parallel-pipeline-plan"]).returncode==3
            strict=run([front,src,"--emit-parallel-pipeline-plan"]);assert strict.returncode==1 and b"define " not in strict.stdout
        src.write_bytes(b"fn main()->Int32{return missing}")
        assert run([front,src,"--probe-parallel-pipeline-plan"]).returncode==1
        # Keep the original argv/print path and compile the same real module,
        # never substitute an entry symbol or a synthetic callback.
        src.write_bytes(EXACT.encode())
        for opts in (["--opt","0"],["--opt","3"],["--opt","3","--lto"]):
            baseline=None
            for mode in ([],["--pipeline-plan"],["--pipeline-plan","--pipeline-schedule","parallel"]):
                ok([driver,src,"build",*opts,*mode,"--clang",cc,"-o",exe])
                rows=[]
                for a in ("","a","ABC","h"*120):
                    got=ok([exe,a]);rows.append(got)
                    data=a.encode()
                    def calc(n,b):
                        vv=[((data[i] if 0<=i<len(data) else -1)+max(0,b)+b)*3-b for i in range(max(0,n))]
                        return [sum(x>=b for x in vv),sum(vv)]
                    ref=calc(len(data)+2,7)+calc(-len(data)-1,31)+calc(len(data)+1,2)
                    assert [int(x) for x in got.splitlines()]==ref
                if baseline is None:baseline=rows
                else:assert rows==baseline
            print(opts,"native / serial / parallel maps and callback ordering agree")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--build",type=Path,required=True);p.add_argument("--clang",required=True);a=p.parse_args()
    gate(a.build.resolve(),a.clang)

