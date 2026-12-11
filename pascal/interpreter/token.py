from enum import Enum, auto


class TokenType(Enum):
    BEGIN = auto()
    END = auto()
    ID = auto()
    NUMBER = auto()
    OPERATOR = auto()
    ASSIGN = auto()
    SEMI = auto()
    LPAREN = auto()
    RPAREN = auto()
    DOT = auto()
    EOF = auto()
    MOD = auto()
    PRINT = auto()



class Token:
    def __init__(self, type_: TokenType, value: str, line: int, column: int):
        self.type_ = type_
        self.value = value
        self.line = line
        self.column = column
