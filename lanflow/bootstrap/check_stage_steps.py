"""Build experimental step modules, verify eligibility and drive the ACK ABI.
No performance measurements. Normal LLVM emission must not contain this path.
"""
import argparse
from pathlib import Path
import subprocess as sp
import tempfile
import shutil
import sys

SRC = Path(__file__).with_name("experimental_step_relay.lf")
BODY = SRC.read_text(encoding="utf8")
def shape(src, symbol="relay"):
    return src.replace("stage relay(", f"stage {symbol}(")
def run(*args, cwd=None):
    p=sp.run(args, capture_output=True, cwd=cwd, timeout=45)
    if p.returncode: raise RuntimeError(f"{args}: {p.stdout[:500]} {p.stderr[:500]}")
    return p.stdout

# All negative fixtures are valid source programs, not front-end errors.
def cases():
    yield "relay",BODY,True
    yield "zero",BODY.replace("0..17","0..0"),True
    yield "xor",BODY.replace("(x*3)+1","x ^ 7").replace("    close(b)\n",""),True
    yield "unannotated", BODY.replace("let x: Int32", "let x"),True
    for ty in ("UInt8","UInt16","UInt32","UInt64"):
        yield "converted_"+ty,BODY.replace("let x: Int32","let x: "+ty).replace("(x*3)+1","42"),False
    yield "division",BODY.replace("(x*3)+1","x / 3"),False
    yield "second_read",BODY.replace("(x*3)+1","x + recv(a)"),False
    yield "loop_index",BODY.replace("(x*3)+1","x + i"),False
    yield "extra_write",BODY.replace("send(b, (x*3)+1)","send(b,x+0) send(b,7)"),False
    yield "early_close",BODY.replace("    for i","    close(b)\n    for i"),False
    yield "reverse_ports",BODY.replace("recv(a)","recv(b)").replace("send(b,","send(a,"),False
    yield "helper","fn twice(x:Int32) -> Int32 { return x+x }\n"+BODY.replace("(x*3)+1","twice(x)"),False
    yield "async",BODY.replace("    for i","    spawn { let unrelated = 1 }\n    for i"),False
    yield "conditional",BODY.replace("send(b, (x*3)+1)","if x > 0 { send(b,x) }"),False
    yield "atomic",BODY.replace("    for i","    let shared = atomic(0)\n    for i").replace("send(b, (x*3)+1)","atomic_add(shared,x) send(b,x)"),False
    yield "fault",BODY.replace("send(b, (x*3)+1)","let absent: Option<Int32> = none() send(b, unwrap(absent))"),False
    yield "defer",BODY.replace("    for i","    defer { close(b) }\n    for i"),False

HARNESS=r"""
#include <stdint.h>
#include <stdio.h>
#include <limits.h>
#include <string.h>
typedef int32_t (*Step)(int32_t*,int32_t,int32_t);
extern int32_t lf_step_relay(int32_t*,int32_t,int32_t);
extern int32_t lf_step_xor(int32_t*,int32_t,int32_t);
extern int32_t lf_step_zero(int32_t*,int32_t,int32_t);
#define CHECK(x) do { if(!(x)){fprintf(stderr,"failed line %d\n",__LINE__);return 1;} }while(0)
static int stable(Step s, int32_t *f, int req) {
    int32_t before[3]; memcpy(before,f,sizeof before);
    for(int ev=-1;ev<=5;++ev) {
        if(ev==req+1 && req!=3)continue;
        if(s(f,ev,123)!=(ev==0?req:-1) || memcmp(f,before,sizeof before))return 0;
    }
    return 1;
}
int main(void){
    int32_t a[3]={0}, b[3]={0}, z[3]={0};
    CHECK(stable(lf_step_zero,z,2));
    CHECK(lf_step_zero(z,3,0)==3 && stable(lf_step_zero,z,3));
    for(int i=0;i<17;++i){
        int32_t x=(i%2)?INT32_MAX:INT32_MIN;
        CHECK(stable(lf_step_relay,a,0) && stable(lf_step_xor,b,0));
        CHECK(lf_step_relay(a,1,x)==1 && (uint32_t)a[2]==(uint32_t)x*3u+1u);
        CHECK(lf_step_xor(b,1,i)==1 && b[2]==(i^7));
        CHECK(stable(lf_step_relay,a,1) && stable(lf_step_xor,b,1));
        // Full output causes no ACK. Abandoning or polling a pending frame
        // cannot consume from the other invocation or replay its arithmetic.
        CHECK(lf_step_xor(b,2,999)==(i==16?3:0));
        CHECK(lf_step_relay(a,2,-1)==(i==16?2:0));
        CHECK(a[0]==i+1 && b[0]==i+1);
    }
    CHECK(stable(lf_step_relay,a,2) && lf_step_relay(a,3,0)==3);
    CHECK(stable(lf_step_relay,a,3) && stable(lf_step_xor,b,3));
    puts("step-abi-ok");return 0;
}
"""
def converted_pipeline():
    relay=BODY.split("fn main()",1)[0].replace("0..17","0..1").replace("let x: Int32","let x: UInt8").replace("(x*3)+1","42")
    return relay+"""
stage upstream(q: Channel<Int32>) capacity 1 effects {concurrency} { send(q,VALUE) }
stage sink(q: Channel<Int32>, answer: Atomic<Int32>) capacity 1 effects {concurrency} {
    atomic_store(answer,recv(q))
}
pipeline job { upstream -> relay
               relay -> sink }
fn main() -> Int32 effects {concurrency} { let a = atomic(0) job(a) return atomic_load(a) }
"""

def main():
    p=argparse.ArgumentParser(__doc__)
    p.add_argument("--compiler",required=True,type=Path)
    p.add_argument("--clang",default=shutil.which("clang-20") or shutil.which("clang"))
    p.add_argument("--verifier",default=shutil.which("opt-20") or shutil.which("opt"))
    p.add_argument("--runtime",type=Path,help="matching ordinary runtime.o (defaults to beside compiler)")
    a=p.parse_args(); front=a.compiler.resolve(); runtime=(a.runtime or front.with_name("llvm_runtime.o")).resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="lf-steps-") as folder:
        w=Path(folder); modules=[]
        for name,src,ok in cases():
            path=w/(name+".lf"); path.write_bytes(shape(src,name if ok else "case_"+name).encode())
            ir=run(front,path,"--emit-stage-steps")
            assert (b"define i32 @lf_step_" in ir)==ok, name
            assert b"@lf_step_" not in run(front,path,"--emit-llvm"), name
            if ok:
                mod=w/(name+".ll");mod.write_bytes(ir);modules.append(mod)
                if a.verifier:run(a.verifier,"-passes=verify","-disable-output",mod)
            print(name, "eligible" if ok else "fallback")
        c=w/"probe.c";c.write_text(HARNESS)
        for level in ("0","3"):
            exe=w/("probe"+(".exe" if sys.platform=="win32" else ""))
            run(a.clang,"-O"+level,c,*modules,"-o",exe)
            assert run(exe).strip()==b"step-abi-ok"
            print("O"+level,"ACK/POLL/frame isolation verified")
            for value,expected in (("7",42),("-1",None)):
                lf=w/"fallback.lf"; ir=w/"fallback.ll"
                lf.write_text(converted_pipeline().replace("VALUE",value))
                assert b"define i32 @lf_step_relay" not in run(front,lf,"--emit-stage-steps")
                ir.write_bytes(run(front,lf,"--emit-llvm"))
                run(a.clang,"-O"+level,ir,runtime,"-o",exe,*([] if sys.platform=="win32" else ["-pthread"]))
                rc=sp.run([exe],cwd=w,timeout=15,capture_output=True).returncode
                if expected is None:
                    # SIGILL on our ELF/COFF targets. An arbitrary compiler or
                    # linking failure is not evidence of a checked conversion.
                    assert rc in (-4, -1073741795, 0xc000001d), (value,level,rc)
                else: assert rc==expected,(value,level,rc)
            print("O"+level,"excluded narrowing: safe input returns 42; -1 traps")
if __name__=="__main__":main()
