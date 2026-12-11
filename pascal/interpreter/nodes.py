class Node:
    pass


class Number(Node):
    def __init__(self, token):
        self.token = token


class Variable(Node):
    def __init__(self, token):
        self.token = token


class BinOp(Node):
    def __init__(self, left, op, right):
        self.left = left
        self.op = op
        self.right = right


class UnaryOp(Node):
    def __init__(self, op, operand):
        self.op = op
        self.operand = operand


class Assignment(Node):
    def __init__(self, variable, expr):
        self.variable = variable
        self.expr = expr


class Block(Node):
    def __init__(self, statements):
        self.statements = statements

class Print(Node):
    def __init__(self, expr):
        self.expr = expr
