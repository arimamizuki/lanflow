from .interpreter import Interpreter
from .backend import emit_c11
from .ir import lower_to_ssa, optimize_ssa
from .lexer import Lexer
from .llvm_backend import emit_llvm
from .ssa_backend import emit_c11_from_ssa
from .parser import Parser
from .typesys import TypeChecker


def parse_source(source: str):
    tokens = Lexer(source).tokenize()
    return Parser(tokens).parse()


def check_source(source: str):
    program = parse_source(source)
    TypeChecker(program).check()
    return program


def run_source(source: str, seed: int | None = None) -> int:
    program = check_source(source)
    return Interpreter(program, seed=seed).run()
from pathlib import Path

from .ast import Program
from .errors import LanFlowError


def _discover_package_paths(entry_path: Path) -> tuple[Path, ...]:
    cur = entry_path.parent
    for parent in (cur, *cur.parents):
        manifest = parent / "lanflow.toml"
        if manifest.is_file():
            from .pkg import PackageGraph
            graph = PackageGraph.from_dir(parent)
            return tuple(graph.module_search_paths())
    return ()


def _resolve_import_path(current_file: Path, module_name: str, search_paths: tuple[Path, ...]) -> Path:
    parts = module_name.split(".")
    rel_parts = parts[:-1] + [f"{parts[-1]}.lf"] if not parts[-1].endswith(".lf") else parts
    local_candidate = current_file.parent.joinpath(*rel_parts)
    if local_candidate.is_file() or not search_paths:
        return local_candidate
    for base in search_paths:
        cand = base.joinpath(*rel_parts)
        if cand.is_file():
            return cand
        if len(parts) >= 2 and base.parent.name == parts[0]:
            sub_cand = base.joinpath(*parts[1:-1], f"{parts[-1]}.lf")
            if sub_cand.is_file():
                return sub_cand
    return local_candidate


def load_file(
    path: str | Path,
    _stack: tuple[Path, ...] = (),
    search_paths: tuple[Path, ...] | None = None,
) -> Program:
    path = Path(path).resolve()
    if path in _stack:
        cycle = " -> ".join(str(item.name) for item in (*_stack, path))
        raise LanFlowError(f"cyclic module import: {cycle}")
    if search_paths is None and not _stack:
        search_paths = _discover_package_paths(path)
    active_paths = search_paths or ()
    try:
        source = path.read_text(encoding="utf-8")
    except OSError as error:
        raise LanFlowError(f"cannot read module {path}: {error}") from error
    program = parse_source(source)
    functions = []
    records = []
    enums = []
    type_aliases = []
    interfaces = []
    impls = []
    stages = []
    pipelines = []
    externs = []
    py_imports = []
    for import_decl in program.imports:
        imported_path = _resolve_import_path(path, import_decl.module, active_paths)
        imported = load_file(imported_path, (*_stack, path), active_paths)
        functions.extend(imported.functions)
        records.extend(imported.records)
        enums.extend(imported.enums)
        type_aliases.extend(imported.type_aliases)
        interfaces.extend(imported.interfaces)
        impls.extend(imported.impls)
        stages.extend(imported.stages)
        pipelines.extend(imported.pipelines)
        externs.extend(imported.externs)
        py_imports.extend(getattr(imported, "py_imports", []))
    functions.extend(program.functions)
    records.extend(program.records)
    enums.extend(program.enums)
    type_aliases.extend(program.type_aliases)
    interfaces.extend(program.interfaces)
    impls.extend(program.impls)
    stages.extend(program.stages)
    pipelines.extend(program.pipelines)
    externs.extend(getattr(program, "externs", []))
    py_imports.extend(getattr(program, "py_imports", []))
    return Program(program.span, functions, records, enums, program.module_name, [], type_aliases, interfaces, impls, stages, pipelines, externs, py_imports)


def check_file(path: str | Path):
    program = load_file(path)
    TypeChecker(program).check()
    return program


def run_file(path: str | Path) -> int:
    return Interpreter(check_file(path)).run()


def emit_c11_ssa_source(source: str, optimize: int = 2, debug_info: bool = False, source_name: str | None = None) -> str:
    program = check_source(source)
    if program.stages or program.pipelines:
        # Topology lowering currently reuses the AST C11 emitter.
        return emit_c11(program, debug_info=debug_info, source_name=source_name)
    return emit_c11_from_ssa(program, optimize=optimize, debug_info=debug_info, source_name=source_name)


def emit_c11_ssa_file(path: str | Path, optimize: int = 2, debug_info: bool = False, source_name: str | None = None) -> str:
    program = check_file(path)
    if program.stages or program.pipelines:
        # Topology lowering currently reuses the AST C11 emitter.
        return emit_c11(program, debug_info=debug_info, source_name=source_name)
    return emit_c11_from_ssa(program, optimize=optimize, debug_info=debug_info, source_name=source_name)


def emit_c11_source(source: str, via_ssa: bool = False, optimize: int = 2, debug_info: bool = False, source_name: str | None = None) -> str:
    return emit_c11_ssa_source(source, optimize, debug_info, source_name) if via_ssa else emit_c11(check_source(source), debug_info=debug_info, source_name=source_name)


def emit_c11_file(path: str | Path, via_ssa: bool = False, optimize: int = 2, debug_info: bool = False, source_name: str | None = None) -> str:
    dbg_name = source_name or (str(path) if debug_info else None)
    return emit_c11_ssa_file(path, optimize, debug_info, dbg_name) if via_ssa else emit_c11(check_file(path), debug_info=debug_info, source_name=dbg_name)


def emit_ssa_source(source: str, optimize: int = 0) -> str:
    module = lower_to_ssa(check_source(source))
    return optimize_ssa(module, optimize).render() if optimize else module.render()


def emit_ssa_file(path: str | Path, optimize: int = 0) -> str:
    module = lower_to_ssa(check_file(path))
    return optimize_ssa(module, optimize).render() if optimize else module.render()


def emit_llvm_source(source: str, target: str = "x86_64-pc-windows-msvc", optimize: int = 2) -> str:
    return emit_llvm(check_source(source), target=target, optimize=optimize).render()


def emit_llvm_file(path: str | Path, target: str = "x86_64-pc-windows-msvc", optimize: int = 2) -> str:
    return emit_llvm(check_file(path), target=target, optimize=optimize).render()


def build_llvm_native_source(
    source: str,
    output_path: str | Path,
    opt_level: int = 2,
    target: str = "x86_64-w64-windows-gnu",
) -> Path:
    """Compile LLVM IR and its optional native ABI shim with Clang."""
    import shutil
    import subprocess

    clang = shutil.which("clang") or (r"D:\tools\llvm-mingw\bin\clang.exe" if Path(r"D:\tools\llvm-mingw\bin\clang.exe").exists() else None)
    if not clang:
        raise LanFlowError("LLVM native build requires clang")
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    ll_path = out.with_suffix(".ll")
    ir = emit_llvm_source(source, target=target, optimize=opt_level)
    ll_path.write_text(ir, encoding="utf-8")
    cmd = [clang, "-std=c11", f"-O{max(0, min(3, opt_level))}", "-Wall", "-Werror", str(ll_path)]
    if "@lf_llvm_" in ir:
        from .llvm_rt import LLVM_RUNTIME_C
        c_path = out.with_name(out.stem + "_llvm_rt.c")
        c_path.write_text(LLVM_RUNTIME_C, encoding="utf-8")
        cmd.append(str(c_path))
        if not target.startswith("x86_64-w64-windows"):
            cmd.append("-pthread")
    cmd.extend(["-o", str(out)])
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode:
        raise LanFlowError(f"LLVM native build failed:\n{result.stderr.strip()}")
    return out


def _compile_c11_binary(
    c_code: str,
    output_path: str | Path,
    opt_level: int = 2,
    extra_c_files: list[str | Path] | None = None,
    link_libs: list[str] | None = None,
    release: bool = False,
    debug_info: bool = False,
) -> Path:
    import shutil
    import subprocess
    import tempfile

    gcc = shutil.which("gcc") or (r"D:\c++\bin\gcc.exe" if Path(r"D:\c++\bin\gcc.exe").exists() else None)
    if not gcc:
        raise LanFlowError("native build requires gcc in PATH or D:\\c++\\bin\\gcc.exe")
    eff_opt = 3 if release else max(0, min(3, opt_level))
    c_main = c_code.replace("int32_t main(void) {", "int main(void) {").replace("int32_t main(void);", "int main(void);")
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        c_file = Path(td) / "main.c"
        c_file.write_text(c_main, encoding="utf-8")
        cmd = [gcc, "-std=c11", f"-O{eff_opt}", "-Wall"]
        if release:
            cmd.extend(["-DNDEBUG"] + ([] if debug_info else ["-s"]))
        if debug_info:
            cmd.append("-g")
        if "#include <Python.h>" in c_code:
            import os, sys, sysconfig
            py_home_c = str(Path(sys.base_prefix)).replace("\\", "\\\\")
            cmd.append(f'-DLF_PY_HOME=L"{py_home_c}"')
            for inc in dict.fromkeys(filter(None, [sysconfig.get_path("include"), sysconfig.get_path("platinclude")])):
                cmd.append(f"-I{inc}")
            if os.name == "nt":
                cmd.append(str(Path(sys.base_prefix) / f"python{sys.version_info.major}{sys.version_info.minor}.dll"))
            else:
                cmd.extend([f"-L{sysconfig.get_config_var('LIBDIR')}", f"-lpython{sys.version_info.major}.{sys.version_info.minor}"])
        cmd.append(str(c_file))
        for extra in extra_c_files or []:
            cmd.append(str(Path(extra)))
        cmd.extend(["-o", str(out)])
        for lib in link_libs or []:
            cmd.append(f"-l{lib}")
        import os as _os
        if _os.name == "nt" and "<winsock2.h>" in c_code:
            cmd.append("-lws2_32")
        if _os.name != "nt" and "<pthread.h>" in c_code:
            cmd.append("-lpthread")
        comp = subprocess.run(cmd, capture_output=True, text=True)
        if comp.returncode != 0:
            raise LanFlowError(f"native C11 build failed:\n{comp.stderr.strip()}")
    return out


def build_native_source(
    source: str,
    output_path: str | Path,
    opt_level: int = 2,
    extra_c_files: list[str | Path] | None = None,
    link_libs: list[str] | None = None,
    via_ssa: bool = False,
    release: bool = False,
    cache=None,
    debug_info: bool = False,
    source_name: str | None = None,
) -> Path:
    eff_opt = 3 if release else opt_level
    out = Path(output_path)
    if cache is not None:
        key = cache.make_key(
            source=source,
            backend=("ssa" if via_ssa else "ast") + ("-rel" if release else ""),
            opt_level=eff_opt,
            extra_files=extra_c_files,
            link_libs=link_libs,
            debug_info=debug_info,
            source_name=source_name if debug_info else None,
        )
        hit = cache.get_binary(key, out, suffix=out.suffix or ".exe")
        if hit is not None:
            return hit
        c_code = emit_c11_source(source, via_ssa=via_ssa, optimize=eff_opt, debug_info=debug_info, source_name=source_name)
        built = _compile_c11_binary(c_code, out, eff_opt, extra_c_files, link_libs, release=release, debug_info=debug_info)
        cache.put_binary(key, built, suffix=out.suffix or ".exe")
        return built
    return _compile_c11_binary(emit_c11_source(source, via_ssa=via_ssa, optimize=eff_opt, debug_info=debug_info, source_name=source_name), out, eff_opt, extra_c_files, link_libs, release=release, debug_info=debug_info)


def build_native_file(
    path: str | Path,
    output_path: str | Path | None = None,
    opt_level: int = 2,
    extra_c_files: list[str | Path] | None = None,
    link_libs: list[str] | None = None,
    via_ssa: bool = False,
    release: bool = False,
    cache=None,
    debug_info: bool = False,
    source_name: str | None = None,
) -> Path:
    src_path = Path(path)
    out = Path(output_path) if output_path else src_path.with_suffix(".exe")
    eff_opt = 3 if release else opt_level
    if cache is not None:
        key = cache.make_key(
            entry_file=src_path,
            backend=("ssa" if via_ssa else "ast") + ("-rel" if release else ""),
            opt_level=eff_opt,
            extra_files=extra_c_files,
            link_libs=link_libs,
            debug_info=debug_info,
            source_name=(source_name or str(src_path)) if debug_info else None,
        )
        hit = cache.get_binary(key, out, suffix=out.suffix or ".exe")
        if hit is not None:
            return hit
        built = _compile_c11_binary(emit_c11_file(src_path, via_ssa=via_ssa, optimize=eff_opt, debug_info=debug_info, source_name=source_name or (str(src_path) if debug_info else None)), out, eff_opt, extra_c_files, link_libs, release=release, debug_info=debug_info)
        cache.put_binary(key, built, suffix=out.suffix or ".exe")
        return built
    return _compile_c11_binary(emit_c11_file(src_path, via_ssa=via_ssa, optimize=eff_opt, debug_info=debug_info, source_name=source_name or (str(src_path) if debug_info else None)), out, eff_opt, extra_c_files, link_libs, release=release, debug_info=debug_info)
