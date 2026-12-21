"""Compare native LanFlow S-expressions with the host syntax tree, before type checking."""
from __future__ import annotations

import argparse
import ast
from dataclasses import fields, is_dataclass
from pathlib import Path
import random
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lanflow.compiler import build_native_file, parse_source
from lanflow.errors import LanFlowError


def host_tree(value):
    """Preserve every syntax field, excluding spans and later inference metadata."""
    # The host parser lowers parallel loops immediately. Compare source
    # syntax (including the worker count), not generated scheduling code.
    if hasattr(value, "parallel_syntax"):
        loop, workers = value.parallel_syntax
        return ["ParallelForStmt", host_tree(workers), host_tree(loop)]
    if is_dataclass(value):
        return [type(value).__name__, *(host_tree(getattr(value, f.name))
                for f in fields(value) if f.name not in {"span", "resolved_param_types", "parallel_owned", "checked"})]
    if isinstance(value, (list, tuple)):
        return [host_tree(x) for x in value]
    if value is None:
        return "~"
    if isinstance(value, bool):
        return str(value).lower()
    return str(value)


_ATOM = re.compile(r"""\s+|[()]|"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|[^\s()'"]+""", re.S)


def read_tree(text):
    """Read the native output independently, without the host lexer or parser."""
    stack = [[]]
    pos = 0
    while pos < len(text):
        match = _ATOM.match(text, pos)
        if not match:
            raise ValueError(f"malformed atom at {pos}")
        word = match[0]
        pos = match.end()
        if word.isspace():
            continue
        if word == "(":
            stack.append([])
        elif word == ")":
            if len(stack) < 2:
                raise ValueError("extra closing parenthesis")
            node = stack.pop()
            if len(node) == 2 and node[0] == "IntLiteral":
                node[1] = str(int(node[1], 16 if node[1].lower().startswith("0x") else 10))
            elif len(node) == 2 and node[0] == "FloatLiteral":
                node[1] = str(float(node[1]))
            elif len(node) == 6 and node[0] == "StageDecl":
                node[3] = str(int(node[3]))
            stack[-1].append(node)
        else:
            if word[0] in ("'", '"'):
                word = re.sub(r"\\(.)", lambda m: {"n": "\n", "t": "\t", "r": "\r"}.get(m[1], m[1]), word[1:-1])
            stack[-1].append(word)
    if len(stack) != 1 or len(stack[0]) != 1:
        raise ValueError("expected exactly one complete tree")
    return stack[0][0]


def mismatch(a, b, path="Program"):
    if a == b:
        return None
    if isinstance(a, list) and isinstance(b, list):
        for i, (x, y) in enumerate(zip(a, b)):
            if x != y:
                return mismatch(x, y, f"{path}[{i}]")
        return f"{path} lengths {len(a)} != {len(b)}"
    return f"{path} expected {str(a)[:100]!r}, got {str(b)[:100]!r}"


def compare(exe, path, expected):
    done = subprocess.run([str(exe), str(path), "--ast"], capture_output=True, timeout=20)
    if expected is None:
        if done.returncode != 1 or not re.fullmatch(rb"err line=[1-9]\d*\s*", done.stdout):
            raise AssertionError(f"expected syntax error, exit={done.returncode}, output={done.stdout[:80]!r}")
        return
    if done.returncode:
        raise AssertionError(f"exit={done.returncode}, output={done.stdout[:80]!r}, stderr={done.stderr[:80]!r}")
    diff = mismatch(expected, read_tree(done.stdout.decode("utf8")))
    if diff:
        raise AssertionError(diff)


def samples(root):
    for file in [*sorted((root / "examples").glob("*.lf")), root / "bootstrap/lanflow_front.lf"]:
        yield file.name, file.read_text(encoding="utf8")
    seen = set()
    for test in sorted((root / "tests").rglob("*.py")):
        module = ast.parse(test.read_text(encoding="utf8"))
        fragments = {id(child) for node in ast.walk(module) if isinstance(node, ast.JoinedStr)
                     for child in node.values}
        for item in ast.walk(module):
            if id(item) in fragments:
                continue
            if not isinstance(item, ast.Constant) or not isinstance(item.value, str):
                continue
            src = item.value.strip()
            if src in seen or not re.match(r"(?:fn|async|record|enum|stage|pipeline|module|import|py_import|type|extern|interface|impl)\s", src):
                continue
            seen.add(src)
            yield f"{test.name}:{item.lineno}", src


def generated(seed, count):
    rng = random.Random(seed)
    ops = "|| && == != < > <= >= .. | ^ & << >> + - * / %".split()
    atoms = ["x", "1", "0x1E", "1.25e-2", "x.y", "(*p)[k]", "f(x, 2)?", "(x,)", "true", "x as Int32"]
    for i in range(count):
        rhs = rng.choice(atoms)
        for _ in range(rng.randint(2, 8)):
            rhs += " " + rng.choice(ops) + " " + rng.choice(atoms)
        yield f"expr:{seed}:{i}", "fn main() -> Int32 { return " + rhs + " }"


def mutations(root, seed, count_per_file):
    """Yield reproducible token mutations of the example corpus."""
    rng = random.Random(seed)
    seen = set()
    for path in sorted((root / "examples").glob("*.lf")):
        source = path.read_text(encoding="utf8")
        picks = list(re.finditer(r"[a-zA-Z_]+|\d+|=>|->|\.\.|\S", source))
        if not picks:
            continue
        for _ in range(count_per_file):
            token = rng.choice(picks)
            mutated = (source[:token.start()] + rng.choice(
                ["", ")", "+", "=", ",", "{", "[", ";", "..", "let", "42"]
            ) + source[token.end():])
            if mutated in seen:
                continue
            seen.add(mutated)
            yield f"{path.name}:{token.start()}:{len(seen)}", mutated


def verify(executables, cases):
    valid = invalid = 0
    errors = []
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "source.lf"
        for label, src in cases:
            try:
                expected = host_tree(parse_source(src))
                valid += 1
            except LanFlowError:
                if label.endswith(".lf"):
                    raise
                expected = None
                invalid += 1
            path.write_bytes(src.encode("utf8"))
            for exe in executables:
                try:
                    compare(exe, path, expected)
                except (AssertionError, ValueError, subprocess.TimeoutExpired) as error:
                    errors.append(f"{exe.name} {label}: {error}")
    if errors:
        raise AssertionError(f"{len(errors)} differences across {valid} valid, {invalid} invalid\n" + "\n".join(errors[:20]))
    return valid, invalid


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", action="append", type=Path)
    parser.add_argument("--corpus", type=Path, help="additional directory of source samples")
    parser.add_argument("--generated", type=int, default=64)
    parser.add_argument("--seed", type=int, default=17)
    parser.add_argument("--mutations", type=int, default=0,
                        help="token mutations per example file (default: 0)")
    args = parser.parse_args()
    if args.mutations < 0:
        parser.error("--mutations must be non-negative")
    with tempfile.TemporaryDirectory() as tmp:
        executables = [p.resolve() for p in args.exe or []]
        if not executables:
            for ssa in (False, True):
                executables.append(build_native_file(ROOT / "bootstrap/lanflow_front.lf",
                    Path(tmp) / ("ssa.exe" if ssa else "ast.exe"), via_ssa=ssa, release=True))
        cases = [*samples(ROOT), *generated(args.seed, args.generated)]
        if args.mutations:
            cases.extend(mutations(ROOT, args.seed, args.mutations))
        if args.corpus:
            cases.extend((str(p) + ":input", p.read_text(encoding="utf8"))
                         for p in sorted(args.corpus.rglob("*.lf")))
        valid, invalid = verify(executables, cases)
        print(f"{len(executables)} builds, {valid} matching trees, {invalid} matching rejections")


if __name__ == "__main__":
    main()
