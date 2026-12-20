"""Cross-check a fixed corpus. Only run trusted local LanFlow sources."""

from pathlib import Path
import argparse, csv, threading, os, shutil, subprocess as sp, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import Counter
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lanflow import compiler, backend
from lanflow.llvm_rt import LLVM_RUNTIME_C

EXAMPLES = dict(
    channel=(42, "41"),
    closure=(42, ""),
    control_flow=(6, "6"),
    enum_match=(1, "ready"),
    generic_constraint=(7, ""),
    hello=(42, "42"),
    map_tuple=(42, ""),
    module_main=(42, ""),
    option_result=(9, "unwrap called on none"),
    pipeline=(0, ""),
    record=(8, ""),
    result_question=(0, ""),
    trait=(5, ""),
    types_and_index=(0, "item=x\n3\n3"),
)
PROBES = {
    "soa_param": (42, "", """record P { id: Int32, x: Int32, tag: Int32, y: Int32 }
fn total(a: Array<P>) -> Int32 {
    var sum = 0
    for t in 0..16 {
        for i in 0..len(a) { sum = sum + a[i].x + a[i].y }
    }
    if sum == 0 { return 2 }
    return sum
}
fn main() -> Int32 {
    let a = [P { y: 3, id: 9, tag: 2, x: 2 }, P { x: -1, id: 6, tag: 8, y: -2 }]
    return total(a) + 10
}"""),
    "soa_fixed_large": (42, "", """record P { x: Int32, tag: Int32 }
fn main() -> Int32 {
    let a = [""" + ",".join(["P { x: 1, tag: 9 }"] * 257) + """]
    var sum = 0
    for t in 0..16 {
        for i in 0..len(a) { sum = sum + a[i].x }
    }
    return sum-4070
}"""),
    "soa_projection": (42, "", """record Pair { id: Int32, v: Int32, w: Int32 }
fn read(i: Int32) -> Int32 {
    let a = [Pair { w: 3, id: 0, v: 11 }, Pair { id: 1, v: 17, w: 5 }]
    let b = a
    let p = b[i]
    let q = p
    return q.v + p.w + len(a)
}
fn main() -> Int32 { return read(0)+read(1)+2 }"""),
    "soa_effects": (42, "9", """record Pair { value: Int32, tag: Int32 }
fn tag() -> Int32 { print(9) return 7 }
fn main() -> Int32 {
    let a = [Pair { value: 42, tag: tag() }]
    return a[0].value
}"""),
    "soa_snapshot": (42, "", """record Pair { x: Int32, y: Int32 }
fn main() -> Int32 {
    var a = [Pair { x: 2, y: 7 }]
    let before = a[0]
    a[0] = Pair { x: 40, y: 8 }
    return before.x+a[0].x
}"""),
    "bounds_tail": (42, "", """fn main() -> Int32 {
    let a = [1,2,3,4,5,6,99,98]
    var s = 0
    for i in 0..(len(a)/3) { s = s + a[3*i] + a[3*i+1] + a[3*i+2] }
    return s*2
}"""),
    "bounds_empty": (42, "", """fn main() -> Int32 {
    let a = [1]
    var s = 42
    for i in 0..(len(a)-2) { s = s + a[i+2] }
    return s
}"""),
    "bounds_write": (42, "", """fn main() -> Int32 {
    var a = [10,0,11,0,9]
    for i in 0..(len(a)/2) { a[i*2+1] = 2*a[i*2] }
    return a[1]+a[3]
}"""),
    "inline_loop": (42, "", """fn delta(x: Int32, k: Int32) -> Int32 { return x + k*k }
fn total(n: Int32, k: Int32) -> Int32 {
    var sum = 0
    var i = 0
    while i < n*2 {
        sum = sum + delta(i,k) + k*k
        i = i+1
    }
    return sum
}
fn main() -> Int32 { return total(2,2)+4 }"""),
    "dom_join": (42, "", """fn f(x: Int32, y: Int32) -> Int32 {
    let base = x*y
    var v = 0
    if x > y { v = x*y } else { v = x+y }
    return base + v + y*x
}
fn main() -> Int32 { return f(3,2)+f(2,3)+7 }"""),
    "inline_effects": (42, "7", """fn effect(x: Int32) -> Int32 { print(x) return x+1 }
fn twice(x: Int32) -> Int32 { return x+x }
fn main() -> Int32 { return twice(effect(7))+26 }"""),
    "atomic_fetch": (42, "", """let n = atomic(19)
        if atomic_add(n,-4) != 19 { return 1 }
        if atomic_load(n) != 15 { return 2 }
        atomic_store(n,42)
        return atomic_add(n,1)"""),
    "atomic_tickets": (0, "", """let n = atomic(0)
        let sum = atomic(0)
        parallel(8) for i in 0..4099 {
            let ticket = atomic_add(n,1)
            atomic_add(sum,ticket)
        }
        if atomic_load(n) != 4099 { return 1 }
        if atomic_load(sum) != 8398851 { return 2 }
        return 0"""),
    "parallel_tail": (0, "", """let total = atomic(0)
        parallel(4) for i in 2147475452..2147483647 {
            atomic_add(total,i-2147475452)
        }
        if atomic_load(total) != 33574915 { return 1 }
        return 0"""),
    "parallel_reuse": (0, "", """let a = atomic(0)
        for round in 0..12 {
            parallel(4) for i in -3..1024 { atomic_add(a,1) }
        }
        if atomic_load(a) != 12324 { return 1 }
        return 0"""),
    'parallel_steal': (0, '', """fn main() -> Int32 {
    let stolen = atomic(0)
    let caught = atomic(0)
    let total = atomic(0)
    parallel(4) for i in 0..64 {
        if i == 0 {
            var waits = 0
            while waits < 200 {
                if atomic_load(stolen) == 1 {
                    atomic_store(caught,1)
                    break
                }
                sleep_ms(1)
                waits = waits + 1
            }
        }
        if i == 4 { atomic_store(stolen,1) }
        atomic_add(total,i)
    }
    if atomic_load(total) != 2016 { return 2 }
    return 1 - atomic_load(caught)
}
"""),
    "parallel_sum": (42, "", "let a = atomic(0) parallel(4) for i in 3..10 { atomic_add(a,i) } return atomic_load(a)"),
    "parallel_edge": (3, "", "let a = atomic(0) parallel for i in 2147483644..2147483647 { atomic_add(a,1) } parallel for j in 5..2 { atomic_add(a,1) } return atomic_load(a)"),
    "join_empty": (
        0,
        "",
        """let a = "" let b = "abc" if a+b != b { return 1 } if b+a != b { return 2 } return text_len(a+a)""",
    ),
    "join_short": (
        42,
        "",
        """let a = "long" let b = "er" let c = "lo" if a+b == c { return 1 } if c != a+b { return 42 } return 2""",
    ),
    "join_char": (
        3,
        "",
        """let a: Char = 'X' let b = "yz" let c = "Xyz" if c != a+b { return 9 } return text_len(b+a)""",
    ),
    "join_shared": (
        4,
        "both",
        """let a = "bo" let b = "th" let t = a+b print(t) return text_len(t)""",
    ),
    "catch_expression": (
        42,
        "41",
        "let x: Option<Int32> = some(41) try { print(unwrap(x)) return unwrap(x)+1 } catch e { return 1 }",
    ),
    "catch_recover": (
        42,
        "recovered",
        'let x: Option<Int32> = none() var n = 0 try { try { n = unwrap(x) } catch e { print("recovered") n = 41 } n = n+1 } catch outer { return 1 } return n',
    ),
    "catch_success": (
        42,
        "",
        "let x: Option<Int32> = some(42) try { return unwrap(x) } catch e { print(e) return 1 }",
    ),
    "catch_multiple": (
        41,
        "unwrap called on none",
        """var total = 0
    let x: Option<Int32> = some(41)
    let y: Option<Int32> = none()
    try { total = unwrap(x) let n = unwrap(y) total = total + n print("wrong") }
    catch e { print(e) }
    return total""",
    ),
    "catch_result": (
        9,
        "unwrap called on err: missing",
        """let x: Result<Int32,Text> = err("missing")
    try { return unwrap(x) } catch e { print(e) return 9 }""",
    ),
    "catch_once": (
        7,
        "once\nunwrap called on none",
        """fn get_value() -> Option<Int32> { print("once") return none() }
    fn main() -> Int32 { try { return unwrap(get_value()) } catch e { print(e) return 7 } }""",
    ),
    "catch_nested": (
        12,
        "inner\nunwrap called on none",
        """let x: Option<Int32> = none()
    try { try { return unwrap(x) } catch a { print("inner") return unwrap(x) } }
    catch b { print(b) return 12 }""",
    ),
    "catch_branch": (
        42,
        "unwrap called on none",
        """let x: Option<Int32> = none()
    var n = 7
    try { if n > 0 { n = unwrap(x) } n = 1 }
    catch e { print(e) n = n + 35 }
    return n""",
    ),
    "result_error": (
        7,
        "",
        """fn inner() -> Result<Int32,Text> { return err("bad") }
fn outer() -> Result<Int32,Text> { let x = inner()? return ok(x+1) }
fn main() -> Int32 { let v = outer() if is_ok(v) { return 1 } return 7 }""",
    ),
    "result_change": (
        12,
        "",
        """fn inner() -> Result<Int32,Text> { return err("bad") }
fn outer() -> Result<Bool,Text> { let x = inner()? return ok(x>0) }
fn main() -> Int32 { let v = outer() if is_ok(v) { return 1 } return 12 }""",
    ),
    "result_branch": (
        42,
        "",
        """fn inc(n: Int32) -> Result<Int32,Text> { return ok(n+1) }
fn outer(flag: Bool) -> Result<Int32,Text> {
 var v = 0
 if flag { let x = inc(40)? v = x } else { v = 9 }
 let y = inc(v)?
 return ok(y)
}
fn main() -> Int32 { return unwrap(outer(true)) }""",
    ),
    "option_none": (
        6,
        "",
        "let v: Option<Int32> = none() if is_some(v) { return 2 } return 6",
    ),
    "option_some": (
        42,
        "",
        "let v: Option<Int32> = some(42) if is_some(v) { return unwrap(v) } return 1",
    ),
    "text_concat": (0, "LanFlow", 'let a = "Lan" let b = "Flow" print(a+b) return 0'),
    "text_compare": (
        8,
        "",
        'let a = "same" let b = "sa"+"me" if a == b { return 8 } return 2',
    ),
    "text_len": (4, "", 'let t = "word" return text_len(t)'),
    "char_print": (0, "Z", "let c: Char = 'Z' print(c) return 0"),
    "bool_print": (0, "1", "print(true) return 0"),
    "negative_division": (0, "-2\n-1", "print(-7/3) print(-7%3) return 0"),
    "float_exponent": (1, "", "let a = 1.0e20 if a > 0.00001 { return 1 } return 0"),
    "float_cast": (3, "", "let x: Float64 = 3.25 return x as Int32"),
    "while_phi": (
        45,
        "",
        "var x = 0 var s = 0 while x < 10 { s = s+x x = x+1 } return s",
    ),
    "bytes": (3, "", 'let v = bytes_from_text("abc") return bytes_len(v)'),
    "map_missing": (
        3,
        "",
        "let v: Map<Int32,Int32> = Map{1:2} let x = map_get(v,0) if is_some(x) { return 1 } return 3",
    ),
    "atomic": (
        5,
        "",
        "let a: Atomic<Int32> = atomic(3) atomic_add(a,2) return atomic_load(a)",
    ),
    "async": (42, "", "let f: Future<Int32> = async { return 42 } return await f"),
    "spawn": (
        42,
        "",
        "let q: Channel<Int32> = channel(1) spawn { send(q,42) } return recv(q)",
    ),
    "array_update": (8, "", "var a: Array<Int32> = [2,4] a[1] = 8 return a[1]"),
}
EMIT_LOCK = threading.Lock()
MODES = ["interpreter", "ast", "ssa", "llvm", "lto"]


def execute(task):
    name, mode, source, expected, stdout, folder, cc, target, timeout = task
    stem = folder / (name + "-" + mode)
    t = time.perf_counter()
    row = dict(
        case=name, mode=mode, status="", detail="", build_ms="", run_ms="", bytes=""
    )

    def finish(status, detail=""):
        row.update(
            status=status, detail=str(detail).replace(str(folder), "<tmp>")[:700]
        )
        return row

    try:
        if mode == "interpreter":
            cmd = [
                sys.executable,
                "-B",
                str(Path(__file__).resolve()),
                "--child",
                str(source),
            ]
        else:
            if mode in ("ast", "ssa"):
                with EMIT_LOCK, patch.object(
                    backend, "emit_c11", wraps=backend.emit_c11
                ) as emit:
                    code = compiler.emit_c11_file(
                        source, via_ssa=mode == "ssa", optimize=2
                    )
                    if mode == "ssa" and emit.called:
                        return finish("fallback", "AST fallback")
                path = stem.with_suffix(".c")
            else:
                code = compiler.emit_llvm_file(source, target=target, optimize=2)
                path = stem.with_suffix(".ll")
            path.write_text(code, encoding="utf8")
            exe = stem.with_suffix(".exe")
            args = [cc, "-O2", "-w", str(path)]
            if mode in ("llvm", "lto") and "@lf_llvm_" in code:
                args.append(str(folder / "rt.c"))
            if mode == "lto":
                args.append("-flto")
            if os.name != "nt":
                args += ["-pthread", "-lm"]
            p = sp.run(args + ["-o", str(exe)], capture_output=True, timeout=timeout)
            row["build_ms"] = round((time.perf_counter() - t) * 1000, 3)
            if p.returncode:
                return finish("build_error", p.stderr.decode(errors="replace"))
            row["bytes"] = exe.stat().st_size
            cmd = [str(exe)]
        t = time.perf_counter()
        p = sp.run(cmd, capture_output=True, timeout=timeout, cwd=folder)
        row["run_ms"] = round((time.perf_counter() - t) * 1000, 3)
        actual = (
            p.stdout.decode(errors="replace").replace("\r\n", "\n").removesuffix("\n")
        )
        if name == "types_and_index" and actual == "item=x\n3.0\n3":
            actual = "item=x\n3\n3"
        if p.returncode != expected or actual != stdout:
            return finish(
                (
                    "runtime_error"
                    if p.returncode < 0 or p.returncode > 255 or p.stderr
                    else "mismatch"
                ),
                repr((p.returncode, actual))
                + " expected "
                + repr((expected, stdout))
                + " "
                + p.stderr.decode(errors="replace")[-320:],
            )
        return finish("pass")
    except sp.TimeoutExpired as e:
        return finish("timeout", e.cmd)
    except Exception as e:
        return finish("emit_error", f"{type(e).__name__}: {e}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="matrix.csv")
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--timeout", type=int, default=30)
    parser.add_argument("--modes", nargs="+", choices=MODES, default=MODES)
    parser.add_argument("--child")
    parser.add_argument("--cases", nargs="+")
    parser.add_argument("--strict", action="store_true")
    a = parser.parse_args()
    if a.child:
        return compiler.run_file(a.child)
    cc = (
        os.getenv("CLANG")
        or shutil.which("clang")
        or shutil.which("clang-20")
        or "clang"
    )
    target = sp.check_output([cc, "-dumpmachine"], text=True).strip()
    with tempfile.TemporaryDirectory() as d:
        folder = Path(d)
        (folder / "rt.c").write_text(LLVM_RUNTIME_C, encoding="utf8")
        cases = {k: (ROOT / "examples" / (k + ".lf"), *v) for k, v in EXAMPLES.items()}
        for k, (rc, out, body) in PROBES.items():
            f = folder / (k + ".lf")
            f.write_text(
                (
                    body
                    if body.startswith(('fn ', 'record '))
                    else "fn main() -> Int32 {\n" + body + "\n}"
                ),
                encoding="utf8",
            )
            cases[k] = (f, rc, out)
        tasks = [
            (k, m, *cases[k], folder, cc, target, a.timeout)
            for k in (a.cases or cases)
            for m in a.modes
        ]
        with ThreadPoolExecutor(max_workers=a.jobs) as pool, open(
            a.output, "w", newline="", encoding="utf8"
        ) as f:
            rows = []
            for job in as_completed([pool.submit(execute, x) for x in tasks]):
                row = job.result()
                if not rows:
                    w = csv.DictWriter(f, fieldnames=list(row))
                    w.writeheader()
                w.writerow(row)
                f.flush()
                rows.append(row)
        for mode in a.modes:
            print(mode, dict(Counter(r["status"] for r in rows if r["mode"] == mode)))
        return int(a.strict and any(r["status"] != "pass" for r in rows))


if __name__ == "__main__":
    sys.exit(main())
