from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import BinaryIO

from .borrowck import Borrowck
from .errors import LanFlowError
from .formatter import _AstFormatter, format_source
from .lexer import Lexer
from .parser import Parser
from .typesys import TypeChecker

_KEYWORDS = [
    "fn", "let", "var", "mut", "if", "elif", "else", "while", "do", "for", "in",
    "return", "true", "false", "spawn", "break", "continue", "module", "import",
    "py_import", "as", "record", "enum", "interface", "impl", "match", "select",
    "case", "default", "async", "await", "effects", "stage", "pipeline", "capacity",
    "extern", "type", "where", "comptime", "defer",
]

_LSP_BUILTIN_DOCS = {
    "channel": "channel(capacity: Int32) -> Channel<T> — Create lock-free bounded MPMC channel.",
    "send": "send(ch: Channel<T>, value: T) -> Unit — Blocking send on bounded channel.",
    "recv": "recv(ch: Channel<T>) -> T — Blocking receive from channel.",
    "select": "select(ch_or_arr) -> Option<T> — Non-blocking fair poll across channel(s).",
    "close": "close(ch: Channel<T>) -> Unit — Close channel and wake waiting receivers.",
    "mutex": "mutex(init: T) -> Mutex<T> — Create reentrant guarded Mutex<T>.",
    "lock": "lock(m: Mutex<T>) -> Unit — Acquire mutex lock.",
    "unlock": "unlock(m: Mutex<T>) -> Unit — Release mutex lock.",
    "mutex_get": "mutex_get(m: Mutex<T>) -> T — Read Mutex value safely.",
    "mutex_set": "mutex_set(m: Mutex<T>, value: T) -> Unit — Update Mutex value safely.",
    "atomic": "atomic(init: T) -> Atomic<T> — Create atomic storage box.",
    "atomic_load": "atomic_load(a: Atomic<T>) -> T — Sequentially-consistent load.",
    "atomic_store": "atomic_store(a: Atomic<T>, value: T) -> Unit — Sequentially-consistent store.",
    "atomic_add": "atomic_add(a: Atomic<Int32>, delta: Int32) -> Int32 — Atomic fetch-and-add.",
    "cancel_token": "cancel_token() -> CancelToken — Create atomic cancellation token.",
    "cancel": "cancel(tok: CancelToken) -> Unit — Trigger token cancellation (<1ms propagation).",
    "is_cancelled": "is_cancelled(tok: CancelToken) -> Bool — Check whether token was cancelled.",
    "print": "print(value: Any) -> Unit — Print value to stdout.",
    "len": "len(arr_or_text) -> Int32 — Length of Array or Text.",
    "some": "some(value: T) -> Option<T> — Wrap value into Option<T>.",
    "none": "none() -> Option<T> — Empty Option<T>.",
    "unwrap": "unwrap(opt_or_res) -> T — Extract Option/Result value or trap.",
}


@dataclass
class _DocState:
    uri: str
    text: str
    version: int = 0
    program: object | None = None
    diagnostics: list[dict] = field(default_factory=list)
    symbols: list[dict] = field(default_factory=list)
    definitions: dict[str, tuple[int, int]] = field(default_factory=dict)
    hover_docs: dict[str, str] = field(default_factory=dict)


def _units(s: str) -> int:
    return len(s.encode("utf-16-le", "surrogatepass")) // 2


def _lines(text: str) -> list[str]:
    # Keep the final empty line. Other Unicode separators can be string data.
    return re.split(r"\r\n|\r|\n", text)


def _ident_at(text: str, line_zero: int, char_zero: int) -> str | None:
    lines = _lines(text)
    if line_zero < 0 or line_zero >= len(lines):
        return None
    line_s = lines[line_zero]
    if not line_s.isascii():
        try:
            prefix = line_s.encode("utf-16-le")[:2*char_zero]
            if len(prefix) != 2*char_zero:
                return None
            char_zero = len(prefix.decode("utf-16-le"))
        except UnicodeError:
            return None
    if char_zero < 0 or char_zero > len(line_s):
        return None
    pos = min(char_zero, max(0, len(line_s) - 1))
    if not line_s or not (line_s[pos].isalnum() or line_s[pos] == "_"):
        if char_zero > 0 and (line_s[char_zero - 1].isalnum() or line_s[char_zero - 1] == "_"):
            pos = char_zero - 1
        else:
            return None
    start = pos
    while start > 0 and (line_s[start - 1].isalnum() or line_s[start - 1] == "_"):
        start -= 1
    end = pos + 1
    while end < len(line_s) and (line_s[end].isalnum() or line_s[end] == "_"):
        end += 1
    return line_s[start:end]


class LspServer:
    """In-process and stdio JSON-RPC 2.0 Language Server for LanFlow."""

    def __init__(self):
        self.docs: dict[str, _DocState] = {}
        self.shutdown_requested = False

    @staticmethod
    def _analyze_document(uri: str, text: str, version: int = 0) -> _DocState:
        state = _DocState(uri=uri, text=text, version=version)
        lines = _lines(text)

        def diagnostic_range(span):
            ln = min(len(lines)-1,max(0,span.line-1)) if span else 0
            start = max(0,span.column-1) if span else 0
            stop = start + (max(1,span.length) if span else 1)
            return {"start":{"line":ln,"character":_units(lines[ln][:start])},
                    "end":{"line":ln,"character":_units(lines[ln][:stop])}}

        try:
            tokens = Lexer(text).tokenize()
            prog = Parser(tokens).parse()
            # Declaration spans point at the keyword. Use the identifier token
            # so that hovering and jumping select the same source characters.
            names = {(t.span.line,t.span.column):u for t,u in zip(tokens,tokens[1:])
                     if t.lexeme in ("fn","record","enum")}
            def name_position(node):
                span = node.span
                token = names.get((span.line,span.column))
                if token and token.lexeme == node.name:
                    span = token.span
                ln = max(0,span.line-1)
                return ln,_units(lines[ln][:max(0,span.column-1)])
            state.program = prog
            for fn in prog.functions:
                ln, col = name_position(fn)
                params_s = ", ".join(f"{p.name}: {_AstFormatter._type(p.type_name)}" for p in fn.params)
                sig = f"fn {fn.name}({params_s}) -> {_AstFormatter._type(fn.return_type)}"
                state.definitions[fn.name] = (ln, col)
                state.hover_docs[fn.name] = f"```lanflow\n{sig}\n```"
                state.symbols.append({
                    "name": fn.name,
                    "kind": 12,
                    "range": {"start": {"line": ln, "character": col}, "end": {"line": ln, "character": col + _units(fn.name)}},
                    "selectionRange": {"start": {"line": ln, "character": col}, "end": {"line": ln, "character": col + _units(fn.name)}},
                })
            for rec in prog.records:
                ln, col = name_position(rec)
                flds = ", ".join(f"{f.name}: {_AstFormatter._type(f.type_name)}" for f in rec.fields)
                state.definitions[rec.name] = (ln, col)
                state.hover_docs[rec.name] = f"```lanflow\nrecord {rec.name} {{ {flds} }}\n```"
                state.symbols.append({
                    "name": rec.name,
                    "kind": 23,
                    "range": {"start": {"line": ln, "character": col}, "end": {"line": ln, "character": col + _units(rec.name)}},
                    "selectionRange": {"start": {"line": ln, "character": col}, "end": {"line": ln, "character": col + _units(rec.name)}},
                })
            for en in prog.enums:
                ln, col = name_position(en)
                vars_s = ", ".join(v.name for v in en.variants)
                state.definitions[en.name] = (ln, col)
                state.hover_docs[en.name] = f"```lanflow\nenum {en.name} {{ {vars_s} }}\n```"
                state.symbols.append({
                    "name": en.name,
                    "kind": 10,
                    "range": {"start": {"line": ln, "character": col}, "end": {"line": ln, "character": col + _units(en.name)}},
                    "selectionRange": {"start": {"line": ln, "character": col}, "end": {"line": ln, "character": col + _units(en.name)}},
                })
            TypeChecker(prog).check()
            facts = Borrowck().check(prog)
            for v in facts.violations:
                state.diagnostics.append({
                    "range": diagnostic_range(v.span),
                    "severity": 1,
                    "source": "lanflow",
                    "message": str(v),
                })
        except LanFlowError as err:
            state.diagnostics.append({
                "range": diagnostic_range(err.span),
                "severity": 1,
                "source": "lanflow",
                "message": str(err),
            })
        return state

    def handle_message(self, msg: dict) -> list[dict]:
        """Process one JSON-RPC message and return response/notification payloads."""
        method = msg.get("method")
        msg_id = msg.get("id")
        params = msg.get("params") or {}
        out: list[dict] = []

        if method == "initialize":
            out.append({
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "capabilities": {
                        "positionEncoding": "utf-16",
                        "textDocumentSync": 1,
                        "completionProvider": {"triggerCharacters": [".", ":"]},
                        "hoverProvider": True,
                        "definitionProvider": True,
                        "documentSymbolProvider": True,
                        "documentFormattingProvider": True,
                    },
                    "serverInfo": {"name": "lanflow-lsp", "version": "0.7.2"},
                },
            })
            return out

        if method in {"initialized", "exit"}:
            return out

        if method == "shutdown":
            self.shutdown_requested = True
            out.append({"jsonrpc": "2.0", "id": msg_id, "result": None})
            return out

        if method == "textDocument/didOpen":
            doc = params.get("textDocument", {})
            uri = doc["uri"]
            st = self._analyze_document(uri, doc.get("text", ""), doc.get("version", 0))
            self.docs[uri] = st
            out.append({
                "jsonrpc": "2.0",
                "method": "textDocument/publishDiagnostics",
                "params": {"uri": uri, "version": st.version, "diagnostics": st.diagnostics},
            })
            return out

        if method == "textDocument/didChange":
            doc = params.get("textDocument", {})
            uri = doc["uri"]
            changes = params.get("contentChanges", [])
            previous = self.docs.get(uri)
            if previous and "version" in doc and doc["version"] <= previous.version:
                return out
            if changes and "range" in changes[-1]:
                # Only full-document synchronization is advertised.
                return out
            new_text = changes[-1]["text"] if changes else self.docs.get(uri, _DocState(uri, "")).text
            st = self._analyze_document(uri, new_text, doc.get("version", 0))
            self.docs[uri] = st
            out.append({
                "jsonrpc": "2.0",
                "method": "textDocument/publishDiagnostics",
                "params": {"uri": uri, "version": st.version, "diagnostics": st.diagnostics},
            })
            return out

        if method == "textDocument/didClose":
            uri = params.get("textDocument", {}).get("uri")
            if uri:
                self.docs.pop(uri, None)
                out.append({"jsonrpc":"2.0","method":"textDocument/publishDiagnostics",
                            "params":{"uri":uri,"diagnostics":[]}})
            return out

        if method == "textDocument/documentSymbol":
            uri = params.get("textDocument", {}).get("uri", "")
            st = self.docs.get(uri)
            out.append({"jsonrpc": "2.0", "id": msg_id, "result": st.symbols if st else []})
            return out

        if method == "textDocument/hover":
            uri = params.get("textDocument", {}).get("uri", "")
            pos = params.get("position", {})
            st = self.docs.get(uri)
            ident = _ident_at(st.text, pos.get("line", 0), pos.get("character", 0)) if st else None
            doc_str = None
            if st and ident:
                if ident in st.hover_docs:
                    doc_str = st.hover_docs[ident]
                elif ident in _LSP_BUILTIN_DOCS:
                    doc_str = f"```lanflow\n{_LSP_BUILTIN_DOCS[ident]}\n```"
            res = {"contents": {"kind": "markdown", "value": doc_str}} if doc_str else None
            out.append({"jsonrpc": "2.0", "id": msg_id, "result": res})
            return out

        if method == "textDocument/definition":
            uri = params.get("textDocument", {}).get("uri", "")
            pos = params.get("position", {})
            st = self.docs.get(uri)
            ident = _ident_at(st.text, pos.get("line", 0), pos.get("character", 0)) if st else None
            res = None
            if st and ident and ident in st.definitions:
                ln, col = st.definitions[ident]
                res = {
                    "uri": uri,
                    "range": {"start": {"line": ln, "character": col}, "end": {"line": ln, "character": col + _units(ident)}},
                }
            out.append({"jsonrpc": "2.0", "id": msg_id, "result": res})
            return out

        if method == "textDocument/completion":
            uri = params.get("textDocument", {}).get("uri", "")
            st = self.docs.get(uri)
            items: list[dict] = []
            seen: set[str] = set()
            if st:
                for sym in st.symbols:
                    if sym["name"] not in seen:
                        seen.add(sym["name"])
                        items.append({"label": sym["name"], "kind": 3 if sym["kind"] == 12 else 22})
                for tok_m in re.findall(r"\b(?:let|var)\s+([A-Za-z_][A-Za-z0-9_]*)", st.text):
                    if tok_m not in seen:
                        seen.add(tok_m)
                        items.append({"label": tok_m, "kind": 6})
            for bname, detail in _LSP_BUILTIN_DOCS.items():
                if bname not in seen:
                    seen.add(bname)
                    items.append({"label": bname, "kind": 3, "detail": detail})
            for kw in _KEYWORDS:
                if kw not in seen:
                    seen.add(kw)
                    items.append({"label": kw, "kind": 14})
            out.append({"jsonrpc": "2.0", "id": msg_id, "result": items})
            return out

        if method == "textDocument/formatting":
            uri = params.get("textDocument", {}).get("uri", "")
            st = self.docs.get(uri)
            edits: list[dict] = []
            if st:
                try:
                    options = params.get("options") or {}
                    width = options.get("tabSize",4)
                    if not isinstance(width,int) or not 1 <= width <= 32:
                        width = 4
                    lines = _lines(st.text)
                    formatted = format_source("\n".join(lines),indent_width=width)
                    if "\r\n" in st.text:
                        formatted = formatted.replace("\n","\r\n")
                    end_line = len(lines)-1
                    end_char = _units(lines[-1])
                    edits.append({
                        "range": {"start": {"line": 0, "character": 0}, "end": {"line": end_line, "character": end_char}},
                        "newText": formatted,
                    })
                except LanFlowError:
                    edits = []
            out.append({"jsonrpc": "2.0", "id": msg_id, "result": edits})
            return out

        if msg_id is not None:
            out.append({"jsonrpc": "2.0", "id": msg_id, "result": None})
        return out

    def serve_streams(self, inp: BinaryIO, outp: BinaryIO) -> None:
        """Read LSP Content-Length framed messages from ``inp`` until EOF/exit."""
        while True:
            headers: dict[str, str] = {}
            while True:
                raw_line = inp.readline()
                if not raw_line:
                    return
                line_s = raw_line.decode("ascii", errors="replace").strip()
                if not line_s:
                    break
                if ":" in line_s:
                    k, v = line_s.split(":", 1)
                    headers[k.strip().lower()] = v.strip()
            clen = int(headers.get("content-length", "0"))
            if clen <= 0:
                continue
            payload = inp.read(clen)
            if not payload:
                return
            msg = json.loads(payload.decode("utf-8"))
            responses = self.handle_message(msg)
            for resp in responses:
                body = json.dumps(resp, ensure_ascii=False).encode("utf-8")
                frame = f"Content-Length: {len(body)}\r\n\r\n".encode("ascii") + body
                outp.write(frame)
                outp.flush()
            if msg.get("method") == "exit":
                return
