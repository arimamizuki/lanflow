from .errors import LanFlowError
from .token import KEYWORDS, Span, Token, TokenKind


class Lexer:
    _single = {
        "+": TokenKind.PLUS,
        "-": TokenKind.MINUS,
        "*": TokenKind.STAR,
        "/": TokenKind.SLASH,
        "%": TokenKind.PERCENT,
        "=": TokenKind.ASSIGN,
        "<": TokenKind.LT,
        ">": TokenKind.GT,
        "!": TokenKind.BANG,
        "?": TokenKind.QUESTION,
        "&": TokenKind.AMP,
        "|": TokenKind.BITOR,
        "^": TokenKind.XOR,
        "(": TokenKind.LPAREN,
        ")": TokenKind.RPAREN,
        "{": TokenKind.LBRACE,
        "}": TokenKind.RBRACE,
        "[": TokenKind.LBRACKET,
        "]": TokenKind.RBRACKET,
        ",": TokenKind.COMMA,
        ":": TokenKind.COLON,
        ";": TokenKind.SEMICOLON,
        ".": TokenKind.DOT,
    }

    _double = {
        "->": TokenKind.ARROW,
        "=>": TokenKind.FAT_ARROW,
        "==": TokenKind.EQ,
        "!=": TokenKind.NE,
        "<=": TokenKind.LE,
        ">=": TokenKind.GE,
        "&&": TokenKind.AND,
        "||": TokenKind.OR,
        "<<": TokenKind.SHL,
        ">>": TokenKind.SHR,
        "+=": TokenKind.PLUS_ASSIGN,
        "-=": TokenKind.MINUS_ASSIGN,
        "*=": TokenKind.STAR_ASSIGN,
        "/=": TokenKind.SLASH_ASSIGN,
        "%=": TokenKind.PERCENT_ASSIGN,
        "..": TokenKind.RANGE,
    }

    def __init__(self, source: str):
        self.source = source
        self.index = 0
        self.line = 1
        self.column = 1

    def tokenize(self) -> list[Token]:
        tokens: list[Token] = []
        while self.index < len(self.source):
            char = self.source[self.index]
            if char in " \t\r":
                self._advance()
                continue
            if char == "\n":
                tokens.append(self._token(TokenKind.NEWLINE, "\n"))
                self.index += 1
                self.line += 1
                self.column = 1
                continue
            if self.source.startswith("//", self.index):
                self._skip_line_comment()
                continue
            if self.source.startswith("/*", self.index):
                self._skip_block_comment()
                continue
            if char.isalpha() or char == "_":
                tokens.append(self._identifier())
                continue
            if char.isdigit():
                tokens.append(self._number())
                continue
            if char == '"':
                tokens.append(self._string())
                continue
            if char == "'":
                tokens.append(self._char())
                continue
            pair = self.source[self.index:self.index + 2]
            if pair in self._double:
                tokens.append(self._token(self._double[pair], pair, 2))
                self._advance(2)
                continue
            if char in self._single:
                tokens.append(self._token(self._single[char], char))
                self._advance()
                continue
            raise LanFlowError(f"unexpected character {char!r}", Span(self.line, self.column))
        tokens.append(Token(TokenKind.EOF, "", Span(self.line, self.column)))
        return tokens

    def _token(self, kind: TokenKind, lexeme: str, length: int = 1) -> Token:
        return Token(kind, lexeme, Span(self.line, self.column, length))

    def _advance(self, count: int = 1) -> None:
        for _ in range(count):
            self.index += 1
            self.column += 1

    def _identifier(self) -> Token:
        start_line, start_col, start = self.line, self.column, self.index
        while self.index < len(self.source):
            char = self.source[self.index]
            if not (char.isalnum() or char == "_"):
                break
            self._advance()
        lexeme = self.source[start:self.index]
        return Token(KEYWORDS.get(lexeme, TokenKind.IDENT), lexeme, Span(start_line, start_col, len(lexeme)))

    def _number(self) -> Token:
        start_line, start_col, start = self.line, self.column, self.index
        if self.source.startswith(("0x", "0X"), self.index):
            self._advance(2)
            while self.index < len(self.source) and self.source[self.index] in "0123456789abcdefABCDEF":
                self._advance()
            kind = TokenKind.INT
        else:
            while self.index < len(self.source) and self.source[self.index].isdigit():
                self._advance()
            kind = TokenKind.INT
            if (self.index < len(self.source) and self.source[self.index] == "."
                    and self.index + 1 < len(self.source)
                    and self.source[self.index + 1].isdigit()):
                kind = TokenKind.FLOAT
                self._advance()
                while self.index < len(self.source) and self.source[self.index].isdigit():
                    self._advance()
            if self.index < len(self.source) and self.source[self.index] in "eE":
                kind = TokenKind.FLOAT
                self._advance()
                if self.index < len(self.source) and self.source[self.index] in "+-":
                    self._advance()
                exponent_start = self.index
                while self.index < len(self.source) and self.source[self.index].isdigit():
                    self._advance()
                if exponent_start == self.index:
                    raise LanFlowError("missing exponent digits", Span(start_line, start_col))
        lexeme = self.source[start:self.index]
        return Token(kind, lexeme, Span(start_line, start_col, len(lexeme)))

    def _char(self) -> Token:
        start_line, start_col = self.line, self.column
        self._advance()
        if self.index >= len(self.source) or self.source[self.index] == "\n":
            raise LanFlowError("unterminated character literal", Span(start_line, start_col))
        escapes = {"n": "\n", "t": "\t", "r": "\r", "'": "'", "\\": "\\", '"': '"'}
        if self.source[self.index] == "\\":
            self._advance()
            if self.index >= len(self.source):
                raise LanFlowError("unterminated character literal", Span(start_line, start_col))
            value = escapes.get(self.source[self.index], self.source[self.index])
            self._advance()
        else:
            value = self.source[self.index]
            self._advance()
        if len(value) != 1:
            raise LanFlowError("character literal must contain one character", Span(start_line, start_col))
        if self.index >= len(self.source) or self.source[self.index] != "'":
            raise LanFlowError("unterminated character literal", Span(start_line, start_col))
        self._advance()
        return Token(TokenKind.CHAR, value, Span(start_line, start_col))

    def _string(self) -> Token:
        start_line, start_col = self.line, self.column
        self._advance()
        value: list[str] = []
        escapes = {"n": "\n", "t": "\t", "r": "\r", '"': '"', "\\": "\\"}
        while self.index < len(self.source):
            char = self.source[self.index]
            if char == '"':
                self._advance()
                return Token(TokenKind.STRING, "".join(value), Span(start_line, start_col))
            if char == "\n":
                raise LanFlowError("newline in string literal", Span(self.line, self.column))
            if char == "\\":
                self._advance()
                if self.index >= len(self.source):
                    break
                escaped = self.source[self.index]
                value.append(escapes.get(escaped, escaped))
                self._advance()
                continue
            value.append(char)
            self._advance()
        raise LanFlowError("unterminated string literal", Span(start_line, start_col))

    def _skip_line_comment(self) -> None:
        while self.index < len(self.source) and self.source[self.index] != "\n":
            self._advance()

    def _skip_block_comment(self) -> None:
        start = Span(self.line, self.column)
        self._advance(2)
        while self.index < len(self.source):
            if self.source.startswith("*/", self.index):
                self._advance(2)
                return
            if self.source[self.index] == "\n":
                self._advance()
                self.line += 1
                self.column = 1
            else:
                self._advance()
        raise LanFlowError("unterminated block comment", start)
