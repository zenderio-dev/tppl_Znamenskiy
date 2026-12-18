import pytest
from unittest.mock import patch

from interpreter.cli import main


def test_simulation(tmp_path, capsys):
    """CLI читает программу, выводит трассу и время завершения."""
    # Подготовка
    path = tmp_path / "program.glow"
    path.write_text("leds 1; wait 1s; on all;", encoding="utf-8")
    # Действие
    code = main([str(path)])
    output = capsys.readouterr()
    # Проверка
    assert code == 0 and output.err == ""
    assert "1000ms: LED 0 on" in output.out
    assert output.out.endswith("Время завершения программы 1000 ms.\n")


@pytest.mark.parametrize("source, category", [("leds 1; @", "lexical"), ("leds 1", "syntax"), ("leds 1; on 1;", "semantic")])
def test_errors_before_execution(source, category, tmp_path, capsys):
    """Ошибочная программа не порождает трассу даже после корректной команды on."""
    # Подготовка
    path = tmp_path / "bad.glow"
    path.write_text(source, encoding="utf-8")
    # Действие
    code = main([str(path)])
    output = capsys.readouterr()
    # Проверка
    assert code == 1 and output.out == ""
    assert str(path) in output.err and f": {category}:" in output.err


def test_device_validation_before_opening(tmp_path, capsys):
    """Ошибки всего AST выводятся до открытия порта и исполнения команд."""
    # Подготовка
    path = tmp_path / "bad.glow"
    path.write_text("leds 9; on all; repeat 0 { set 10 brightness 200%; }", encoding="utf-8")
    # Действие
    code = main([str(path), "--port", "/missing"])
    output = capsys.readouterr()
    # Проверка
    assert code == 1 and output.out == ""
    assert output.err.count(": semantic:") == 3


@pytest.mark.parametrize("mode", ["missing", "encoding"])
def test_file_errors(mode, tmp_path, capsys):
    """Нечитаемый файл даёт сообщение в stderr и ненулевой код."""
    # Подготовка
    path = tmp_path / "program.glow"
    if mode == "encoding":
        path.write_bytes(b"\xff")
    # Действие
    code = main([str(path)])
    output = capsys.readouterr()
    # Проверка
    assert code == 1 and output.out == ""
    assert ": runtime:" in output.err


@pytest.mark.parametrize("args, expected", [([], 2), (["--help"], 0), (["x", "--device-leds", "0"], 1)])
def test_arguments(args, expected, capsys):
    """Проверяет обязательный файл, справку и допустимый размер устройства."""
    # Подготовка
    arguments = list(args)
    # Действие
    code = main(arguments)
    # Проверка
    assert code == expected
    assert capsys.readouterr().out or expected != 0


def test_device_mode(tmp_path, capsys):
    """CLI передаёт кадры подключённому устройству и включает реальные задержки."""
    # Подготовка
    path = tmp_path / "program.glow"
    path.write_text("leds 1; on all;", encoding="utf-8")
    # Действие
    with patch("interpreter.cli.Device") as device:
        code = main([str(path), "--port", "/dev/pts/1"])
    # Проверка
    assert code == 0
    assert device.return_value.__enter__.return_value.emit.call_count == 2
    assert capsys.readouterr().err == ""
