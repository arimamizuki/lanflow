import argparse
import json
import sys
from pathlib import Path

from .audit import audit_file
from .cache import IncrementalCache
from .compiler import build_llvm_native_file, build_native_file, emit_c11_file, emit_llvm_file, emit_ssa_file, run_file
from .errors import LanFlowError, render_diagnostic
from .formatter import format_file
from .lsp import LspServer
from .pkg import PackageGraph, init_package


def _cmd_fmt(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="lanflow fmt")
    parser.add_argument("target", type=Path)
    parser.add_argument("--check", action="store_true", help="Exit non-zero if formatting changes are needed")
    args = parser.parse_args(argv)
    files = sorted(args.target.rglob("*.lf")) if args.target.is_dir() else [args.target]
    dirty = 0
    for f in files:
        _, changed = format_file(f, write=not args.check)
        if changed:
            dirty += 1
            print(f"{'needs format' if args.check else 'formatted'}: {f}")
    if args.check and dirty:
        return 1
    return 0


def _cmd_pkg(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="lanflow pkg")
    parser.add_argument("action", choices=["init", "lock", "check"])
    parser.add_argument("dir", type=Path, nargs="?", default=Path("."))
    parser.add_argument("--name", default=None)
    args = parser.parse_args(argv)
    if args.action == "init":
        root = init_package(args.dir, name=args.name)
        print(f"initialized: {root / 'lanflow.toml'}")
        return 0
    graph = PackageGraph.from_dir(args.dir)
    if args.action == "lock":
        lock_file = graph.write_lockfile()
        print(f"locked: {lock_file}")
        return 0
    order = [p.manifest.name for p in graph.build_order()]
    print(f"ok: {' -> '.join(order)}")
    return 0


def _cmd_cache(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="lanflow cache")
    parser.add_argument("action", choices=["stats", "clear"])
    parser.add_argument("cache_dir", type=Path, nargs="?", default=Path(".lanflow-cache"))
    args = parser.parse_args(argv)
    cache = IncrementalCache(args.cache_dir)
    if args.action == "clear":
        removed = cache.clear()
        print(f"cleared: {removed}")
        return 0
    st = cache.stats()
    print(f"entries={st.entries} bytes={st.total_bytes} hits={st.hits} misses={st.misses}")
    return 0


def main(argv: list[str] | None = None) -> int:
    args_list = list(sys.argv[1:] if argv is None else argv)
    try:
        if args_list and args_list[0] == "fmt":
            return _cmd_fmt(args_list[1:])
        if args_list and args_list[0] == "lsp":
            LspServer().serve_streams(sys.stdin.buffer, sys.stdout.buffer)
            return 0
        if args_list and args_list[0] == "pkg":
            return _cmd_pkg(args_list[1:])
        if args_list and args_list[0] == "cache":
            return _cmd_cache(args_list[1:])

        parser = argparse.ArgumentParser(prog="lanflow", description="LanFlow language toolchain")
        parser.add_argument("file", type=Path)
        parser.add_argument("command", choices=["check", "audit", "run", "emit-c", "emit-ir", "emit-llvm", "build"], nargs="?", default="check")
        parser.add_argument("--opt", type=int, default=None, help="Optimization level (defaults: 0 for emit-ir, 2 for emit-llvm/build)")
        parser.add_argument("--target", default=None, help="LLVM target triple for emit-llvm")
        parser.add_argument("--wasm", action="store_true", help="Shortcut for --target wasm32-unknown-unknown")
        parser.add_argument("--via-llvm", action="store_true", help="Build native code via SSA and LLVM IR")
        parser.add_argument("--separate-c", action="store_true",
                            help="Compile C helpers separately from LanFlow LLVM IR")
        parser.add_argument("--lto", action="store_true", help="Enable Clang link-time optimization for --via-llvm")
        parser.add_argument("--via-ssa", action="store_true", help="Emit or build through the SSA C11 backend")
        parser.add_argument("-g", "--debug", dest="debug", action="store_true", help="Emit DWARF and source line mappings")
        parser.add_argument("--release", action="store_true", help="Enable release build (-O3 -DNDEBUG -s)")
        parser.add_argument("--cache", action="store_true", help="Enable content-addressed incremental build cache")
        parser.add_argument("--cache-dir", type=Path, default=None, help="Custom incremental cache directory")
        parser.add_argument("-o", "--output", type=Path, default=None, help="Output executable path for build")
        parser.add_argument("--c-src", action="append", default=[], help="Extra C source/object file to link during build")
        parser.add_argument("-l", "--lib", action="append", default=[], help="External library name to link during build")
        parser.add_argument("--strict-effects", action="store_true", help="Treat omitted effect contracts as pure")
        parser.add_argument("--json", action="store_true", help="Emit check or audit results as JSON")
        if len(args_list) >= 2 and args_list[0] in {"audit", "check"}:
            args_list.append(args_list.pop(0))
        args = parser.parse_intermixed_args(args_list)
        if args.json and args.command not in {"check", "audit"}:
            parser.error("--json requires check or audit")
        if args.separate_c and (not args.via_llvm or args.lto):
            parser.error("--separate-c requires --via-llvm without --lto")
        if args.lto and not args.via_llvm:
            parser.error("--lto requires --via-llvm")
        if args.via_llvm:
            if args.command != "build" or args.via_ssa or args.wasm or args.target is not None:
                parser.error("--via-llvm requires a host build without --via-ssa, --wasm or --target")
            if args.cache or args.cache_dir is not None or args.debug:
                parser.error("LLVM native builds do not yet support cache or debug mappings")
            out = build_llvm_native_file(
                args.file, output_path=args.output, strict_effects=args.strict_effects,
                opt_level=3 if args.release else (2 if args.opt is None else args.opt),
                extra_c_files=args.c_src, link_libs=args.lib, lto=args.lto, release=args.release,
                separate_c=args.separate_c,
            )
            print(f"built: {out}")
            return 0

        if args.command in {"check", "audit"}:
            report = audit_file(args.file, strict_effects=args.strict_effects)
            if args.command == "audit":
                print(json.dumps(report.to_dict()) if args.json else report.render_text())
            elif args.json:
                print(json.dumps(dict(ok=not report.diagnostics, file=report.file,
                                      strict_effects=args.strict_effects, error_count=len(report.diagnostics),
                                      diagnostics=report.diagnostics)))
            elif report.diagnostics:
                print("\n\n".join(map(render_diagnostic, report.diagnostics)))
            else:
                print(f"ok: {args.file}")
            return int(report.verdict == "FAIL")
        if args.command == "emit-c":
            opt = 2 if args.opt is None else args.opt
            print(emit_c11_file(args.file, via_ssa=args.via_ssa, optimize=opt, debug_info=args.debug, strict_effects=args.strict_effects), end="")
            return 0
        if args.command == "emit-ir":
            opt = 0 if args.opt is None else args.opt
            print(emit_ssa_file(args.file, opt, strict_effects=args.strict_effects), end="")
            return 0
        if args.command == "emit-llvm":
            opt = 2 if args.opt is None else args.opt
            triple = "wasm32-unknown-unknown" if args.wasm else (args.target or "x86_64-pc-windows-msvc")
            print(emit_llvm_file(args.file, target=triple, optimize=opt, strict_effects=args.strict_effects), end="")
            return 0
        if args.command == "build":
            opt = 3 if args.release else (2 if args.opt is None else args.opt)
            cache = IncrementalCache(args.cache_dir) if (args.cache or args.cache_dir is not None) else None
            out = build_native_file(
                args.file,
                output_path=args.output,
                strict_effects=args.strict_effects,
                opt_level=opt,
                extra_c_files=args.c_src,
                link_libs=args.lib,
                via_ssa=args.via_ssa,
                release=args.release,
                cache=cache,
                debug_info=args.debug,
            )
            print(f"built: {out}")
            return 0
        return run_file(args.file, strict_effects=args.strict_effects)
    except LanFlowError as error:
        print(f"error: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
