"""White-box allocation/ABI check plus executable deep, pointer-valued COW semantics."""
import argparse
from pathlib import Path
import re
import tempfile

from bootstrap.check_direct import EXE, HERE, find_tool
from bootstrap.check_stability import command, FLAGS, THREADS

SOURCE = """record Leaf { x:Int32, text:Text, z:Int32 }
record Mid { a:Int32, b:Leaf }
record Outer { inner:Mid, y:Int32 }
record Twin { left:Leaf, right:Leaf }
fn change(v:Outer, text:Text) -> Outer {
    var result=v
    result.inner.b.text=text
    return result
}
fn main() -> Int32 {
    let old=Outer{inner:Mid{a:5,b:Leaf{x:1,text:"old",z:3}},y:9}
    let newValue=change(old,"new")
    if newValue.inner.b.text != "new" || old.inner.b.text != "old" { return 1 }
    if newValue.inner.a != 5 || newValue.inner.b.z != 3 || newValue.y != 9 { return 2 }
    let base=Leaf{x:1,text:"shared",z:4}
    let before=Twin{left:base,right:base}
    var after=before
    after.right.text=after.left.text+"!"
    if before.right.text != "shared" || after.left.text != "shared" || after.right.text != "shared!" { return 3 }
    print(42)
    return 0
}
"""


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--build",type=Path,required=True)
    p.add_argument("--clang",default=find_tool("clang","clang-20"))
    args=p.parse_args()
    build=args.build.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="lf-cow-pair-") as tmp:
        work=Path(tmp)
        src,ir,probe=work/"deep.lf",work/"deep.ll",work/"probe.ll"
        src.write_text(SOURCE,encoding="utf8")
        row={}
        command(row,"emit",[build/("lanflow-native"+EXE),src,"emit-llvm","-o",ir],work)
        s=ir.read_text(encoding="utf8")
        fn=re.search(r"^define internal ptr @lf\d+[^\n]*\{(.*?)^\}",s,re.M|re.S)
        if not fn or fn[1].count("call ptr @lf_with_pair(")!=1 or fn[1].count("call ptr @lf_with(")!=1:
            raise RuntimeError("depth-three updates need a fused pair and one ordinary copy")
        blocks=[re.search(r"^define private [^\n]+ @"+name+r"\(.*?ret (?:ptr %new|void) \}",s,re.M|re.S)[0]
                for name in ("lf_copy_siblings","lf_with_pair")]
        probe.write_text("%BV = type { i32, i32, i64 }\n"
                         "declare ptr @lf_alloc(i64)\ndeclare ptr @lf_with(ptr,i32,ptr)\n"
                         "declare void @llvm.memcpy.p0.p0.i64(ptr,ptr,i64,i1)\n"
                         +blocks[0]+"\n"+blocks[1].replace("private ptr @lf_with_pair","ptr @pair",1),
                         encoding="utf8")
        for opt in ("-O0","-O3"):
            app=work/("deep"+EXE)
            command(row,"link",[args.clang,*FLAGS,opt,ir,build/"llvm_runtime.o",*THREADS,"-o",app],work)
            command(row,"deep",[app],work,0,"42\n")
            command(row,"build_probe",[args.clang,*FLAGS,opt,probe,HERE/"cow_pair_probe.c","-o",app],work)
            command(row,"probe",[app],work,0,"")
    print("Verified allocation count, field positions, untouched inputs, dynamic fallback and depth-three writes at O0/O3")


if __name__=="__main__":
    main()
