from dataclasses import dataclass

from .token import Span


@dataclass
class LanFlowError(Exception):
    message: str
    span: Span | None = None

    def __str__(self) -> str:
        if self.span is None:
            return self.message
        return f"{self.span.line}:{self.span.column}: {self.message}"
