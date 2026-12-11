import pytest

from interpreter.cli import main


def test_json_output(tmp_path, capsys):
    """CLI читает файл и выводит только JSON с сортировкой ключей и типами чисел."""
    # Подготовка
    path = tmp_path / "program.pas"
    path.write_text("BEGIN z := 2 / 2; a := 17 END.", encoding="utf-8")

    # Действие
    code = main([str(path)])
    output = capsys.readouterr()

    # Проверка
    assert code == 0
    assert output.out == '{"a": 17, "z": 1.0}\n'
    assert output.err == ""


def test_empty_program(tmp_path, capsys):
    """Программа без переменных печатает пустой JSON-объект."""
    # Подготовка
    path = tmp_path / "empty.pas"
    path.write_text("BEGIN ; ; END.", encoding="utf-8")

    # Действие
    code = main([str(path)])
    output = capsys.readouterr()

    # Проверка
    assert code == 0
    assert output.out == "{}\n"
    assert output.err == ""


@pytest.mark.parametrize(
    "source, error",
    [
        ("BEGIN @ END.", "1:7: lexical: unexpected character '@'"),
        ("BEGIN END", "1:10: syntax: expected DOT"),
        ("BEGIN x := y END.", "1:12: runtime: undefined variable 'y'"),
        ("BEGIN x := 1 / 0 END.", "1:14: runtime: division by zero"),
    ],
)
def test_error_format(source, error, tmp_path, capsys):
    """Ошибки всех категорий уходят только в stderr с именем файла и кодом 1."""
    # Подготовка
    path = tmp_path / "input.pas"
    path.write_text(source, encoding="utf-8")

    # Действие
    code = main([str(path)])
    output = capsys.readouterr()

    # Проверка
    assert code == 1
    assert output.out == ""
    assert output.err == f"{path}:{error}\n"


@pytest.mark.parametrize("unreadable", ["missing", "directory", "encoding"])
def test_unreadable_file(unreadable, tmp_path, capsys):
    """Отсутствующий файл, каталог и неверная кодировка обрабатываются без traceback."""
    # Подготовка
    path = tmp_path / "input.pas"
    if unreadable == "directory":
        path.mkdir()
    if unreadable == "encoding":
        path.write_bytes(b"\xff")

    # Действие
    code = main([str(path)])
    output = capsys.readouterr()

    # Проверка
    assert code == 1
    assert output.out == ""
    assert output.err.startswith(f"{path}:1:1: runtime: cannot read file:")


@pytest.mark.parametrize("args", [[], ["one.pas", "two.pas"]])
def test_arguments(args, capsys):
    """CLI требует ровно один путь к файлу."""
    # Подготовка
    expected = "Usage: python main.py <file>\n"

    # Действие
    code = main(args)
    output = capsys.readouterr()

    # Проверка
    assert code == 1
    assert output.out == ""
    assert output.err == expected
