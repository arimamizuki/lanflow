"""Check plain and --locations direct LLVM for private record columns and boxed fallbacks."""
from pathlib import Path
import argparse
import re
import subprocess
import tempfile

from bootstrap.check_direct import EXE, find_tool
from bootstrap.check_stability import command, FLAGS, THREADS


PRE = """record R{ x:Int32, y:Int32 }
fn tick(n:&mut Int32)->Int32 { let v=*n
 *n=v+1
 return v }
fn fail()->Int32 { let d=Map{"ok":0} return d["bad"] }
"""
BASE = "var a=[R{x:1,y:10},R{x:2,y:20},R{x:3,y:30}] "
def case(body):
    return PRE+"fn main()->Int32 { "+BASE+body+" }"


CASES = [
    ("native", case("""var i=0
        a[tick(&mut i)].x=tick(&mut i)+40
        if i!=2 || a[0].x!=41 || a[1].x!=2 {return 1}
        let k=i-1
        a[k].y=a[k].x+a[k].y
        if a[k].y!=22 {return 2}
        print(42) return 0"""), True, 0, "42\n", ""),
    ("read_min", case("print(a[(-2147483647-1)].x) return 0"), True,70,"","bootstrap: index out of range\n"),
    ("write_end", case("a[3].x=fail() return 0"), True,70,"","bootstrap: index out of range\n"),
    ("write_neg", case("a[-1].x=fail() return 0"), True,70,"","bootstrap: index out of range\n"),
    ("write_rhs", case("a[1].y=fail() return 0"), True,70,"","bootstrap: missing key\n"),
    ("copy",case("let old=a[0] a[0].x=42 if old.x!=1 {return 1} print(a[0].x) return 0"),False,0,"42\n",""),
    ("alias",case("var b=a b[1].x=42 print(a[1].x) return 0"),False,0,"42\n",""),
    ("closure",case("let f=fn()->Int32{return a[0].x} a[0].x=42 print(f()) return 0"),False,0,"42\n",""),
    ("wide","""record W{u:UInt8, h:UInt16, w:UInt32, q:UInt64, f:Float64, b:Bool}
        fn main()->Int32{
         let u:UInt8=1 let h:UInt16=6 let w:UInt32=42 let q:UInt64=0xFEDCBA9876543210
         var a=[W{h:h,u:u,f:0.5,b:false,w:w,q:q},W{q:q,f:1.5,w:w,b:true,h:h,u:u}]
         var i=0 let k=i+1
         a[k].u=250 a[k].h=60000 a[i].q=a[k].q a[i].f= -3.25 a[i].b=true
         let signed=41 a[i].w=signed
         if a[k].u!=250 || a[k].h!=60000 || a[i].q!=q {return 1}
         if a[i].w!=41 || a[k].w!=42 || a[i].f!= -3.25 || !a[i].b {return 2}
         print(42) return 0
        }""",True,0,"42\n",""),
]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--build",type=Path,required=True)
    p.add_argument("--clang",default=find_tool("clang","clang-20"))
    p.add_argument("--reference",action="store_true",help="exercise semantics only on a boxed compiler")
    args=p.parse_args(); build=args.build.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="lf-soa-access-") as tmp:
        d=Path(tmp); src=d/"case.lf"; ir=d/"case.ll"; app=d/("app"+EXE)
        for name,source,packed,rc,out,err in CASES:
            src.write_text(source,encoding="utf8")
            try:
                for trace in ([], ["--locations"]):
                    res=subprocess.run([build/("lanflow-front"+EXE),src,"--emit-llvm",*trace],
                                       capture_output=True,timeout=45,check=False)
                    if res.returncode:
                        raise RuntimeError((res.stdout+res.stderr).decode(errors="replace")[:350])
                    ir.write_bytes(res.stdout)
                    s=res.stdout.decode()
                    if not args.reference and ("call void @lf_soa_bounds(" in s)!=packed:
                        raise RuntimeError(f"wrong representation; expected packed={packed}")
                    if not args.reference and packed:
                        bodies = re.findall(r"^define [^\n]*@lf\d+\([^\n]*\) [^\n]*\{(.*?)^\}",
                                            s, re.M|re.S)
                        users = [f for f in bodies if "call void @lf_soa_bounds(" in f]
                        if not users or any(token in f for f in users for token in
                            ("call ptr @lf_record(", "call ptr @lf_array_slot(",
                             "call ptr @lf_with(", "call ptr @lf_snapshot(")):
                            raise RuntimeError("unexpected boxed access in private array owner")
                    row={}
                    command(row,"verify",[build/("verify-ssa"+EXE),ir],d)
                    for opt in ("-O0","-O3"):
                        command(row,"link",[args.clang,*FLAGS,opt,ir,build/"llvm_runtime.o",*THREADS,"-o",app],d)
                        command(row,"run",[app],d,rc,out,err)
                if name == "native":
                    command(row,"driver",[build/("lanflow-native"+EXE),src,"emit-llvm","-o",ir],d)
                    if not args.reference and "call void @lf_soa_bounds(" not in ir.read_text(encoding="utf8"):
                        raise RuntimeError("native driver did not use proven columns")
                    command(row,"driver_link",[args.clang,*FLAGS,"-O3",ir,build/"llvm_runtime.o",*THREADS,"-o",app],d)
                    command(row,"driver_run",[app],d,rc,out,err)
            except Exception as exc:
                raise RuntimeError(f"{name}: {exc}") from exc
    print(f"{len(CASES)} programs verified with/without locations and at O0/O3")


if __name__=="__main__":
    main()
