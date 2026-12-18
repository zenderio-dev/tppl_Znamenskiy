import time

from .nodes import Repeat, SetBrightness, SetColor, Turn, Wait


class LED:
    def __init__(self):
        self.enabled = False
        self.color = (0, 0, 0)
        self.brightness = 100

    def effective_color(self):
        if not self.enabled:
            return (0, 0, 0)
        return tuple(round(component * self.brightness / 100) for component in self.color)


class Interpreter:
    def run(self, program, emit, real_time=False):
        self.leds = [LED() for _ in range(int(program.count.value))]
        self.time_ms = 0
        self.emit = emit
        self.real_time = real_time
        self.emit(self.time_ms, self.leds)
        self.execute(program.statements)
        return self.time_ms

    def execute(self, statements):
        for node in statements:
            if isinstance(node, Repeat):
                for _ in range(int(node.count.value)):
                    self.execute(node.statements)
            elif isinstance(node, Wait):
                if self.real_time:
                    time.sleep(node.milliseconds / 1000)
                self.time_ms += node.milliseconds
            else:
                targets = range(len(self.leds)) if node.target.value == "all" else [int(node.target.value)]
                for index in targets:
                    led = self.leds[index]
                    if isinstance(node, SetColor):
                        value = node.color.value[1:]
                        led.color = tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))
                    elif isinstance(node, SetBrightness):
                        led.brightness = int(node.brightness.value)
                    elif isinstance(node, Turn):
                        led.enabled = node.enabled
                # Команда all порождает одно состояние после изменения всей линейки.
                self.emit(self.time_ms, self.leds)


def print_trace(time_ms, leds):
    for index, led in enumerate(leds):
        state = "on" if led.enabled else "off"
        color = "#" + "".join(f"{component:02X}" for component in led.color)
        print(f"{time_ms}ms: LED {index} {state}, color {color}, brightness {led.brightness}%")
