"""Check a real native driver, never a dummy graph recognizer or mocked extent.
python bootstrap/check_local_plan_owner.py --kit path/to/R8-kit
No timing; the same source goes through the normal driver for each mode.
"""
import argparse, os, pathlib, shutil, subprocess, tempfile

SRC="""fn byteword(raw:Bytes,j:Int32,step:Int32)->Int32 {
 var z:Int32=0
 for d in 0..2 {z=(z<<8)+bytes_at(raw,j*step+d-1)}
 return z
}
stage feed(q:Channel<Int32>,raw:Bytes,n:Int32,k:Int32) capacity 2 effects {concurrency} {
 for i in 0..n {let v=byteword(raw,i,k) send(q,v)}
}
stage sum(q:Channel<Int32>,n:Int32,k:Int32,res:Atomic<Int32>) capacity 2 effects {concurrency} {
 var acc:Int32=0
 for i in 0..n {let v:Int32=recv(q) acc=acc+v}
 atomic_store(res,acc)
}
pipeline flow {feed -> sum}
fn fold(raw:Bytes,n:Int32,k:Int32)->Int32 effects {concurrency} {
 let dst=atomic(0)
 flow(raw,n,k,n,k,dst)
 return atomic_load(dst)
}
fn legacy(raw:Bytes,n:Int32,k:Int32)->Int32 effects {concurrency} {
 let dst=atomic(0)
 flow(raw,n,k,n+0,k,dst)
 return atomic_load(dst)
}
fn main()->Int32 effects {concurrency,io} {
 let args=program_args()
 let raw=bytes_slice(bytes_from_text(args[0]),1,5)
 let n=bytes_len(raw)+3
 let step:Int32=2
 let first=fold(raw,n,step)
 let again=legacy(raw,n,step)
 print(first) print(again)
 return 0
}
"""

def run(*args):
    return subprocess.run(list(map(str,args)),capture_output=True,timeout=90)

def want(text,step,neg=False):
    raw=text.encode("utf-8")[1:5]
    def at(j): return raw[j] if 0<=j<len(raw) else -1
    # All direct arithmetic uses wrapping Int32, including the *index*.
    def i32(x): return (x+0x80000000)%0x100000000-0x80000000
    total=0
    for i in range(-1 if neg else len(raw)+3):
        z=0
        for d in range(2): z=i32((z<<8)+at(i32(i*step+d-1)))
        total=i32(total+z)
    return [str(total),str(total)]

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--kit",required=True)
    a=p.parse_args()
    k=pathlib.Path(a.kit).resolve()
    driver=k/("lanflow-native.exe" if os.name=="nt" else "lanflow-native")
    clang=(k/"clang-path.txt").read_text().strip()
    positives={
      "dyn":(SRC,2,False),
      "wrapping_index":(SRC.replace("step:Int32=2","step:Int32=2147483647"),2147483647,False),
      "negative_count":(SRC.replace("bytes_len(raw)+3","bytes_len(raw)-100"),2,True),
    }
    # A second independently proved graph, distinct stage symbols; both calls
    # share the same read-only backing but neither receives the other's slot.
    # The original legacy call remains threaded.
    extra=SRC[SRC.index("stage feed"):SRC.index("fn fold")].replace("feed","other_feed").replace("sum","other_sum").replace("flow","other_flow")
    multi=SRC.replace("fn fold(",extra+"fn fold(",1).replace("return atomic_load(dst)","let second=atomic(0) other_flow(raw,n,k,n,k,second) return atomic_load(second)",1)
    positives["two_graphs"]=(multi,2,False)
    negatives={
      "shadow":SRC.replace("fn byteword(", 'fn bytes_at(raw:Bytes,j:Int32)->Int32 effects {io}{print(j) return 9}\nfn byteword('),
      "unproved_sibling":multi.replace("stage other_feed(q:Channel<Int32>,raw:Bytes,n:Int32,k:Int32) capacity 2 effects {concurrency} {","stage other_feed(q:Channel<Int32>,raw:Bytes,n:Int32,k:Int32) capacity 2 effects {concurrency,io} {print(77)").replace("fn fold(raw:Bytes,n:Int32,k:Int32)->Int32 effects {concurrency}","fn fold(raw:Bytes,n:Int32,k:Int32)->Int32 effects {concurrency,io}"),
      "division":SRC.replace("return z","return z/(j-1)"),
      "narrow":SRC.replace("let step:Int32=2","let limit:UInt8=bytes_len(raw) let step:Int32=2"),
      "observable":SRC.replace(" let first=fold", " let holder=atomic(0) let captured=fn()->Int32{return atomic_load(holder)} let first=fold"),
      "alias_result":SRC.replace("let dst=atomic(0)","let dst=atomic(0) let other=dst"),
      "early_result":SRC.replace("let dst=atomic(0)","let dst=atomic(0) let early=atomic_load(dst)"),
    }
    with tempfile.TemporaryDirectory() as wd:
      d=pathlib.Path(wd)
      src=d/"suite.lf"
      ir=d/"suite.ll"
      exe=d/("suite.exe" if os.name=="nt" else "suite.bin")
      for label,code in negatives.items():
        src.write_bytes(code.encode())
        direct=run(driver,src,"emit-llvm","-o",ir)
        assert not direct.returncode,(label,direct.stdout,direct.stderr)
        explicit=run(driver,src,"emit-llvm","--pipeline-plan","-o",ir)
        assert explicit.returncode!=0,(label,explicit.stdout,explicit.stderr)
        print("deny",label,flush=True)
      for label,(code,step,neg) in positives.items():
        src.write_bytes(code.encode())
        for mode in ["direct","explicit"]:
            flags=[] if mode=="direct" else ["--pipeline-plan"]
            built=run(driver,src,"emit-llvm",*flags,"-o",ir)
            assert not built.returncode,(label,mode,built.stdout,built.stderr)
            ll=ir.read_text()
            assert ("call i32 @lf_plan_run_v2" in ll)==(mode=="explicit"),(label,mode)
            assert "call ptr @lf_stage(" in ll,(label,mode,"unproved fallback removed")
            if mode=="explicit":
                assert ll.count("call void @lf_v2_call_")==(2 if label=="two_graphs" else 1),(label,"wrong count of selected call sites")
            for opt,bc in [("-O0",False),("-O3",False),("-O3",True)]:
                ext=".bc" if bc else ".o"
                libs=[k/("llvm_runtime"+ext)]
                if mode=="explicit": libs.append(k/("plan_runtime"+ext))
                linked=run(clang,"-w","-pthread",opt,*(["-flto"]+(["-fuse-ld=lld"] if os.name!="nt" and shutil.which("ld.lld") else []) if bc else []),ir,*libs,"-o",exe)
                assert not linked.returncode,(label,opt,linked.stderr)
                for text in ["", "x", "AZz", "x\u00e9y", "abcdefg"]:
                    r=run(exe,text)
                    assert r.returncode==0 and not r.stderr and r.stdout.decode().splitlines()==want(text,step,neg),(label,opt,bc,text,r.stdout,r.stderr,r.returncode,want(text,step,neg))
        print("pass",label,"direct+mixed x O0/O3/LTO x 5 inputs",flush=True)

if __name__=="__main__": main()
