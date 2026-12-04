import pytest

from interpreter.errors import PascalError
from interpreter.lexer import Lexer
from interpreter.token import TokenType


def test_keywords_names_and_positions():
    """Распознаёт ключевые слова без регистра и сохраняет имена и позиции."""
    # Подготовка
    source = "bEgIn\n\tvalue_2 := X; end."

    # Действие
    tokens = Lexer(source).tokenize()

    # Проверка
    assert [t.type_ for t in tokens] == [
        TokenType.BEGIN, TokenType.ID, TokenType.ASSIGN, TokenType.ID,
        TokenType.SEMI, TokenType.END, TokenType.DOT, TokenType.EOF,
    ]
    assert [t.value for t in tokens] == ["bEgIn", "value_2", ":=", "X", ";", "end", ".", ""]
    assert [(t.line, t.column) for t in tokens] == [
        (1, 1), (2, 2), (2, 10), (2, 13), (2, 14), (2, 16), (2, 19), (2, 20),
    ]


def test_numbers_and_dots():
    """Точка входит в число только между цифрами, знак остаётся оператором."""
    # Подготовка
    source = "12 0.5 12.75 .5 5. -2 1e3"

    # Действие
    tokens = Lexer(source).tokenize()

    # Проверка
    assert [(t.type_.name, t.value) for t in tokens] == [
        ("NUMBER", "12"), ("NUMBER", "0.5"), ("NUMBER", "12.75"),
        ("DOT", "."), ("NUMBER", "5"), ("NUMBER", "5"), ("DOT", "."),
        ("OPERATOR", "-"), ("NUMBER", "2"), ("NUMBER", "1"), ("ID", "e3"),
        ("EOF", ""),
    ]


def test_operators_parentheses_and_identifier_prefixes():
    """Распознаёт операции, скобки и имена, похожие на ключевые слова."""
    # Подготовка
    source = "beginner _END + - * / ( )"

    # Действие
    tokens = Lexer(source).tokenize()

    # Проверка
    assert [t.type_ for t in tokens] == [
        TokenType.ID, TokenType.ID,
        TokenType.OPERATOR, TokenType.OPERATOR, TokenType.OPERATOR, TokenType.OPERATOR,
        TokenType.LPAREN, TokenType.RPAREN, TokenType.EOF,
    ]


@pytest.mark.parametrize("source, position", [("", (1, 1)), (" \t\n", (2, 1))])
def test_end_of_file(source, position):
    """Пустой текст и пробелы заканчиваются EOF с правильной позицией."""
    # Подготовка
    lexer = Lexer(source)

    # Действие
    tokens = lexer.tokenize()

    # Проверка
    assert len(tokens) == 1
    assert tokens[0].type_ == TokenType.EOF
    assert (tokens[0].line, tokens[0].column) == position


@pytest.mark.parametrize("char", ["@", ":", "#", "\\", "^"])
def test_invalid_character(char):
    """Недопустимый символ даёт lexical-ошибку с точной позицией."""
    # Подготовка
    lexer = Lexer("BEGIN\n  " + char)

    # Действие
    with pytest.raises(PascalError) as caught:
        lexer.tokenize()

    # Проверка
    error = caught.value
    assert error.category == "lexical"
    assert (error.line, error.column) == (2, 3)
    assert str(error) == f"unexpected character {char!r}"
