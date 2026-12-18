import pytest

from interpreter.errors import GlowError
from interpreter.lexer import Lexer
from interpreter.nodes import Repeat, SetBrightness, SetColor, Turn, Wait
from interpreter.parser import Parser
from interpreter.validator import MAX_WAIT_MS, Validator


def test_tokens_and_positions():
    """Лексер распознаёт команды, комментарии, цвета и время без пробела."""
    # Подготовка
    code = "leds 2; // comment\n\tset all color #aB01ff; wait 500ms;"
    # Действие
    tokens = Lexer(code).tokenize()
    # Проверка
    assert [t.value for t in tokens] == [
        "leds", "2", ";", "set", "all", "color", "#aB01ff", ";", "wait", "500", "ms", ";", "",
    ]
    assert (tokens[3].line, tokens[3].column) == (2, 2)
    assert tokens[6].type_.name == "COLOR"
    assert tokens[-1].type_.name == "EOF"


@pytest.mark.parametrize("code", ["#", "#12345", "#1234567", "#GG0000", "#12345_", "LEDS", "unknown", "/", "@", "-1"])
def test_lexical_errors(code):
    """Неверные слова, символы и RGB-литералы дают позиционную ошибку."""
    # Подготовка
    lexer = Lexer("\n " + code)
    # Действие
    with pytest.raises(GlowError) as caught:
        lexer.tokenize()
    # Проверка
    assert caught.value.category == "lexical"
    assert (caught.value.line, caught.value.column) == (2, 2)


def test_all_commands_and_nested_ast():
    """Парсер строит узлы всех команд и вложенных repeat."""
    # Подготовка
    code = "leds 3; set 0 color #FF0000; set all brightness 75%; on 1; off all; wait 1 s; repeat 2 { repeat 0 {} }"
    # Действие
    program = Parser().parse(code)
    # Проверка
    assert [type(n) for n in program.statements] == [SetColor, SetBrightness, Turn, Turn, Wait, Repeat]
    assert program.statements[4].milliseconds == 1000
    assert program.statements[-1].statements[0].statements == []


@pytest.mark.parametrize(
    "code, position",
    [
        ("", (1, 1)),
        ("on all;", (1, 1)),
        ("leds 1", (1, 7)),
        ("leds 1; on all", (1, 15)),
        ("leds 1; repeat 1 {\n", (2, 1)),
        ("leds 1; repeat 1 {};", (1, 20)),
        ("leds 1; set all on;", (1, 17)),
        ("leds 1; wait 1;", (1, 15)),
        ("leds 1; on ;", (1, 12)),
        ("leds 1; set all brightness 50;", (1, 30)),
        ("leds 1; leds 2;", (1, 9)),
    ],
)
def test_syntax_errors(code, position):
    """Нарушение грамматики и незакрытый блок указывают на токен или EOF."""
    # Подготовка
    parser = Parser()
    # Действие
    with pytest.raises(GlowError) as caught:
        parser.parse(code)
    # Проверка
    assert caught.value.category == "syntax"
    assert (caught.value.line, caught.value.column) == position


def test_semantic_errors_in_repeat_zero():
    """Проверка не пропускает repeat 0 и сообщает обе ошибки одной команды."""
    # Подготовка
    program = Parser().parse("leds 3;\nrepeat 0 { set 5 brightness 150%; }")
    # Действие
    errors = Validator().check(program)
    # Проверка
    assert len(errors) == 2
    assert all(e.category == "semantic" and e.line == 2 for e in errors)
    assert "index 5" in str(errors[0])
    assert "150%" in str(errors[1])


@pytest.mark.parametrize("command", ["set 3 color #123456;", "on 3;", "off 3;"])
def test_invalid_target(command):
    """Все команды с адресацией проверяют верхнюю границу индекса."""
    # Подготовка
    program = Parser().parse("leds 3; " + command)
    # Действие
    errors = Validator().check(program)
    # Проверка
    assert len(errors) == 1
    assert "outside 0..2" in str(errors[0])


def test_led_count_and_device_capacity():
    """Нулевое количество запрещено, больше восьми разрешено вне малого устройства."""
    # Подготовка
    empty = Parser().parse("leds 0;")
    large = Parser().parse("leds 9; on 8;")
    # Действие
    zero_errors = Validator().check(empty)
    simulation_errors = Validator().check(large)
    device_errors = Validator().check(large, device_leds=8)
    # Проверка
    assert "positive" in str(zero_errors[0])
    assert simulation_errors == []
    assert "only 8" in str(device_errors[0])


@pytest.mark.parametrize("unit, maximum", [("ms", MAX_WAIT_MS), ("s", MAX_WAIT_MS // 1000)])
def test_wait_limit(unit, maximum):
    """Предел ожидания проверяется после перевода обеих единиц в миллисекунды."""
    # Подготовка
    valid = Parser().parse(f"leds 1; wait {maximum}{unit};")
    invalid = Parser().parse(f"leds 1; repeat 0 {{ wait {maximum + 1}{unit}; }}")
    # Действие
    accepted = Validator().check(valid)
    errors = Validator().check(invalid)
    # Проверка
    assert accepted == []
    assert len(errors) == 1 and "wait exceeds" in str(errors[0])
