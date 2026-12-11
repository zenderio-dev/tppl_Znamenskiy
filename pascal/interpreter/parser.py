from .errors import PascalError
from .lexer import Lexer
from .nodes import Assignment, BinOp, Block, Number, UnaryOp, Variable, Print
from .token import TokenType


class Parser:
    def error(self, message):
        token = self.current
        raise PascalError("syntax", token.line, token.column, message)

    def check_token(self, kind):
        token = self.current
        if token.type_ != kind:
            self.error(f"expected {kind.name}")
        if kind != TokenType.EOF:
            self.pos += 1
            self.current = self.tokens[self.pos]
        return token

    def factor(self):
        token = self.current
        if token.type_ == TokenType.OPERATOR and token.value in ("+", "-"):
            self.check_token(TokenType.OPERATOR)
            return UnaryOp(token, self.factor())
        if token.type_ == TokenType.NUMBER:
            self.check_token(TokenType.NUMBER)
            return Number(token)
        if token.type_ == TokenType.LPAREN:
            self.check_token(TokenType.LPAREN)
            result = self.expr()
            self.check_token(TokenType.RPAREN)
            return result
        if token.type_ == TokenType.ID:
            return self.variable()
        self.error("expected number, variable or '('")

    def term(self):
        result = self.factor()
        while self.current.type_ == TokenType.OPERATOR and self.current.value in ("*", "/", "%"):
            token = self.check_token(TokenType.OPERATOR)
            result = BinOp(result, token, self.factor())
        return result

    def expr(self):
        result = self.term()
        while self.current.type_ == TokenType.OPERATOR and self.current.value in ("+", "-"):
            token = self.check_token(TokenType.OPERATOR)
            result = BinOp(result, token, self.term())
        return result

    def variable(self):
        return Variable(self.check_token(TokenType.ID))

    def assignment(self):
        variable = self.variable()
        self.check_token(TokenType.ASSIGN)
        return Assignment(variable, self.expr())

    def print_statement(self):
        self.check_token(TokenType.PRINT)
        return Print(self.expr())


    def statement(self):
        if self.current.type_ == TokenType.BEGIN:
            return self.complex_statement()
        if self.current.type_ == TokenType.ID:
            return self.assignment()
        if self.current.type_ == TokenType.PRINT:
            return self.print_statement()
        if self.current.type_ not in (TokenType.SEMI, TokenType.END):
            self.error("expected statement or END")
        # Пустому оператору отдельный узел не нужен.
        return None

    def statement_list(self):
        statements = []
        statement = self.statement()
        if statement is not None:
            statements.append(statement)
        while self.current.type_ == TokenType.SEMI:
            self.check_token(TokenType.SEMI)
            statement = self.statement()
            if statement is not None:
                statements.append(statement)
        if self.current.type_ in (TokenType.ID, TokenType.BEGIN, TokenType.PRINT):
            self.error("expected ';'")
        return statements

    def complex_statement(self):
        self.check_token(TokenType.BEGIN)
        statements = self.statement_list()
        self.check_token(TokenType.END)
        return Block(statements)

    def parse(self, code):
        self.tokens = Lexer(code).tokenize()
        self.pos = 0
        self.current = self.tokens[0]
        result = self.complex_statement()
        self.check_token(TokenType.DOT)
        self.check_token(TokenType.EOF)
        return result
