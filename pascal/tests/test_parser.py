import pytest

from interpreter.errors import PascalError
from interpreter.nodes import Assignment, BinOp, Block, Number, UnaryOp, Variable
from interpreter.parser import Parser


def test_assignment_expression_tree():
    """Дерево сохраняет приоритеты, скобки и унарные знаки."""
    # Подготовка
    source = "BEGIN x := -2 + 3 * (+4 - y) END."

    # Действие
    tree = Parser().parse(source)

    # Проверка
    assignment = tree.statements[0]
    assert isinstance(tree, Block)
    assert isinstance(assignment, Assignment)
    assert assignment.variable.token.value == "x"
    expr = assignment.expr
    assert isinstance(expr, BinOp) and expr.op.value == "+"
    assert isinstance(expr.left, UnaryOp) and expr.left.op.value == "-"
    assert isinstance(expr.left.operand, Number) and expr.left.operand.token.value == "2"
    assert expr.right.op.value == "*"
    assert expr.right.right.op.value == "-"
    assert isinstance(expr.right.right.left, UnaryOp)
    assert isinstance(expr.right.right.right, Variable)


def test_operators_are_left_associative():
    """Повторные вычитания и деления группируются слева направо."""
    # Подготовка
    source = "BEGIN x := 10 - 2 - 3; y := 20 / 2 / 5 END."

    # Действие
    tree = Parser().parse(source)

    # Проверка
    for statement in tree.statements:
        assert isinstance(statement.expr.left, BinOp)
        assert isinstance(statement.expr.right, Number)


def test_nested_and_empty_statements():
    """Пустые операторы и вложенный пустой блок допустимы."""
    # Подготовка
    source = "BEGIN ; ; BEGIN END; x := 1; END."

    # Действие
    tree = Parser().parse(source)

    # Проверка
    assert len(tree.statements) == 2
    assert isinstance(tree.statements[0], Block)
    assert tree.statements[0].statements == []
    assert isinstance(tree.statements[1], Assignment)


@pytest.mark.parametrize(
    "source, position",
    [
        ("BEGIN END", (1, 10)),
        ("BEGIN", (1, 6)),
        ("", (1, 1)),
        ("BEGIN x := END.", (1, 12)),
        ("BEGIN x 1 END.", (1, 9)),
        ("BEGIN x := (1 END.", (1, 15)),
        ("BEGIN END. x", (1, 12)),
        ("BEGIN x := .5 END.", (1, 12)),
        ("BEGIN x := 5. END.", (1, 13)),
        ("BEGIN x := 1e3 END.", (1, 13)),
        ("BEGIN 1 END.", (1, 7)),
    ],
)
def test_syntax_errors(source, position):
    """Нарушения грамматики дают syntax-ошибку на токене или в конце файла."""
    # Подготовка
    parser = Parser()

    # Действие
    with pytest.raises(PascalError) as caught:
        parser.parse(source)

    # Проверка
    assert caught.value.category == "syntax"
    assert (caught.value.line, caught.value.column) == position


def test_missing_semicolon():
    """Отсутствующий разделитель указывает на начало следующего оператора."""
    # Подготовка
    source = "BEGIN\n  x := 1\n  y := 2\nEND."

    # Действие
    with pytest.raises(PascalError) as caught:
        Parser().parse(source)

    # Проверка
    assert str(caught.value) == "expected ';'"
    assert (caught.value.line, caught.value.column) == (3, 3)
