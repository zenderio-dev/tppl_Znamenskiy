from .errors import GlowError
from .token import Token, TokenType


KEYWORDS = {"leds", "set", "all", "color", "brightness", "on", "off", "wait", "repeat", "ms", "s"}
DIGITS = set("0123456789")
HEX_DIGITS = set("0123456789abcdefABCDEF")
SYMBOLS = {";": TokenType.SEMI, "{": TokenType.LBRACE,
           "}": TokenType.RBRACE, "%": TokenType.PERCENT}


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

    def skip(self):
        while self.peek():
            if self.peek().isspace():
                self.advance()
            elif self.peek() == "/" and self.peek(1) == "/":
                while self.peek() not in ("", "\n"):
                    self.advance()
            else:
                break

    def next(self):
        self.skip()
        start = self.pos
        line, column = self.line, self.column
        char = self.peek()
        if not char:
            return Token(TokenType.EOF, "", line, column)
        if char in DIGITS:
            while self.peek() in DIGITS:
                self.advance()
            kind = TokenType.INTEGER
        elif char.isalpha() or char == "_":
            while self.peek().isalnum() or self.peek() == "_":
                self.advance()
            word = self.text[start:self.pos]
            if word not in KEYWORDS:
                raise GlowError("lexical", line, column, f"unknown word {word!r}")
            kind = TokenType.KEYWORD
        elif char == "#":
            self.advance()
            while self.peek().isalnum() or self.peek() == "_":
                self.advance()
            digits = self.text[start + 1:self.pos]
            if len(digits) != 6 or any(c not in HEX_DIGITS for c in digits):
                raise GlowError("lexical", line, column, "expected color #RRGGBB")
            kind = TokenType.COLOR
        elif char in SYMBOLS:
            self.advance()
            kind = SYMBOLS[char]
        else:
            raise GlowError("lexical", line, column, f"unexpected character {char!r}")
        return Token(kind, self.text[start:self.pos], line, column)

    def tokenize(self):
        tokens = []
        while True:
            token = self.next()
            tokens.append(token)
            if token.type_ == TokenType.EOF:
                return tokens
