"""Compare native LanFlow borrow-check results with the host checker."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lanflow.compiler import load_file, parse_source
from lanflow.errors import LanFlowError
from lanflow.typesys import TypeChecker
from lanflow.borrowck import Borrowck


def result(source: str, *, path: Path | None = None) -> str | None:
    """Return the expected marker/message, skipping programs that do not type-check."""
    try:
        program = load_file(path) if path else parse_source(source)
        TypeChecker(program).check_types()
    except LanFlowError:
        return None
    violations = Borrowck().check(program).violations
    return "ok" if not violations else violations[0].message


def cases():
    """Yield fixture cases after validating each expected result on the host."""
    fixture = Path(__file__).with_name("borrow_cases.json")
    for item in json.loads(fixture.read_text(encoding="utf8")):
        name, source, expected = item["name"], item["source"], item["expected"]
        actual = result(source)
        if actual is None:
            raise AssertionError(f"{name}: fixture does not pass type checking")
        if actual != expected:
            raise AssertionError(f"{name}: fixture expects {expected!r}, host returned {actual!r}")
        yield name, source


def corpus():
    """Combine validated borrow fixtures with type-correct frontend samples."""
    from bootstrap.check_semantics import corpus as semantic_corpus, copy_samples, materialize

    inputs = list(cases())
    # Parsing a string alone does not load imports. Select only programs that
    # pass type checking in exactly the filesystem used by both native probes.
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp).resolve()
        copy_samples(work)
        for label, source in semantic_corpus()[0]:
            if result(source, path=materialize(work, label, source)) is not None:
                inputs.append((label, source))
    return inputs


def verify(executables, inputs):
    """Compare native --borrow output and status; return accepted/rejected counts."""
    from bootstrap.check_semantics import copy_samples, materialize

    if not executables:
        raise ValueError("provide at least one native frontend")
    ok_count = err_count = 0
    errors = []
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp).resolve()
        copy_samples(work)
        for label, source in inputs:
            path = materialize(work, label, source)
            expected = result(source, path=path)
            if expected is None:
                raise AssertionError(f"{label}: input failed type checking")
            stdout = "ok" if expected == "ok" else "err " + expected
            status = 0 if expected == "ok" else 1
            if status == 0:
                ok_count += 1
            else:
                err_count += 1
            for exe in executables:
                try:
                    done = subprocess.run([str(exe), str(path), "--borrow"], capture_output=True,
                                          text=True, encoding="utf8", timeout=20)
                    if done.returncode != status or done.stdout != stdout + "\n":
                        errors.append(f"{Path(exe).name} {label}: ({done.returncode}, {done.stdout!r}), expected ({status}, {stdout!r})")
                except (OSError, subprocess.TimeoutExpired) as error:
                    errors.append(f"{Path(exe).name} {label}: {error}")
    if errors:
        raise AssertionError(f"{len(errors)} differences across {ok_count} ok, {err_count} rejected\n" + "\n".join(errors[:20]))
    return ok_count, err_count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executables", nargs="+", type=Path)
    parser.add_argument("--corpus", action="store_true", help="include type-correct frontend samples")
    args = parser.parse_args()
    good, rejected = verify([exe.resolve() for exe in args.executables], corpus() if args.corpus else cases())
    print(f"{good} ok, {rejected} rejected")


if __name__ == "__main__":
    main()
