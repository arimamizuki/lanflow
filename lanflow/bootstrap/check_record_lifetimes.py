"""Check direct-LLVM local-record lifetime and the placement of snapshot slots."""
import argparse
from pathlib import Path
import re
import tempfile

from bootstrap.check_direct import EXE, HERE, find_tool
from bootstrap.check_stability import command, FLAGS, THREADS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", required=True, type=Path)
    parser.add_argument("--clang", default=find_tool("clang", "clang-20"))
    args = parser.parse_args()
    build = args.build.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="lf-record-lifetime-") as tmp:
        work = Path(tmp)
        ir = work / "lifetimes.ll"
        exe = work / ("lifetimes" + EXE)
        row = {}
        command(row, "emit", [build / ("lanflow-native" + EXE),
                              HERE / "direct_snapshot_scopes.lf", "emit-llvm", "-o", ir], work)
        user_fns = re.findall(r"^define [^\n]* @lf\d+\([^\n]*\) \{\n(.*?)^\}",
                              ir.read_text(encoding="utf8"), re.M | re.S)
        local = heap = 0
        for fn in user_fns:
            labels = re.split(r"^b\d+:\s*$", fn, flags=re.M)
            count = fn.count(" = alloca %BV")
            if count and (len(labels) < 2 or labels[1].count(" = alloca %BV") != count):
                raise RuntimeError("descriptor allocated outside function entry")
            local += count
            heap += fn.count("call ptr @lf_alloc(i64 16)")
        if (local, heap) != (2, 3):
            raise RuntimeError(f"expected two local and three escaping snapshots, found {local}, {heap}")
        for opt in ("0", "3"):
            command(row, "link" + opt, [args.clang, *FLAGS, "-O" + opt, ir,
                                         build / "llvm_runtime.o", *THREADS, "-o", exe], work)
            command(row, "run" + opt, [exe], work, 0, "42\n")
    print("Record snapshots: scoped slots, returned projection, escaping values passed at O0/O3")


if __name__ == "__main__":
    main()
