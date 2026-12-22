"""Check bounded byte-window loop versioning through the normal native driver.
python bootstrap/check_byte_window.py --kit KIT [--reference R8_KIT]
No timings. Non-window cases must not emit a range proof.
"""
import argparse
import os
from pathlib import Path
import re
import subprocess
import tempfile

BASE="""fn fold(raw:Bytes,base:Int32)->Int32{
 var r:Int32=2147483640
 for j in 0..7 {r=(r*5)^bytes_at(raw,base+j)}
 return r
}
fn main()->Int32 effects {io}{
 let args=program_args()
 let raw=bytes_slice(bytes_from_text(args[0]),1,12)
 print(fold(raw,0)) print(fold(raw,1)) print(fold(raw,-1))
 print(fold(raw,2147483646)) print(fold(raw,-2147483647-1))
 return 0
}
"""
TEXT=BASE.replace("raw:Bytes","raw:Text").replace("bytes_at","text_byte_at").replace("bytes_slice(bytes_from_text(args[0]),1,12)","args[0]")
def run(*args):
    return subprocess.run([str(a) for a in args],capture_output=True,timeout=90)
def i32(x):
    return ((x+2**31)%2**32)-2**31
def oracle(raw,off,span):
    val=2147483640
    for i in range(span):
        j=i32(off+i)
        val=i32(i32(val*5)^(raw[j] if 0<=j<len(raw) else -1))
    return val
def main():
    if os.name=="nt":
        # The negative case deliberately traps. Disable unattended fault
        # dialogs only for this test process and its children, not the system.
        import ctypes
        k32=ctypes.windll.kernel32
        k32.SetErrorMode(k32.GetErrorMode() | 0x2)
    ap=argparse.ArgumentParser()
    ap.add_argument("--kit",type=Path,required=True)
    ap.add_argument("--reference",type=Path)
    a=ap.parse_args()
    ext=".exe" if os.name=="nt" else ""
    tools=[a.kit.resolve()]
    if a.reference: tools.append(a.reference.resolve())
    cc=(tools[0]/"clang-path.txt").read_text().strip()
    cases={
      "offset":(BASE,True,7,False),
      "commuted":(BASE.replace("raw,base+j","raw,j+base"),True,7,False),
      "text":(TEXT,True,7,True),
      "mutable":(BASE.replace("for j","var b=base for j").replace("raw,base+j","raw,b+j"),False,7,False),
      "mutable_receiver":(BASE.replace("for j","var view=raw for j").replace("bytes_at(raw,base+j)","bytes_at(view,base+j)"),False,7,False),
      "foreign":('extern "C" fn foreign_read(p:Int32)->Int32\n'+BASE,False,7,False),
      "unknown_bound":(BASE.replace("for j in 0..7","let bound=bytes_len(raw) for j in 0..bound"),False,None,False),
      "other_call":("fn ident(a:Int32)->Int32{return a}\n"+BASE.replace("r*5","ident(r)*5"),False,7,False),
      "two_calls":(BASE.replace("r*5","r*5+bytes_at(raw,j)*0"),False,7,False),
      "zero":(BASE.replace("0..7","0..0"),False,0,False),
    }
    tests=["","x","ABCD","Xabcdefghijklmn","A\u00e9\u00e9\u00e9\u00e9Z"]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);src=d/"input.lf";ir=d/"case.ll";exe=d/("w"+ext)
        for key,(code,chosen,size,is_text) in cases.items():
            src.write_text(code,encoding="utf-8")
            for entry,kit in enumerate(tools):
                b=run(kit/("lanflow-native"+ext),src,"emit-llvm","-o",ir)
                assert b.returncode==0,(key,b.stderr,b.stdout)
                ll=ir.read_text()
                assert ("lf.byte.window:" in ll)==(chosen and entry==0),(key,entry)
                if chosen and entry==0:
                    assert "icmp sle i64" in ll
                    assert "call i32 @lf_byte_at" in ll
                for opt in ["-O0","-O3"]:
                    z=run(cc,"-w",opt,"-pthread",ir,kit/"llvm_runtime.o","-o",exe)
                    assert z.returncode==0,(key,opt,z.stderr)
                    for s in tests:
                        raw=s.encode()
                        if not is_text:raw=raw[1:12]
                        n=len(raw) if size is None else size
                        exp=[oracle(raw,off,n) for off in (0,1,-1,2147483646,-2147483648)]
                        q=run(exe,s)
                        assert q.returncode==0 and not q.stderr and list(map(int,q.stdout.splitlines()))==exp,(key,entry,opt,s,exp,q.stdout,q.stderr)
            print("pass",key,flush=True)
        # A legal direct user-defined name overrides the builtin. Its hook must
        # never be bypassed; the full output, order and exit status are checked.
        shadow='fn bytes_at(raw:Bytes,j:Int32)->Int32 effects {io}{print(j) return j}\n'+BASE.replace("base:Int32)->Int32{","base:Int32)->Int32 effects {io}{")
        src.write_text(shadow,encoding="utf-8")
        for kit in tools:
            b=run(kit/("lanflow-native"+ext),src,"emit-llvm","-o",ir)
            assert b.returncode==0 and "lf.byte.window:" not in ir.read_text(),b.stderr
            for opt in ["-O0","-O3"]:
                z=run(cc,"-w",opt,"-pthread",ir,kit/"llvm_runtime.o","-o",exe)
                assert z.returncode==0,z.stderr
                out=run(exe,"hi")
                exp=[]
                for off in (0,1,-1,2147483646,-2147483648):
                    val=2147483640
                    for i in range(7):
                        idx=i32(off+i);exp.append(idx);val=i32(i32(val*5)^idx)
                    exp.append(val)
                assert out.returncode==0 and not out.stderr and list(map(int,out.stdout.splitlines()))==exp,out
        print("pass shadow side effects")
        # An invalid scalar operation before the read must never be hoisted
        # away. Original direct LLVM deliberately traps on integer zero.
        src.write_text(BASE.replace("r*5", "r/(base-base)"),encoding="utf-8")
        seen={}
        for entry,kit in enumerate(tools):
            b=run(kit/("lanflow-native"+ext),src,"emit-llvm","-o",ir)
            assert b.returncode==0 and "lf.byte.window:" not in ir.read_text(),b.stderr
            for opt in ["-O0","-O3"]:
                z=run(cc,"-w",opt,"-pthread",ir,kit/"llvm_runtime.o","-o",exe);assert z.returncode==0,z.stderr
                out=run(exe,"hello"); result=(out.returncode,out.stdout,out.stderr)
                assert result[0]!=0,result
                if entry:assert result==seen[opt],(seen[opt],result)
                else:seen[opt]=result
        print("pass trap fallback")
if __name__=="__main__": main()