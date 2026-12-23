"""Check the generated group ABI and allocation count without a timing benchmark."""
import argparse
from pathlib import Path
import re
import subprocess
import tempfile

from bootstrap.check_direct import EXE, HERE, find_tool

# Only replace the arena boundary in this isolated probe. Large inputs record
# the requested size without trying to allocate gigabytes on a test machine.
PROBE = r"""
#include <assert.h>
#include <stdint.h>
#include <stdlib.h>
#include <setjmp.h>
#include <stddef.h>
typedef struct {int32_t kind, len; union {int64_t word; void *items;};} BV;
_Static_assert(sizeof(BV) == 16 && offsetof(BV, items) == 8, "invalid BV ABI");
extern BV *group(int32_t, int32_t);
static int calls, large;
static int64_t request;
static jmp_buf escape;
void *lf_alloc(int64_t bytes) {
    ++calls;
    request = bytes;
    if (large) longjmp(escape, 1);
    void *p = calloc(1, (size_t)bytes);
    assert(p);
    return p;
}
int main(void) {
    BV *g[4];
    int counts[] = {0, 0, 1, 4096};
    for (int i=0; i<4; ++i) {
        int n=counts[i];
        g[i]=group(4+i,n);
        assert(calls==i+1 && g[i]->kind==4+i && g[i]->len==n);
        uintptr_t start=(uintptr_t)g[i], tail=(uintptr_t)g[i]->items;
        assert(tail>start && tail-start<(uint64_t)request && tail%_Alignof(BV)==0);
        assert((size_t)n*sizeof(BV)<=(uint64_t)request-(tail-start));
        BV *slots=g[i]->items;
        for (int j=0; j<n; ++j) {
            assert(slots[j].kind==0 && slots[j].word==0);
            slots[j]=(BV){.kind=1,.word=j+42};
        }
        if (n) {
            BV copy=*g[i]; /* by-value descriptors retain their backing */
            assert(((BV*)copy.items)[n-1].word==n-1+42);
        }
    }
    assert(g[0]->items!=g[1]->items);
    for (int i=0; i<4; ++i) free(g[i]);
    large=1;
    if (!setjmp(escape)) { (void)group(6, INT32_MAX); abort(); }
    assert(calls==5 && request==((int64_t)INT32_MAX+1)*16);
}
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", required=True, type=Path)
    parser.add_argument("--clang", default=find_tool("clang", "clang-20"))
    parser.add_argument("--sanitize", action="store_true")
    args = parser.parse_args()
    driver = args.build.resolve(strict=True) / ("lanflow-native" + EXE)
    with tempfile.TemporaryDirectory(prefix="lf-group-") as temp:
        work = Path(temp)
        ir = work / "program.ll"
        subprocess.run([driver, HERE/"direct_values.lf", "emit-llvm", "-o", ir], cwd=work, check=True)
        source = ir.read_text(encoding="utf-8")
        abi = re.search(r"^%BV = type[^\n]+", source, re.M)[0]
        body = re.search(r"^define private ptr @lf_group\(.*?\}", source, re.S | re.M)[0]
        (work / "group.ll").write_text(
            abi + "\ndeclare ptr @lf_alloc(i64)\n" + body.replace("private ptr @lf_group", "ptr @group", 1)
            + "\n", encoding="utf-8")
        (work / "probe.c").write_text(PROBE, encoding="utf-8")
        extra = ["-fsanitize=address,undefined", "-fno-omit-frame-pointer"] if args.sanitize else []
        for opt in ("-O0", "-O3"):
            exe = work / ("probe" + EXE)
            subprocess.run([args.clang, opt, "-std=c11", "-Werror", "-Wno-override-module",
                            *extra, "group.ll", "probe.c", "-o", exe], cwd=work, check=True)
            subprocess.run([exe], cwd=work, check=True, timeout=15)
    print("Verified single-allocation groups, ABI, empty identity and i32-size arithmetic at O0 and O3.")


if __name__ == "__main__":
    main()
