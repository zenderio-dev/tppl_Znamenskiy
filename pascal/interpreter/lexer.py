from .errors import PascalError
from .token import Token, TokenType


DIGITS = set("0123456789")
SYMBOLS = {
    "+": TokenType.OPERATOR,
    "-": TokenType.OPERATOR,
    "*": TokenType.OPERATOR,
    "/": TokenType.OPERATOR,
    "%": TokenType.OPERATOR,
    ";": TokenType.SEMI,
    "(": TokenType.LPAREN,
    ")": TokenType.RPAREN,
    ".": TokenType.DOT,
}


class Lexer:
    def __init__(self, text):
        self.text = text
        self.pos = 0
        self.line = 1
        self.column = 1

    def peek(self, offset=0):
        return self.text[self.pos + offset:self.pos + offset + 1]

    def advance(self):
        if self.peek() == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        self.pos += 1

    def number(self):
        while self.peek() in DIGITS:
            self.advance()
        if self.peek() == "." and self.peek(1) in DIGITS:
            self.advance()
            while self.peek() in DIGITS:
                self.advance()

    def next(self):
        while self.peek().isspace():
            self.advance()

        start = self.pos
        line, column = self.line, self.column
        char = self.peek()
        if not char:
            return Token(TokenType.EOF, "", line, column)

        if char.isalpha() or char == "_":
            while self.peek().isalnum() or self.peek() == "_":
                self.advance()
            word = self.text[start:self.pos]
            if word.upper() == "BEGIN":
                kind = TokenType.BEGIN
            elif word.upper() == "END":
                kind = TokenType.END
            elif word.upper() == "PRINT":
                kind = TokenType.PRINT
            else:
                kind = TokenType.ID
        elif char in DIGITS:
            self.number()

            if self.peek().isalpha() or self.peek() == "_":
                raise PascalError("lexical", line, column, "identifier cannot start with a digit")

            kind = TokenType.NUMBER
        elif char == ":" and self.peek(1) == "=":
            self.advance()
            self.advance()
            kind = TokenType.ASSIGN
        elif char in SYMBOLS:
            self.advance()
            kind = SYMBOLS[char]
        else:
            raise PascalError("lexical", line, column, f"unexpected character {char!r}")

        return Token(kind, self.text[start:self.pos], line, column)

    def tokenize(self):
        tokens = []
        while True:
            token = self.next()
            tokens.append(token)
            if token.type_ == TokenType.EOF:
                return tokens
