"""Reject malformed direct SSA before handing a module to the native compiler."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import tempfile

from bootstrap.check_direct import invoke

PROGRAM = """define i32 @test(i1 %c, i32 %x) {
entry:
  br i1 %c, label %left, label %right
left:
  %a = add i32 %x, 1
  br label %join
right:
  %b = sub i32 %x, 1
  br label %join
join:
  %v = phi i32 [ %a, %left ], [ %b, %right ]
  %r = call i32 @next(i32 %v)
  ret i32 %r
}
define i32 @next(i32 %p) {
entry:
  br label %loop
loop:
  %i = phi i32 [ %p, %entry ], [ %n, %loop ]
  %n = add i32 %i, 1
  %done = icmp eq i32 %n, 42
  br i1 %done, label %exit, label %loop
exit:
  ret i32 %n
}
"""

EDITS = [
    ("undefined block", "label %right", "label %missing"),
    ("duplicate block", "right:", "left:"),
    ("missing terminator", "  br label %join\nright:", "right:"),
    ("after terminator", "right:", "  ret i32 0\nright:"),
    ("duplicate definition", "%b = sub", "%a = sub"),
    ("undefined value", "@next(i32 %v)", "@next(i32 %unknown)"),
    ("does not dominate", "@next(i32 %v)", "@next(i32 %a)"),
    ("does not dominate", "[ %b, %right ]", "[ %a, %right ]"),
    ("use before definition", "%i, 1", "%n, 1"),
    ("phi predecessor", ", [ %b, %right ]", ""),
    ("phi predecessor", "[ %b, %right ]", "[ %b, %left ]"),
    ("phi predecessor", "[ %b, %right ]", "[ %b, %loop ]"),
    ("late phi", "join:\n", "join:\n  %extra = add i32 %x, 7\n"),
    ("type mismatch", "%a = add i32 %x", "%a = add i32 %c"),
    ("type mismatch", "[ %a, %left ]", "[ %c, %left ]"),
    ("branch condition", "br i1 %c", "br i32 %x"),
    ("return type", "ret i32 %r", "ret i1 %c"),
    ("call signature", "@next(i32 %v)", "@next(i1 %c)"),
    ("call signature", "@next(i32 %v)", "@next()"),
    ("call signature", "call i32 @next", "call i1 @next"),
    ("unknown callee", "call i32 @next", "call i32 @missing"),
    ("duplicate function", "define i32 @next", "define i32 @test"),
    ("missing terminator", "  ret i32 %n\n", ""),
    ("unclosed function", "  ret i32 %n\n}", "  ret i32 %n"),
    ("unsupported operation", "add i32 %x", "mystery i32 %x"),
    ("invalid constant", "add i32 %x, 1", "add i32 %x, 1oops"),
    ("invalid cast", "add i32 %x, 1", "trunc i32 %x to i32"),
    ("invalid predicate", "icmp eq", "icmp oeq"),
]


def cases():
    yield "valid", PROGRAM, ""
    internal = PROGRAM.replace("define i32 @next", "define internal i32 @next")
    yield "valid_internal", internal, ""
    yield "invalid_internal_body", internal.replace("ret i32 %n", "ret i1 %done"), "return type"
    slot = PROGRAM.replace("entry:\n", "entry:\n  %slot = alloca %BV\n", 1)
    yield "descriptor_slot", "%BV = type { i32, i32, i64 }\n" + slot, ""
    yield "unknown_alloca", slot.replace("alloca %BV","alloca i32"), "unsupported operation"
    yield "variable_alloca", slot.replace("alloca %BV","alloca %BV, i32 %x"), "unsupported operation"
    wide = "define i64 @wide() {\nentry:\n  ret i64 u0xFFFFFFFFFFFFFFFF\n}\n"
    yield "uint64_hex", wide, ""
    yield "empty_hex", wide.replace("FFFFFFFFFFFFFFFF",""), "invalid constant"
    yield "bad_hex", wide.replace("FFFF","0G00"), "invalid constant"
    for i, (reason, old, new) in enumerate(EDITS):
        if PROGRAM.count(old) != 1:
            raise ValueError(f"ambiguous edit {old}")
        yield f"edit{i}", PROGRAM.replace(old, new), reason
    yield "empty", "", "no functions"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verifier", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    exe = args.verifier.resolve(strict=True)
    rows = []
    with tempfile.TemporaryDirectory(prefix="lf-verify-") as tmp:
        for name, source, reason in cases():
            path = Path(tmp) / f"{name}.ll"
            path.write_bytes(source.encode())
            proc = invoke([exe, path.name], tmp, 10)
            passed = proc["status"] == int(bool(reason)) and not proc["stderr"]
            if reason:
                passed = passed and proc["stdout"].startswith("err line=") and reason in proc["stdout"]
            else:
                passed = passed and proc["stdout"].startswith("ok ")
            rows.append(dict(name=name, source=source, reason=reason, process=proc, passed=passed))
            if not passed:
                print(name, reason, proc["stdout"][:120], proc["stderr"][:120])
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf8")
    count = sum(row["passed"] for row in rows)
    print(f"{count}/{len(rows)} SSA verification cases")
    return int(count != len(rows))


if __name__ == "__main__":
    raise SystemExit(main())
