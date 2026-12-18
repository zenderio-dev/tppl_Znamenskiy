from .errors import GlowError
from .lexer import Lexer
from .nodes import Program, Repeat, SetBrightness, SetColor, Turn, Wait
from .token import TokenType


class Parser:
    def error(self, message):
        raise GlowError("syntax", self.current.line, self.current.column, message)

    def check_token(self, kind, value=None):
        token = self.current
        if token.type_ != kind or (value is not None and token.value != value):
            self.error(f"expected {value!r}" if value is not None else f"expected {kind.name}")
        if kind != TokenType.EOF:
            self.pos += 1
            self.current = self.tokens[self.pos]
        return token

    def keyword(self, value):
        return self.check_token(TokenType.KEYWORD, value)

    def target(self):
        if self.current.value == "all":
            return self.keyword("all")
        return self.check_token(TokenType.INTEGER)

    def statement(self):
        command = self.current.value
        if command == "set":
            self.keyword("set")
            target = self.target()
            if self.current.value == "color":
                self.keyword("color")
                result = SetColor(target, self.check_token(TokenType.COLOR))
            elif self.current.value == "brightness":
                self.keyword("brightness")
                result = SetBrightness(target, self.check_token(TokenType.INTEGER))
                self.check_token(TokenType.PERCENT)
            else:
                self.error("expected 'color' or 'brightness'")
        elif command in ("on", "off"):
            self.keyword(command)
            result = Turn(self.target(), command == "on")
        elif command == "wait":
            self.keyword("wait")
            duration = self.check_token(TokenType.INTEGER)
            if self.current.value not in ("ms", "s"):
                self.error("expected 'ms' or 's'")
            result = Wait(duration, self.keyword(self.current.value))
        elif command == "repeat":
            self.keyword("repeat")
            count = self.check_token(TokenType.INTEGER)
            self.check_token(TokenType.LBRACE)
            statements = []
            while self.current.type_ not in (TokenType.RBRACE, TokenType.EOF):
                statements.append(self.statement())
            self.check_token(TokenType.RBRACE)
            return Repeat(count, statements)
        else:
            self.error("expected command")
        self.check_token(TokenType.SEMI)
        return result

    def parse(self, code):
        self.tokens = Lexer(code).tokenize()
        self.pos = 0
        self.current = self.tokens[0]
        self.keyword("leds")
        count = self.check_token(TokenType.INTEGER)
        self.check_token(TokenType.SEMI)
        statements = []
        while self.current.type_ != TokenType.EOF:
            statements.append(self.statement())
        self.check_token(TokenType.EOF)
        return Program(count, statements)
