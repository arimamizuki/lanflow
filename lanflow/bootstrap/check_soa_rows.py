"""R6 row snapshots and staged updates. Test behavior, including losing paths, not elapsed time."""
import argparse
from pathlib import Path
import re
import subprocess
import tempfile

from bootstrap.check_direct import EXE, find_tool
from bootstrap.check_stability import command, FLAGS, THREADS

FLAT = """record R{x:Int32,y:Int32}
fn same<T>(v:T)->T{return v}
fn index(n:&mut Int32)->Int32{let old=*n
 *n=old+1
 return old}
fn miss()->Int32{let d=Map{"ok":1} return d["no"]}
"""
def flat(body):
    return FLAT+"fn main()->Int32{var a=[R{x:40,y:2},R{x:8,y:9}] "+body+"}"

NEST = """record Leaf{x:Int32,y:Int32}
record Row{p:Leaf, n:Int32}
fn stash(row:Row)->Row{return row}
fn consume(t:Leaf)->Leaf{return t}
fn main()->Int32{
 var a=[Row{n:7,p:Leaf{x:1,y:2}},Row{p:Leaf{x:4,y:5},n:9}]
 var k=0
 let saved=stash(a[k])
 let sub=consume(a[k].p)
 a[k].p.x=a[1].p.y
 a[1]=stash(a[k])
 a[k]=Row{n:12,p:Leaf{y:14,x:17}}
 if saved.p.x!=1 || saved.n!=7 || sub.x!=1 || a[k].p.x!=17 || a[k].n!=12 {return 1}
 if a[1].p.x!=5 || a[1].p.y!=2 || a[1].n!=7 {return 2}
 print(42) return 0
}
"""
CASES = [
    ("flat_ssa", flat("""var k=0 let old=same(a[k]) a[k]=R{y:old.x,x:old.y}
        if old.x!=40 || old.y!=2 || a[k].x!=2 || a[k].y!=40 {return 1}
        print(old.x+old.y) return 0"""), True, 0, "42\n", ""),
    ("order", flat("""var n=0 a[index(&mut n)]=R{y:index(&mut n), x:index(&mut n)}
        if n!=3 || a[0].y!=1 || a[0].x!=2 {return 1}
        a[1]=a[0] a[0]=a[0]
        print(42) return 0"""), True,0,"42\n",""),
    ("nested",NEST,True,0,"42\n",""),
    ("retained", FLAT+"""fn capture(k:Int32)->Fn<Int32> {
        var a=[R{x:40,y:2},R{x:80,y:5}] let row=a[k]
        let f=fn()->Int32{return row.x+row.y}
        a[k]=R{x:0,y:0} return f
        }
        fn main()->Int32{let f=capture(0) print(f()) return 0}""",True,0,"42\n",""),
    ("wide_copy", """record W{q:UInt64, x:Float64, b:Bool}
        fn pass(w:W)->W{return w}
        fn main()->Int32{
          let q:UInt64=0xFEDCBA9876543210 let z:UInt64=0
          var a=[W{x:1.5,b:true,q:q},W{x:0.0,b:false,q:z}]
          let kept=pass(a[0])
          a[1]=pass(a[0]) a[0]=W{x: -2.0,b:false,q:z}
          if kept.q!=q || a[1].q!=q || a[1].x!=1.5 || !a[1].b {return 1}
          if a[0].q!=z || a[0].x!= -2.0 || a[0].b {return 2}
          print(42) return 0
        }""",True,0,"42\n",""),
    ("atomic_publish", flat("""var caught=0 let empty:Option<Int32>=none()
        try { a[0]=R{x:77,y:unwrap(empty)} } catch msg {caught=1}
        if caught!=1 || a[0].x!=40 || a[0].y!=2 {return 1}
        print(42) return 0""").replace("Int32>=none()", "Int32> = none()"),True,0,"42\n",""),
    ("row_write_oob",flat("a[-1]=R{x:1,y:2} return 0"),True,70,"","bootstrap: array bound\n"),
    ("row_rhs_first",flat("a[2]=R{x:1,y:miss()} return 0"),True,70,"","bootstrap: missing key\n"),
    ("row_read_oob",flat("let x=same(a[-1]) print(x.y) return 0"),True,70,"","bootstrap: index out of range\n"),
    ("same_array_alias",flat("var b=a b[0]=R{x:42,y:2} print(a[0].x) return 0"),False,0,"42\n",""),
    ("subtree_fallback",NEST.replace("a[k].p.x=a[1].p.y","a[k].p=Leaf{x:a[1].p.y,y:sub.y}"),False,0,"42\n",""),
]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--build", required=True, type=Path)
    p.add_argument("--clang",default=find_tool("clang","clang-20"))
    p.add_argument("--reference",action="store_true",help="verify behavior only")
    a=p.parse_args(); b=a.build.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="lf-soa-rows-") as tmp:
        d=Path(tmp); src=d/"input.lf"; ir=d/"program.ll"; exe=d/("app"+EXE)
        for name,source,packed,rc,out,err in CASES:
            src.write_bytes(source.encode())
            for locations in ([],["--locations"]):
                row={}
                try:
                    emit=subprocess.run([b/("lanflow-front"+EXE),src,"--emit-llvm",*locations],
                                        capture_output=True,timeout=45)
                    if emit.returncode:
                        raise RuntimeError((emit.stdout+emit.stderr).decode(errors="replace")[:400])
                    ir.write_bytes(emit.stdout)
                    s=emit.stdout.decode()
                    command(row,"verify",[b/("verify-ssa"+EXE),ir],d)
                    if not a.reference:
                        got=bool(re.search(r"call void @lf_soa_(?:write_)?bounds\(",s))
                        if got!=packed:
                            raise RuntimeError(f"packed={got} expected {packed}")
                        if name=="flat_ssa" and "call ptr @lf_record(" in s:
                            raise RuntimeError("unnecessary stable record in projection-only identity")
                    for opt in ("-O0","-O3"):
                        command(row,"link",[a.clang,*FLAGS,opt,ir,b/"llvm_runtime.o",*THREADS,"-o",exe],d)
                        command(row,"run",[exe],d,rc,out,err)
                except Exception as exc:
                    raise RuntimeError(f"{name}, locations={bool(locations)}: {exc}") from exc
    print(f"{len(CASES)} row semantics and failure-order programs passed at O0/O3 with/without locations")


if __name__=="__main__":
    main()
