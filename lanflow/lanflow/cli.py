import argparse
from pathlib import Path

from .compiler import check_file, emit_c11_file, emit_ssa_file, run_file
from .errors import LanFlowError


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="lanflow", description="LanFlow language prototype")
    parser.add_argument("file", type=Path)
    parser.add_argument("command", choices=["check", "run", "emit-c", "emit-ir"], nargs="?", default="check")
    args = parser.parse_args(argv)
    try:
        if args.command == "check":
            check_file(args.file)
            print(f"ok: {args.file}")
            return 0
        if args.command == "emit-c":
            print(emit_c11_file(args.file), end="")
            return 0
        if args.command == "emit-ir":
            print(emit_ssa_file(args.file), end="")
            return 0
        return run_file(args.file)
    except LanFlowError as error:
        print(f"error: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
