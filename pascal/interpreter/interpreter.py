from .errors import PascalError
from .parser import Parser


class NodeVisitor:
    def visit(self, node):
        method = getattr(self, f"visit_{type(node).__name__.lower()}")
        return method(node)


class Interpreter(NodeVisitor):
    def __init__(self):
        self.parser = Parser()
        self.scopes = []

    def visit_print(self, node):
        print(self.visit(node.expr))

    def visit_number(self, node):
        value = node.token.value
        if "." in value:
            return float(value)
        return int(value)

    def visit_variable(self, node):
        name = node.token.value
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        token = node.token
        raise PascalError("runtime", token.line, token.column, f"undefined variable {name!r}")

    def visit_unaryop(self, node):
        value = self.visit(node.operand)
        if node.op.value == "-":
            return -value
        return +value

    def visit_binop(self, node):
        left = self.visit(node.left)
        right = self.visit(node.right)
        if node.op.value == "+":
            return left + right
        if node.op.value == "-":
            return left - right
        if node.op.value == "*":
            return left * right
        if node.op.value == "%":
            if right ==0:
                token = node.op
                raise PascalError("runtime", token.line, token.column, "division by zero")
            return left % right
        if right == 0:
            token = node.op
            raise PascalError("runtime", token.line, token.column, "division by zero")
        return left / right

    def visit_assignment(self, node):
        name = node.variable.token.value
        value = self.visit(node.expr)
        for scope in reversed(self.scopes):
            if name in scope:
                scope[name] = value
                return
        self.scopes[-1][name] = value

    def visit_block(self, node):
        scope = {}
        self.scopes.append(scope)
        try:
            for statement in node.statements:
                self.visit(statement)
        finally:
            self.scopes.pop()
        return scope

    def eval(self, code):
        tree = self.parser.parse(code)
        return self.visit(tree)
