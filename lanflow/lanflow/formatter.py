from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from .ast import (
    ArrayLiteral,
    AssignStmt,
    AsyncExpr,
    AwaitExpr,
    BinaryExpr,
    Block,
    BoolLiteral,
    BorrowExpr,
    BreakStmt,
    CallExpr,
    CastExpr,
    CharLiteral,
    ComptimeExpr,
    ContinueStmt,
    DeferStmt,
    DerefAssignStmt,
    DerefExpr,
    DoWhileStmt,
    EnumDecl,
    Expr,
    ExprStmt,
    ExternDecl,
    FieldAssignStmt,
    FieldExpr,
    FloatLiteral,
    ForStmt,
    FunctionDecl,
    IfExpr,
    IfStmt,
    ImplDecl,
    ImportDecl,
    IndexAssignStmt,
    IndexExpr,
    IntLiteral,
    InterfaceDecl,
    LambdaExpr,
    LetStmt,
    MapLiteral,
    MatchExpr,
    MatchStmt,
    NameExpr,
    PipelineDecl,
    Program,
    PyImportDecl,
    RangeExpr,
    RecordDecl,
    RecordLiteral,
    ReturnStmt,
    SelectStmt,
    SpawnStmt,
    StageDecl,
    Stmt,
    StringLiteral,
    TryCatchStmt,
    TryExpr,
    TupleLiteral,
    TypeAliasDecl,
    TypeName,
    UnaryExpr,
    WhileStmt,
)
from .lexer import Lexer
from .errors import LanFlowError
from .parser import Parser


def _extract_line_comments(source: str) -> tuple[dict[int, list[str]], dict[int, list[str]], bool]:
    """Collect ``//`` comments outside literals and detect block comments."""
    comments: dict[int, list[str]] = {}
    trailing: dict[int, list[str]] = {}
    has_block = False
    i = 0
    line = 1
    n = len(source)
    in_str: str | None = None
    while i < n:
        ch = source[i]
        if in_str is not None:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == in_str:
                in_str = None
            elif ch == "\n":
                line += 1
            i += 1
            continue
        if ch in ('"', "'"):
            in_str = ch
            i += 1
            continue
        if ch == "\n":
            line += 1
            i += 1
            continue
        if source.startswith("//", i):
            end = source.find("\n", i)
            if end == -1:
                end = n
            text = source[i:end].rstrip()
            before = source[source.rfind("\n", 0, i) + 1 : i].strip()
            if not before:
                comments.setdefault(line, []).append(text)
            else:
                trailing.setdefault(line, []).append(text)
            i = end
            continue
        if source.startswith("/*", i):
            has_block = True
            end = source.find("*/", i + 2)
            if end == -1:
                end = n
            else:
                end += 2
            line += source[i:end].count("\n")
            i = end
            continue
        i += 1
    return comments, trailing, has_block


class _AstFormatter:
    """Canonical idempotent source formatter for parsed LanFlow ASTs."""

    def __init__(self, indent_width: int = 4, comments: dict[int, list[str]] | None = None,
                 trailing: dict[int, list[str]] | None = None):
        self.indent = " " * indent_width
        self.comments = dict(comments or {})
        self.trailing = dict(trailing or {})
        self.last_comment_line = 0

    def _attach_trailing(self, source_line: int, rendered: list[str]) -> list[str]:
        if source_line in self.trailing and rendered:
            rendered[0] += " " + " ".join(self.trailing.pop(source_line))
        return rendered

    def _pop_comments_up_to(self, target_line: int, level: int) -> list[str]:
        if target_line <= 0:
            return []
        pad = self.indent * level
        out: list[str] = []
        for ln in sorted(k for k in self.comments if self.last_comment_line < k <= target_line):
            for c in self.comments.pop(ln):
                out.append(f"{pad}{c}")
        self.last_comment_line = max(self.last_comment_line, target_line)
        return out

    @staticmethod
    def _type(t: TypeName | None) -> str:
        if t is None:
            return ""
        if not t.args:
            return t.name
        return f"{t.name}<{', '.join(_AstFormatter._type(a) for a in t.args)}>"

    @staticmethod
    def _params(params) -> str:
        parts = []
        for p in params:
            if p.type_name is not None:
                parts.append(f"{p.name}: {_AstFormatter._type(p.type_name)}")
            else:
                parts.append(p.name)
        return ", ".join(parts)

    def _block(self, blk: Block, level: int) -> list[str]:
        lines: list[str] = []
        for index, stmt in enumerate(blk.statements):
            span = getattr(stmt, "span", None)
            if span is not None:
                lines.extend(self._pop_comments_up_to(span.line, level))
            rendered = self._stmt(stmt, level)
            if span is not None and not any(
                getattr(later, "span", None) is not None and later.span.line == span.line
                for later in blk.statements[index + 1:]
            ):
                self._attach_trailing(span.line, rendered)
            lines.extend(rendered)
        return lines

    def _stmt(self, stmt: Stmt, level: int) -> list[str]:
        pad = self.indent * level
        if hasattr(stmt, "parallel_syntax"):
            loop, count = stmt.parallel_syntax
            lines = self._stmt(loop, level)
            keyword = "parallel" if count is None else f"parallel({count})"
            lines[0] = pad + keyword + " " + lines[0][len(pad):]
            return lines
        if isinstance(stmt, LetStmt):
            kw = "var" if stmt.mutable else "let"
            ty = f": {self._type(stmt.type_name)}" if stmt.type_name is not None else ""
            return [f"{pad}{kw} {stmt.name}{ty} = {self._expr(stmt.initializer)}"]
        if isinstance(stmt, AssignStmt):
            return [f"{pad}{stmt.name} = {self._expr(stmt.value)}"]
        if isinstance(stmt, DerefAssignStmt):
            return [f"{pad}*{self._expr(stmt.target)} = {self._expr(stmt.value)}"]
        if isinstance(stmt, (FieldAssignStmt, IndexAssignStmt)):
            return [f"{pad}{self._expr(stmt.target)} = {self._expr(stmt.value)}"]
        if isinstance(stmt, ExprStmt):
            return [f"{pad}{self._expr(stmt.expression)}"]
        if isinstance(stmt, ReturnStmt):
            return [f"{pad}return" if stmt.value is None else f"{pad}return {self._expr(stmt.value)}"]
        if isinstance(stmt, BreakStmt):
            return [f"{pad}break"]
        if isinstance(stmt, ContinueStmt):
            return [f"{pad}continue"]
        if isinstance(stmt, IfStmt):
            lines = [f"{pad}if {self._expr(stmt.condition)} {{"]
            lines.extend(self._block(stmt.then_block, level + 1))
            else_b = stmt.else_block
            while else_b is not None and len(else_b.statements) == 1 and isinstance(else_b.statements[0], IfStmt) and not hasattr(else_b.statements[0], "parallel_syntax"):
                inner = else_b.statements[0]
                lines.append(f"{pad}}} elif {self._expr(inner.condition)} {{")
                lines.extend(self._block(inner.then_block, level + 1))
                else_b = inner.else_block
            if else_b is not None:
                lines.append(f"{pad}}} else {{")
                lines.extend(self._block(else_b, level + 1))
            lines.append(f"{pad}}}")
            return lines
        if isinstance(stmt, WhileStmt):
            lines = [f"{pad}while {self._expr(stmt.condition)} {{"]
            lines.extend(self._block(stmt.body, level + 1))
            lines.append(f"{pad}}}")
            return lines
        if isinstance(stmt, DoWhileStmt):
            lines = [f"{pad}do {{"]
            lines.extend(self._block(stmt.body, level + 1))
            lines.append(f"{pad}}} while {self._expr(stmt.condition)}")
            return lines
        if isinstance(stmt, ForStmt):
            lines = [f"{pad}for {stmt.name} in {self._expr(stmt.iterable)} {{"]
            lines.extend(self._block(stmt.body, level + 1))
            lines.append(f"{pad}}}")
            return lines
        if isinstance(stmt, SpawnStmt):
            lines = [f"{pad}spawn {{"]
            lines.extend(self._block(stmt.body, level + 1))
            lines.append(f"{pad}}}")
            return lines
        if isinstance(stmt, DeferStmt):
            lines = [f"{pad}defer {{"]
            lines.extend(self._block(stmt.body, level + 1))
            lines.append(f"{pad}}}")
            return lines
        if isinstance(stmt, TryCatchStmt):
            lines = [f"{pad}try {{"]
            lines.extend(self._block(stmt.try_block, level + 1))
            lines.append(f"{pad}}} catch {stmt.error_name} {{")
            lines.extend(self._block(stmt.catch_block, level + 1))
            lines.append(f"{pad}}}")
            return lines
        if isinstance(stmt, MatchStmt):
            lines = [f"{pad}match {self._expr(stmt.subject)} {{"]
            arm_pad = self.indent * (level + 1)
            for idx, (ename, vname, body) in enumerate(stmt.arms):
                binds = stmt.arm_bindings[idx] if idx < len(stmt.arm_bindings) else []
                pat = "_" if ename == "_" else (f"{ename}.{vname}" + (f"({', '.join(binds)})" if binds else ""))
                lines.append(f"{arm_pad}{pat} => {{")
                lines.extend(self._block(body, level + 2))
                lines.append(f"{arm_pad}}}")
            lines.append(f"{pad}}}")
            return lines
        if isinstance(stmt, SelectStmt):
            lines = [f"{pad}select {{"]
            arm_pad = self.indent * (level + 1)
            for case in stmt.cases:
                lhs = f"{case.binding} = " if case.binding else ""
                lines.append(f"{arm_pad}case {lhs}{self._expr(case.operation)} => {{")
                lines.extend(self._block(case.body, level + 2))
                lines.append(f"{arm_pad}}}")
            if stmt.default_block is not None:
                lines.append(f"{arm_pad}default => {{")
                lines.extend(self._block(stmt.default_block, level + 2))
                lines.append(f"{arm_pad}}}")
            lines.append(f"{pad}}}")
            return lines
        raise ValueError(f"unsupported statement in formatter: {type(stmt).__name__}")

    def _expr(self, expr: Expr, parent_prec: int = 0) -> str:
        if isinstance(expr, IntLiteral):
            return str(expr.value)
        if isinstance(expr, FloatLiteral):
            return repr(expr.value)
        if isinstance(expr, BoolLiteral):
            return "true" if expr.value else "false"
        if isinstance(expr, StringLiteral):
            return json.dumps(expr.value, ensure_ascii=False)
        if isinstance(expr, CharLiteral):
            esc = expr.value.replace("\\", "\\\\").replace("'", "\\'").replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t")
            return f"'{esc}'"
        if isinstance(expr, NameExpr):
            return expr.name
        if isinstance(expr, ArrayLiteral):
            return f"[{', '.join(self._expr(e) for e in expr.elements)}]"
        if isinstance(expr, TupleLiteral):
            if not expr.elements:
                return "()"
            if len(expr.elements) == 1:
                return f"({self._expr(expr.elements[0])},)"
            return f"({', '.join(self._expr(e) for e in expr.elements)})"
        if isinstance(expr, MapLiteral):
            entries = ", ".join(f"{self._expr(k)}: {self._expr(v)}" for k, v in expr.entries)
            return f"Map{{{entries}}}"
        if isinstance(expr, RecordLiteral):
            fields = ", ".join(f"{name}: {self._expr(val)}" for name, val in expr.fields)
            return f"{expr.record_name} {{ {fields} }}" if fields else f"{expr.record_name} {{}}"
        if isinstance(expr, RangeExpr):
            s = f"{self._expr(expr.start, 4)}..{self._expr(expr.end, 4)}"
            return f"({s})" if parent_prec > 3 else s
        if isinstance(expr, UnaryExpr):
            s = f"{expr.operator}{self._expr(expr.operand, 11)}"
            return f"({s})" if parent_prec > 11 else s
        if isinstance(expr, BorrowExpr):
            prefix = "&mut " if expr.mutable else "&"
            s = f"{prefix}{self._expr(expr.operand, 11)}"
            return f"({s})" if parent_prec > 11 else s
        if isinstance(expr, DerefExpr):
            s = f"*{self._expr(expr.operand, 11)}"
            return f"({s})" if parent_prec > 11 else s
        if isinstance(expr, ComptimeExpr):
            return f"comptime {self._expr(expr.operand, 11)}"
        if isinstance(expr, AwaitExpr):
            return f"await {self._expr(expr.operand, 11)}"
        if isinstance(expr, TryExpr):
            return f"{self._expr(expr.operand, 12)}?"
        if isinstance(expr, CastExpr):
            s = f"{self._expr(expr.operand, 12)} as {self._type(expr.target_type)}"
            return f"({s})" if parent_prec > 12 else s
        if isinstance(expr, CallExpr):
            args = ", ".join(self._expr(a) for a in expr.arguments)
            return f"{self._expr(expr.callee, 13)}({args})"
        if isinstance(expr, IndexExpr):
            return f"{self._expr(expr.collection, 13)}[{self._expr(expr.index)}]"
        if isinstance(expr, FieldExpr):
            return f"{self._expr(expr.target, 13)}.{expr.field_name}"
        if isinstance(expr, BinaryExpr):
            prec = _BIN_PREC.get(expr.operator, 6)
            s = f"{self._expr(expr.left, prec)} {expr.operator} {self._expr(expr.right, prec + 1)}"
            return f"({s})" if parent_prec > prec else s
        if isinstance(expr, IfExpr):
            return f"if {self._expr(expr.condition)} {{ {self._expr(expr.then_expr)} }} else {{ {self._expr(expr.else_expr)} }}"
        if isinstance(expr, MatchExpr):
            arms = []
            for idx, (ename, vname, branch) in enumerate(expr.arms):
                binds = expr.arm_bindings[idx] if idx < len(expr.arm_bindings) else []
                pat = "_" if ename == "_" else (f"{ename}.{vname}" + (f"({', '.join(binds)})" if binds else ""))
                arms.append(f"{pat} => {{ {self._expr(branch)} }}")
            return f"match {self._expr(expr.subject)} {{ {' '.join(arms)} }}"
        if isinstance(expr, AsyncExpr):
            body_lines = self._block(expr.body, 1)
            if len(body_lines) <= 1:
                inner = body_lines[0].strip() if body_lines else ""
                return f"async {{ {inner} }}" if inner else "async {}"
            joined = "\n".join(line.strip() for line in body_lines)
            return f"async {{ {joined} }}"
        if isinstance(expr, LambdaExpr):
            ret = f" -> {self._type(expr.return_type)}" if expr.return_type is not None else ""
            body_lines = [ln.strip() for ln in self._block(expr.body, 1)]
            return f"fn({self._params(expr.params)}){ret} {{ {' '.join(body_lines)} }}"
        raise ValueError(f"unsupported expression in formatter: {type(expr).__name__}")

    def _fn_header(self, fn: FunctionDecl) -> str:
        tparams = f"<{', '.join(fn.type_params)}>" if fn.type_params else ""
        effects = f" effects {{{', '.join(fn.effects)}}}" if fn.effects or fn.effects_declared else ""
        where = ""
        if fn.constraints:
            grouped: dict[str, list[str]] = {}
            for tp, iface in fn.constraints:
                grouped.setdefault(tp, []).append(iface)
            clauses = [f"{tp}: {' + '.join(ifaces)}" for tp, ifaces in grouped.items()]
            where = f" where {', '.join(clauses)}"
        prefix = "async fn" if fn.is_async else "fn"
        return f"{prefix} {fn.name}{tparams}({self._params(fn.params)}) -> {self._type(fn.return_type)}{effects}{where}"

    def format_program(self, program: Program) -> str:
        out: list[str] = []
        if program.module_name:
            out.append(f"module {program.module_name}")
        for imp in program.imports:
            alias = f" as {imp.alias}" if imp.alias else ""
            out.append(f"import {imp.module}{alias}")
        for py in program.py_imports:
            mod = json.dumps(py.module) if "." in py.module else py.module
            alias = f" as {py.alias}" if py.alias != py.module.split(".")[-1] else ""
            out.append(f"py_import {mod}{alias}")
        if out:
            out.append("")

        decls: list[tuple[int, str, object]] = []
        for ta in program.type_aliases:
            decls.append((ta.span.line, "alias", ta))
        for ext in program.externs:
            decls.append((ext.span.line, "extern", ext))
        for rec in program.records:
            decls.append((rec.span.line, "record", rec))
        for en in program.enums:
            decls.append((en.span.line, "enum", en))
        for iface in program.interfaces:
            decls.append((iface.span.line, "interface", iface))
        for imp_d in program.impls:
            decls.append((imp_d.span.line, "impl", imp_d))
        for st in program.stages:
            decls.append((st.span.line, "stage", st))
        for pl in program.pipelines:
            decls.append((pl.span.line, "pipeline", pl))
        for fn in program.functions:
            decls.append((fn.span.line, "fn", fn))

        decls.sort(key=lambda item: item[0])

        for idx, (ln, kind, node) in enumerate(decls):
            out.extend(self._pop_comments_up_to(ln, 0))
            if kind == "alias":
                assert isinstance(node, TypeAliasDecl)
                out.append(f"type {node.name} = {self._type(node.target_type)}")
            elif kind == "extern":
                assert isinstance(node, ExternDecl)
                out.append(f'extern "{node.abi}" fn {node.name}({self._params(node.params)}) -> {self._type(node.return_type)}')
            elif kind == "record":
                assert isinstance(node, RecordDecl)
                tp = f"<{', '.join(node.type_params)}>" if node.type_params else ""
                if len(node.fields) <= 2:
                    flds = ", ".join(f"{f.name}: {self._type(f.type_name)}" for f in node.fields)
                    out.append(f"record {node.name}{tp} {{ {flds} }}")
                else:
                    out.append(f"record {node.name}{tp} {{")
                    for f in node.fields:
                        out.append(f"{self.indent}{f.name}: {self._type(f.type_name)},")
                    out.append("}")
            elif kind == "enum":
                assert isinstance(node, EnumDecl)
                tp = f"<{', '.join(node.type_params)}>" if node.type_params else ""
                out.append(f"enum {node.name}{tp} {{")
                for v in node.variants:
                    pay = f"({', '.join(self._type(t) for t in v.payload_types)})" if v.payload_types else ""
                    out.append(f"{self.indent}{v.name}{pay},")
                out.append("}")
            elif kind == "interface":
                assert isinstance(node, InterfaceDecl)
                out.append(f"interface {node.name} {{")
                for m in node.methods:
                    out.append(f"{self.indent}fn {m.name}({self._params(m.params)}) -> {self._type(m.return_type)}")
                out.append("}")
            elif kind == "impl":
                assert isinstance(node, ImplDecl)
                head = f"impl {node.interface_name} for {self._type(node.target_type)}" if node.interface_name else f"impl {self._type(node.target_type)}"
                out.append(f"{head} {{")
                for m in node.methods:
                    out.append(f"{self.indent}{self._fn_header(m)} {{")
                    out.extend(self._block(m.body, 2))
                    out.append(f"{self.indent}}}")
                out.append("}")
            elif kind == "stage":
                assert isinstance(node, StageDecl)
                eff = f" effects {{{', '.join(node.effects)}}}" if node.effects or node.effects_declared else ""
                out.append(f"stage {node.name}({self._params(node.params)}) capacity {node.capacity}{eff} {{")
                out.extend(self._block(node.body, 1))
                out.append("}")
            elif kind == "pipeline":
                assert isinstance(node, PipelineDecl)
                out.append(f"pipeline {node.name} {{")
                for src, dst, fb in node.edges:
                    pref = "feedback " if fb else ""
                    out.append(f"{self.indent}{pref}{src} -> {dst}")
                out.append("}")
            elif kind == "fn":
                assert isinstance(node, FunctionDecl)
                out.append(f"{self._fn_header(node)} {{")
                out.extend(self._block(node.body, 1))
                out.append("}")
            if ln in self.trailing:
                out[-1] = self._attach_trailing(ln, out[-1:])[0]
            if idx < len(decls) - 1:
                out.append("")

        for rem_ln in sorted(self.comments):
            for c in self.comments[rem_ln]:
                out.append(c)

        return "\n".join(out).rstrip() + "\n"


_BIN_PREC = {
    "||": 1,
    "&&": 2,
    "==": 3,
    "!=": 3,
    "<": 4,
    "<=": 4,
    ">": 4,
    ">=": 4,
    "|": 5,
    "^": 6,
    "&": 7,
    "<<": 8,
    ">>": 8,
    "+": 9,
    "-": 9,
    "*": 10,
    "/": 10,
    "%": 10,
}


def format_source(source: str, indent_width: int = 4) -> str:
    """Format LanFlow source text deterministically and validate syntax."""
    comments, trailing, has_block = _extract_line_comments(source)
    if has_block:
        raise LanFlowError("formatter preserves standalone and trailing // comments only; refusing to drop block /* ... */ comments")
    program = Parser(Lexer(source).tokenize()).parse()
    formatter = _AstFormatter(indent_width=indent_width, comments=comments, trailing=trailing)
    formatted = formatter.format_program(program)
    original_comments = Counter(c for group in (*comments.values(), *trailing.values()) for c in group)
    result_standalone, result_trailing, _ = _extract_line_comments(formatted)
    result_comments = Counter(c for group in (*result_standalone.values(), *result_trailing.values()) for c in group)
    if formatter.trailing or original_comments != result_comments:
        raise LanFlowError("formatter cannot preserve all // comments; refusing to rewrite source")
    return formatted


def format_file(path: str | Path, *, write: bool = False, indent_width: int = 4) -> tuple[str, bool]:
    """Format a LanFlow file on disk, optionally rewriting it in place."""
    p = Path(path)
    raw = p.read_bytes()
    encoding = "utf-8-sig" if raw.startswith(b"\xef\xbb\xbf") else "utf-8"
    original = raw.decode(encoding)
    normalized = original.replace("\r\n", "\n").replace("\r", "\n")
    formatted = format_source(normalized, indent_width=indent_width)
    if "\r\n" in original:
        formatted = formatted.replace("\n", "\r\n")
    elif "\r" in original:
        formatted = formatted.replace("\n", "\r")
    changed = formatted != original
    if write and changed:
        p.write_bytes(formatted.encode(encoding))
    return formatted, changed
