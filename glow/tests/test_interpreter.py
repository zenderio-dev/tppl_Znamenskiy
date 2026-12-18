from unittest.mock import patch

from interpreter.device import make_frame
from interpreter.interpreter import Interpreter, LED, print_trace
from interpreter.parser import Parser
from interpreter.validator import Validator


def test_trace_example(capsys):
    """Симуляция совпадает с примером трассы из условия и не спит."""
    # Подготовка
    program = Parser().parse("leds 1; set 0 color #FF0000; on 0; wait 500ms; off 0;")
    assert Validator().check(program) == []
    # Действие
    with patch("interpreter.interpreter.time.sleep") as sleep:
        duration = Interpreter().run(program, print_trace)
    # Проверка
    assert duration == 500
    sleep.assert_not_called()
    assert capsys.readouterr().out.splitlines() == [
        "0ms: LED 0 off, color #000000, brightness 100%",
        "0ms: LED 0 off, color #FF0000, brightness 100%",
        "0ms: LED 0 on, color #FF0000, brightness 100%",
        "500ms: LED 0 off, color #FF0000, brightness 100%",
    ]


def test_all_off_and_brightness():
    """all даёт одно событие, off сохраняет свойства, яркость считается по формуле."""
    # Подготовка
    program = Parser().parse("leds 2; set all color #FF0900; set all brightness 50%; on all; off all; on all;")
    frames = []
    interpreter = Interpreter()
    # Действие
    interpreter.run(program, lambda t, leds: frames.append(make_frame(leds)))
    # Проверка
    assert len(frames) == 6
    assert frames[3] == "F" + "800400" * 2 + "000000" * 6 + "\n"
    assert frames[4] == "F" + "000000" * 8 + "\n"
    assert frames[5] == frames[3]
    assert all(led.color == (255, 9, 0) and led.brightness == 50 for led in interpreter.leds)


def test_target_and_brightness_boundaries():
    """Команда одного LED не меняет соседний; яркости 0 и 100 допустимы."""
    # Подготовка
    program = Parser().parse("leds 2; set 1 color #123456; set 1 brightness 0%; on 1; set 1 brightness 100%;")
    interpreter = Interpreter()
    # Действие
    interpreter.run(program, lambda t, leds: None)
    # Проверка
    assert interpreter.leds[0].effective_color() == (0, 0, 0)
    assert interpreter.leds[1].effective_color() == (18, 52, 86)


def test_repeat_and_virtual_time():
    """Вложенные циклы накапливают время, repeat 0 не исполняется."""
    # Подготовка
    program = Parser().parse("leds 1; repeat 0 { on all; wait 1s; } repeat 2 { repeat 3 { wait 10 ms; } on 0; } wait 0ms;")
    events = []
    # Действие
    duration = Interpreter().run(program, lambda t, leds: events.append(t))
    # Проверка
    assert duration == 60
    assert events == [0, 30, 60]


def test_three_blinks_and_real_wait():
    """Пример мигания длится 3 секунды; реальный режим вызывает sleep."""
    # Подготовка
    program = Parser().parse("leds 8; repeat 3 { on all; wait 500ms; off all; wait 500ms; }")
    # Действие
    with patch("interpreter.interpreter.time.sleep") as sleep:
        duration = Interpreter().run(program, lambda t, leds: None, real_time=True)
    # Проверка
    assert duration == 3000
    assert sleep.call_count == 6
    assert all(call.args == (0.5,) for call in sleep.call_args_list)


def test_frame_padding_and_larger_device():
    """Кадр включает все LED устройства и завершается переводом строки."""
    # Подготовка
    led = LED()
    led.enabled = True
    led.color = (255, 0, 0)
    # Действие
    frame = make_frame([led])
    larger = make_frame([led], 10)
    # Проверка
    assert frame == "FFF0000" + "000000" * 7 + "\n"
    assert len(frame.rstrip("\n")) == 49
    assert len(larger.rstrip("\n")) == 61
