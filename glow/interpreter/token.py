from enum import Enum, auto


class TokenType(Enum):
    KEYWORD = auto()
    INTEGER = auto()
    COLOR = auto()
    SEMI = auto()
    LBRACE = auto()
    RBRACE = auto()
    PERCENT = auto()
    EOF = auto()


class Token:
    def __init__(self, type_, value, line, column):
        self.type_ = type_
        self.value = value
        self.line = line
        self.column = column
