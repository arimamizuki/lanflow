"""Check the graph proof, the generated executable and native outcome. No timings."""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import tempfile

HERE = Path(__file__).resolve().parent
BASE = (HERE / "experimental_plan.lf").read_text(encoding="utf8")
def positive():
    yield "three",BASE,476
    yield "zero",BASE.replace("0..17","0..0"),0
    yield "edges_scrambled",BASE.replace("gen -> relay\n                  relay -> finish","relay -> finish\n                  gen -> relay"),476
    yield "without_explicit_close",BASE.replace("    close(outq)\n",""),476
    yield "direct",re.sub(r"stage relay.*?(?=stage finish)","",BASE,flags=re.S).replace("gen -> relay\n                  relay -> finish","gen -> finish"),153
    yield "wrap",BASE.replace("i+1","2147483647").replace("acc = acc+x","acc = acc ^ x"),2147483646
    yield "negative_word",BASE.replace("i+1","0-715827883").replace("acc = acc+x","acc = acc ^ x"),-2147483648
    extra=BASE[BASE.index("stage relay"):BASE.index("stage finish")].replace("stage relay(","stage second(")
    yield "four",BASE.replace("stage finish",extra+"stage finish").replace("relay -> finish","relay -> second\n                  second -> finish"),1445
def negative():
    yield "count_mismatch",BASE.replace("0..17","0..18",1)
    yield "variable_loop",BASE.replace("for i in 0..17","let n = 17 for i in 0..n",1)
    yield "early_close",BASE.replace("    for i in 0..17","    close(outq)\n    for i in 0..17",1)
    yield "source_hidden_trap",BASE.replace("send(outq,i+1)","let z: Option<Int32> = none() send(outq,unwrap(z))")
    yield "source_division",BASE.replace("send(outq,i+1)","send(outq,1/(i-1))")
    yield "sink_narrow",BASE.replace("let x: Int32 = recv(q) acc = acc+x","let x: UInt8 = recv(q) acc = acc+1")
    yield "relay_narrow",BASE.replace("let x = recv(a) send(b,x*3+1)","let x: UInt8 = recv(a) send(b,42)")
    yield "sink_additional_store",BASE.replace("acc = acc+x","acc = acc+x atomic_store(answer,acc)")
    yield "main_alias",BASE.replace("    stream(result)","    let alias = result\n    stream(alias)")
    yield "main_reads_before_join",BASE.replace("    stream(result)","    let x = atomic_load(result)\n    stream(result)")
    yield "main_task",BASE.replace("    stream(result)","    spawn { atomic_add(result,1) }\n    stream(result)")
    yield "extra_pipeline_call",BASE.replace("    stream(result)","    stream(result)\n    stream(result)")
    yield "sink_atomic_alias",BASE.replace("atomic_store(answer,acc)","let alias = answer atomic_store(alias,acc)")
    yield "extra_stage_effect",BASE.replace("let x = recv(a)","defer { let y = 1 } let x = recv(a)")
    yield "external_input",BASE.replace("stage gen(outq: Channel<Int32>)","stage gen(outq: Channel<Int32>, k: Int32)").replace("stream(result)","stream(1,result)")
    yield "main_io",BASE.replace("stream(result)","stream(result) print(7)").replace("fn main() -> Int32 effects {concurrency}","fn main() -> Int32 effects {concurrency,io}")
    yield "feedback",BASE.replace("gen -> relay","feedback gen -> relay")
    fork=BASE.replace("stage relay(a:","stage relay(a:").replace("stage gen(outq: Channel<Int32>)","stage gen(outq: Channel<Int32>, extra: Channel<Int32>)").replace("stage finish(q: Channel<Int32>, answer:","stage finish(q: Channel<Int32>, extra: Channel<Int32>, answer:").replace("gen -> relay","gen -> finish\n                  gen -> relay")
    yield "branched",fork

def run(args,cwd):
    return sp.run(args,cwd=cwd,capture_output=True,timeout=30)
def ok(args,cwd):
    p=run(args,cwd)
    if p.returncode:raise RuntimeError(f"{args}: {p.stdout[:400]} {p.stderr[:400]}")
    return p.stdout

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--compiler",type=Path,required=True)
    p.add_argument("--host",type=Path,default=HERE/"experimental"/"plan_runtime.c")
    p.add_argument("--clang",default=shutil.which("clang-20") or shutil.which("clang"))
    p.add_argument("--opt",default=shutil.which("opt-20") or shutil.which("opt"))
    a=p.parse_args();front=a.compiler.resolve();runtime=front.with_name("llvm_runtime.o");host=a.host.resolve(strict=True)
    with tempfile.TemporaryDirectory() as tmp:
        w=Path(tmp);lf=w/"case.lf"; exe=w/("case.exe" if os.name=="nt" else "case"); thread=[] if os.name=="nt" else ["-pthread"]
        def link(ir,lib,level):
            path=w/"app.ll";path.write_bytes(ir)
            ok([a.clang,"-O"+level,path,lib,*thread,"-o",exe],w)
        for name,src,want in positive():
            lf.write_bytes(src.encode())
            plan=ok([front,lf,"--emit-pipeline-plan"],w);native=ok([front,lf,"--emit-llvm"],w)
            assert b"define i32 @lf_plan_execute(" in plan and b"@lf_plan_execute(" not in native
            if a.opt:
                path=w/"verify.ll";path.write_bytes(plan);ok([a.opt,"-passes=verify","-disable-output",path],w)
            for level in ("0","3"):
                for ir,lib in ((plan,host),(native,runtime)):
                    link(ir,lib,level)
                    actual=run([exe],w).returncode
                    assert actual in ((want,want&0xffffffff) if os.name=="nt" else (want&255,)),(name,level,actual,want)
                # The CLI previously tested the exact emitted main. For this
                # second executable rename only that entry symbol so a C caller
                # can check all 32 result bits and fresh independent snapshots.
                assert plan.count(b"define i32 @main()")==1
                probe_ir=w/"probe.ll";probe_ir.write_bytes(plan.replace(b"define i32 @main()",b"define i32 @original_plan_main()"))
                check=w/"probe.c"
                check.write_text("#include <stdint.h>\nextern int32_t lf_plan_execute(int32_t*);\nint main(void){int32_t o[4]={-1,-2,-3,-4};for(int i=0;i<3;i++){if(lf_plan_execute(o) || (uint32_t)o[3]!="+str(want&0xffffffff)+"u)return 1; o[3]=12345;}return 0;}\n")
                ok([a.clang,"-O"+level,probe_ir,check,host,*thread,"-o",exe],w)
                ok([exe],w)
            print(name,"plan == native",want)
        for name,src in negative():
            lf.write_bytes(src.encode())
            ordinary=ok([front,lf,"--emit-llvm"],w)
            reject=run([front,lf,"--emit-pipeline-plan"],w)
            assert reject.returncode==1 and reject.stdout.strip()==b"err unsupported experimental pipeline plan; use --emit-llvm",(name,reject.stdout[:400])
            if name=="sink_narrow":
                bad=src.replace("send(outq,i+1)","send(outq,0-700)")
                lf.write_bytes(bad.encode());ordinary=ok([front,lf,"--emit-llvm"],w)
                for level in ("0","3"):
                    link(ordinary,runtime,level)
                    assert run([exe],w).returncode in (-4,-1073741795,0xc000001d)
            print(name,"whole plan rejected")
if __name__=="__main__":main()
