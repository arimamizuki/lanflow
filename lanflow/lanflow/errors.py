from dataclasses import dataclass

from .token import Span


@dataclass
class LanFlowError(Exception):
    message: str
    span: Span | None = None
    code: str | None = None
    category: str | None = None
    hint: str | None = None
    file: str | None = None

    def __str__(self) -> str:
        if self.span is None:
            return self.message
        return f"{self.span.line}:{self.span.column}: {self.message}"


_DIAGNOSTICS = {
    "LF-E001": ("syntax", "Check the token and surrounding delimiters."),
    "LF-E101": ("type", "Check names, argument counts and types against the declaration."),
    "LF-E102": ("exhaustiveness", "Remove duplicate or unreachable match arms."),
    "LF-E103": ("mutability", "Use a var binding or a mutable reference for writes."),
    "LF-E201": ("effect", "Declare the effect or isolate the operation."),
    "LF-E202": ("comptime", "Use a terminating pure expression or evaluate it at runtime."),
    "LF-E301": ("borrow", "End the active borrow before conflicting access."),
    "LF-E302": ("escape", "Return an owned value or borrow from a parameter."),
    "LF-E303": ("ownership", "Use the value before transferring ownership or send a copy."),
    "LF-E401": ("concurrency", "Share state through a Channel, Mutex or Atomic."),
    "LF-E402": ("pipeline", "Check channel types, positive capacities and explicit feedback edges."),
}


def enrich_error(err: LanFlowError) -> LanFlowError:
    message = err.message
    hint = None
    if message.startswith("effect "):
        code = "LF-E201"
        hint = f"Declare effects {{{message.split()[1]}}} or isolate the side effect."
    elif message.startswith("comptime"):
        code = "LF-E202"
    elif message.startswith(("non-exhaustive match", "duplicate or unreachable match")):
        code = "LF-E102"
        if "missing: " in message:
            hint = "Add match arms for " + message.partition("missing: ")[2] + "."
    elif "immutable" in message and message.startswith("cannot"):
        code = "LF-E103"
    elif "borrowed binding" in message:
        code = "LF-E301"
    elif message.startswith("cannot return reference"):
        code = "LF-E302"
    elif "moved binding" in message:
        code = "LF-E303"
    elif message.startswith("spawn cannot capture"):
        code = "LF-E401"
    elif message.startswith(("pipeline ", "stage ")):
        code = "LF-E402"
    else:
        code = "LF-E101"
    err.code = err.code or code
    category, default = _DIAGNOSTICS.get(err.code, _DIAGNOSTICS["LF-E101"])
    err.category = err.category or category
    err.hint = err.hint or hint or default
    return err


def diagnostic_to_dict(err: LanFlowError, source: str | None = None, filename: str | None = None) -> dict:
    enrich_error(err)
    span = err.span
    lines = source.splitlines() if source else []
    snippet = lines[span.line - 1] if span and 0 < span.line <= len(lines) else None
    return {
        "code": err.code, "category": err.category, "severity": "error",
        "file": filename or err.file or "<input>", "line": span.line if span else None,
        "column": span.column if span else None, "length": max(1, span.length) if span else None,
        "message": err.message, "snippet": snippet, "hint": err.hint,
    }


def render_diagnostic(data: dict) -> str:
    location = data["file"]
    if data["line"] is not None:
        location += f":{data['line']}:{data['column']}"
    lines = [f"error: [{data['code']}] {data['message']}", f" --> {location}"]
    if data["snippet"] is not None:
        prefix = str(data["line"])
        indent = len(data["snippet"][:data["column"] - 1].expandtabs(4))
        lines.extend([f"{prefix} | {data['snippet'].expandtabs(4)}",
                      f"{' ' * len(prefix)} | {' ' * indent}{'^' * data['length']}"])
    lines.append(f" = hint: {data['hint']}")
    return "\n".join(lines)


def format_diagnostic_text(err: LanFlowError, source: str | None = None, filename: str | None = None) -> str:
    return render_diagnostic(diagnostic_to_dict(err, source, filename))
