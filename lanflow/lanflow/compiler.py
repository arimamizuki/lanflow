from .interpreter import Interpreter
from .backend import emit_c11
from .ir import lower_to_ssa
from .lexer import Lexer
from .parser import Parser
from .typesys import TypeChecker


def parse_source(source: str):
    tokens = Lexer(source).tokenize()
    return Parser(tokens).parse()


def check_source(source: str):
    program = parse_source(source)
    TypeChecker(program).check()
    return program


def run_source(source: str) -> int:
    program = check_source(source)
    return Interpreter(program).run()
from pathlib import Path

from .ast import Program
from .errors import LanFlowError


def load_file(path: str | Path, _stack: tuple[Path, ...] = ()) -> Program:
    path = Path(path).resolve()
    if path in _stack:
        cycle = " -> ".join(str(item.name) for item in (*_stack, path))
        raise LanFlowError(f"cyclic module import: {cycle}")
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
    for import_decl in program.imports:
        imported_path = path.parent.joinpath(*import_decl.module.split("."))
        if imported_path.suffix != ".lf":
            imported_path = imported_path.with_suffix(".lf")
        imported = load_file(imported_path, (*_stack, path))
        functions.extend(imported.functions)
        records.extend(imported.records)
        enums.extend(imported.enums)
        type_aliases.extend(imported.type_aliases)
        interfaces.extend(imported.interfaces)
        impls.extend(imported.impls)
        stages.extend(imported.stages)
        pipelines.extend(imported.pipelines)
    functions.extend(program.functions)
    records.extend(program.records)
    enums.extend(program.enums)
    type_aliases.extend(program.type_aliases)
    interfaces.extend(program.interfaces)
    impls.extend(program.impls)
    stages.extend(program.stages)
    pipelines.extend(program.pipelines)
    return Program(program.span, functions, records, enums, program.module_name, [], type_aliases, interfaces, impls, stages, pipelines)


def check_file(path: str | Path):
    program = load_file(path)
    TypeChecker(program).check()
    return program


def run_file(path: str | Path) -> int:
    return Interpreter(check_file(path)).run()


def emit_c11_source(source: str) -> str:
    return emit_c11(check_source(source))


def emit_c11_file(path: str | Path) -> str:
    return emit_c11(check_file(path))


def emit_ssa_source(source: str) -> str:
    return lower_to_ssa(check_source(source)).render()


def emit_ssa_file(path: str | Path) -> str:
    return lower_to_ssa(check_file(path)).render()
