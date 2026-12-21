"""Compare native LanFlow type-check results with the host checker."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lanflow.compiler import load_file, parse_source
from lanflow.errors import LanFlowError
from lanflow.typesys import TypeChecker


def host(source: str, *, path: Path | None = None) -> str:
    """Return the host checker's success marker or its raw LanFlow message."""
    try:
        program = parse_source(source) if path is None else load_file(path)
        TypeChecker(program).check_types()
    except LanFlowError as error:
        # The bootstrap diagnostic has the full missing path, without the
        # platform-specific strerror that load_file appends.
        if isinstance(error.__cause__, FileNotFoundError):
            return f"cannot read module {error.__cause__.filename}"
        return error.message
    return "ok"


def cases():
    """Yield fixture cases after checking their expected results on the host."""
    data = json.loads((Path(__file__).with_name("semantic_cases.json")).read_text(encoding="utf8"))
    for item in data:
        name, source, expected = item["name"], item["source"], item["expected"]
        parse_source(source)
        actual = host(source)
        if actual != expected:
            raise AssertionError(f"{name}: fixture expects {expected!r}, host returned {actual!r}")
        yield name, source


def sample_path(root: Path, label: str) -> Path | None:
    if label == "lanflow_front.lf":
        return root / "bootstrap" / label
    if Path(label).name == label and label.endswith(".lf"):
        candidate = root / "examples" / label
        if candidate.is_file():
            return candidate
    return None


def copy_samples(work: Path) -> None:
    shutil.copytree(ROOT / "examples", work / "examples")
    shutil.copytree(ROOT / "bootstrap/frontend", work / "bootstrap/frontend")


def materialize(work: Path, label: str, source: str) -> Path:
    # Extracted snippets must not see modules next to real entry files.
    path = sample_path(work, label) or work / "source.lf"
    path.write_text(source, encoding="utf8")
    return path


def verify(executables, cases):
    """Compare each executable's --check output and status against the host."""
    if not executables:
        raise ValueError("provide at least one native frontend")
    valid = invalid = 0
    errors = []
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp).resolve()
        copy_samples(work)
        for label, source in cases:
            path = materialize(work, label, source)
            expected = host(source, path=path)
            expected_stdout = "ok" if expected == "ok" else "err " + expected
            expected_status = 0 if expected == "ok" else 1
            if expected == "ok":
                valid += 1
            else:
                invalid += 1
            for exe in executables:
                try:
                    done = subprocess.run(
                        [str(exe), str(path), "--check"], capture_output=True,
                        text=True, encoding="utf8", timeout=20,
                    )
                    if done.returncode != expected_status or done.stdout != expected_stdout + "\n":
                        errors.append(
                            f"{Path(exe).name} {label}: exit/stdout "
                            f"({done.returncode}, {done.stdout!r}), expected "
                            f"({expected_status}, {expected_stdout!r})"
                        )
                except (OSError, subprocess.TimeoutExpired) as error:
                    errors.append(f"{Path(exe).name} {label}: {error}")
    if errors:
        raise AssertionError(f"{len(errors)} differences across {valid} valid, {invalid} invalid\n" + "\n".join(errors[:20]))
    return valid, invalid


def corpus():
    """Include all parseable syntax fixtures. Count malformed snippets separately."""
    from bootstrap.check_front import samples

    inputs = list(cases())
    skipped = 0
    for label, source in samples(ROOT):
        try:
            parse_source(source)
        except LanFlowError:
            if label.endswith(".lf"):
                raise
            skipped += 1
            continue
        inputs.append((label, source))
    return inputs, skipped


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executables", nargs="+", type=Path)
    parser.add_argument("--corpus", action="store_true", help="append parseable check_front samples")
    args = parser.parse_args()

    all_cases, skipped = corpus() if args.corpus else (list(cases()), 0)
    valid, invalid = verify([exe.resolve() for exe in args.executables], all_cases)
    print(f"{valid} valid, {invalid} invalid; {skipped} syntax failures skipped")


if __name__ == "__main__":
    main()
