import pytest

from interpreter.errors import PascalError
from interpreter.interpreter import Interpreter


@pytest.mark.parametrize(
    "source, expected",
    [
        ("BEGIN END.", {}),
        ("BEGIN x := 2 + 3 * (2 + 3); "
         "y := 2 / 2 - 2 + 3 * ((1 + 1) + (1 + 1)); END.", {"x": 17, "y": 11.0}),
        ("BEGIN y := 2; BEGIN a := 3; a := a; "
         "b := 10 + a + 10 * y / 4; c := a - b END; x := 11; END.", {"x": 11, "y": 2}),
        ("BEGIN a := -7 / 2; b := +3 * -2 END.", {"a": -3.5, "b": -6}),
        ("BEGIN a := 1.5; b := a * 2; c := 1 / 4; d := a + 1; e := 4 / 2 END.",
         {"a": 1.5, "b": 3.0, "c": 0.25, "d": 2.5, "e": 2.0}),
        ("BEGIN x := 1; BEGIN x := x + 1; y := 10 END; z := x END.", {"x": 2, "z": 2}),
    ],
)
def test_examples(source, expected):
    """Вычисляет все успешные примеры условия, сохраняя int и float."""
    # Подготовка
    interpreter = Interpreter()

    # Действие
    result = interpreter.eval(source)

    # Проверка
    assert result == expected
    assert all(type(result[name]) is type(value) for name, value in expected.items())


def test_arithmetic_and_case_sensitive_names():
    """Сохраняет регистр имён, приоритеты, левую ассоциативность и унарные знаки."""
    # Подготовка
    source = "begin x := 10 - 2 - 3; X := 20 / 2 / 5; y := --2; z := -1.5 + 2 end."
    interpreter = Interpreter()

    # Действие
    result = interpreter.eval(source)

    # Проверка
    assert result == {"x": 5, "X": 2.0, "y": 2, "z": 0.5}


def test_nested_assignment_updates_nearest_scope():
    """Присваивание обновляет ближайшее видимое имя, не создавая затенения."""
    # Подготовка
    source = """BEGIN
      x := 1;
      BEGIN
        local := 3;
        BEGIN local := local + 1; x := local; temporary := 8 END;
        x := x + local
      END;
      y := x
    END."""
    interpreter = Interpreter()

    # Действие
    result = interpreter.eval(source)

    # Проверка
    assert result == {"x": 8, "y": 8}


@pytest.mark.parametrize(
    "source, position, message",
    [
        ("BEGIN\n  x := y + 1\nEND.", (2, 8), "undefined variable 'y'"),
        ("BEGIN\n  x := 1 / 0\nEND.", (2, 10), "division by zero"),
        ("BEGIN x := 2 / (1.0 - 1) END.", (1, 14), "division by zero"),
        ("BEGIN BEGIN a := 1 END; x := a END.", (1, 30), "undefined variable 'a'"),
        ("BEGIN x := x + 1 END.", (1, 12), "undefined variable 'x'"),
    ],
)
def test_runtime_errors(source, position, message):
    """Ошибки выполнения указывают на неизвестное имя или оператор деления."""
    # Подготовка
    interpreter = Interpreter()

    # Действие
    with pytest.raises(PascalError) as caught:
        interpreter.eval(source)

    # Проверка
    assert caught.value.category == "runtime"
    assert (caught.value.line, caught.value.column) == position
    assert str(caught.value) == message
    assert interpreter.scopes == []


def test_reuse_after_success_and_error():
    """Повторный запуск не наследует переменные и восстанавливается после ошибки."""
    # Подготовка
    interpreter = Interpreter()
    interpreter.eval("BEGIN x := 1 END.")

    # Действие
    with pytest.raises(PascalError):
        interpreter.eval("BEGIN y := x END.")
    result = interpreter.eval("BEGIN z := 3 END.")

    # Проверка
    assert result == {"z": 3}
    assert interpreter.scopes == []
