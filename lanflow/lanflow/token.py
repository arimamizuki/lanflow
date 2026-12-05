from dataclasses import dataclass
from enum import Enum, auto


class TokenKind(Enum):
    IDENT = auto()
    INT = auto()
    FLOAT = auto()
    STRING = auto()
    CHAR = auto()
    NEWLINE = auto()
    EOF = auto()

    FN = auto()
    LET = auto()
    CONST = auto()
    VAR = auto()
    MUT = auto()
    IF = auto()
    ELIF = auto()
    ELSE = auto()
    WHILE = auto()
    DO = auto()
    FOR = auto()
    IN = auto()
    RETURN = auto()
    TRUE = auto()
    FALSE = auto()
    SPAWN = auto()
    BREAK = auto()
    CONTINUE = auto()
    MODULE = auto()
    IMPORT = auto()
    PY_IMPORT = auto()
    AS = auto()
    RECORD = auto()
    ENUM = auto()
    INTERFACE = auto()
    IMPL = auto()
    MATCH = auto()
    DEFER = auto()
    CHANNEL = auto()
    SEND = auto()
    RECV = auto()
    SELECT = auto()
    CASE = auto()
    DEFAULT = auto()
    TRY = auto()
    CATCH = auto()
    UNSAFE = auto()
    ASYNC = auto()
    AWAIT = auto()
    EFFECTS = auto()
    STAGE = auto()
    PIPELINE = auto()
    CAPACITY = auto()
    POLICY = auto()
    BOUNDED = auto()
    DETERMINISTIC = auto()
    FEEDBACK = auto()
    PUB = auto()
    EXTERN = auto()
    TYPE = auto()
    WHERE = auto()
    TRAIT = auto()
    MOVE = auto()
    COMPTIME = auto()

    ARROW = auto()
    FAT_ARROW = auto()
    EQ = auto()
    NE = auto()
    LE = auto()
    GE = auto()
    AND = auto()
    OR = auto()
    SHL = auto()
    SHR = auto()
    BITOR = auto()
    XOR = auto()

    PLUS = auto()
    MINUS = auto()
    STAR = auto()
    SLASH = auto()
    PERCENT = auto()
    ASSIGN = auto()
    PLUS_ASSIGN = auto()
    MINUS_ASSIGN = auto()
    STAR_ASSIGN = auto()
    SLASH_ASSIGN = auto()
    PERCENT_ASSIGN = auto()
    LT = auto()
    GT = auto()
    BANG = auto()
    QUESTION = auto()
    AMP = auto()

    LPAREN = auto()
    RPAREN = auto()
    LBRACE = auto()
    RBRACE = auto()
    LBRACKET = auto()
    RBRACKET = auto()
    COMMA = auto()
    COLON = auto()
    SEMICOLON = auto()
    DOT = auto()
    RANGE = auto()


KEYWORDS = {
    "fn": TokenKind.FN,
    "let": TokenKind.LET,
    "const": TokenKind.CONST,
    "var": TokenKind.VAR,
    "mut": TokenKind.MUT,
    "if": TokenKind.IF,
    "elif": TokenKind.ELIF,
    "else": TokenKind.ELSE,
    "while": TokenKind.WHILE,
    "do": TokenKind.DO,
    "for": TokenKind.FOR,
    "in": TokenKind.IN,
    "return": TokenKind.RETURN,
    "true": TokenKind.TRUE,
    "false": TokenKind.FALSE,
    "spawn": TokenKind.SPAWN,
    "break": TokenKind.BREAK,
    "continue": TokenKind.CONTINUE,
    "module": TokenKind.MODULE,
    "import": TokenKind.IMPORT,
    "py_import": TokenKind.PY_IMPORT,
    "as": TokenKind.AS,
    "record": TokenKind.RECORD,
    "enum": TokenKind.ENUM,
    "interface": TokenKind.INTERFACE,
    "impl": TokenKind.IMPL,
    "match": TokenKind.MATCH,
    "defer": TokenKind.DEFER,
    "channel": TokenKind.CHANNEL,
    "send": TokenKind.SEND,
    "recv": TokenKind.RECV,
    "select": TokenKind.SELECT,
    "case": TokenKind.CASE,
    "default": TokenKind.DEFAULT,
    "try": TokenKind.TRY,
    "catch": TokenKind.CATCH,
    "unsafe": TokenKind.UNSAFE,
    "async": TokenKind.ASYNC,
    "await": TokenKind.AWAIT,
    "effects": TokenKind.EFFECTS,
    "stage": TokenKind.STAGE,
    "pipeline": TokenKind.PIPELINE,
    "capacity": TokenKind.CAPACITY,
    "policy": TokenKind.POLICY,
    "bounded": TokenKind.BOUNDED,
    "deterministic": TokenKind.DETERMINISTIC,
    "feedback": TokenKind.FEEDBACK,
    "pub": TokenKind.PUB,
    "extern": TokenKind.EXTERN,
    "type": TokenKind.TYPE,
    "where": TokenKind.WHERE,
    "trait": TokenKind.TRAIT,
    "move": TokenKind.MOVE,
    "comptime": TokenKind.COMPTIME,
}


@dataclass(frozen=True)
class Span:
    line: int
    column: int
    length: int = 1


@dataclass(frozen=True)
class Token:
    kind: TokenKind
    lexeme: str
    span: Span

    def display(self) -> str:
        return f"{self.kind.name}({self.lexeme!r}) at {self.span.line}:{self.span.column}"
