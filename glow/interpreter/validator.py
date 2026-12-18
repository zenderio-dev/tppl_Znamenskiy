from .errors import GlowError
from .nodes import Repeat, SetBrightness, SetColor, Turn, Wait


MAX_WAIT_MS = 86_400_000  # Одна команда wait — не более суток.


class Validator:
    def check(self, program, device_leds=None):
        self.errors = []
        self.count = int(program.count.value)
        if self.count == 0:
            self.error(program.count, "LED count must be positive")
        if device_leds is not None and self.count > device_leds:
            self.error(program.count, f"device supports only {device_leds} LEDs")
        self.check_statements(program.statements)
        return self.errors

    def error(self, token, message):
        self.errors.append(GlowError("semantic", token.line, token.column, message))

    def check_statements(self, statements):
        for node in statements:
            if isinstance(node, Repeat):
                # Тело проверяется даже при repeat 0.
                self.check_statements(node.statements)
            elif isinstance(node, Wait):
                if node.milliseconds > MAX_WAIT_MS:
                    self.error(node.duration, f"wait exceeds {MAX_WAIT_MS} ms")
            elif isinstance(node, (SetColor, SetBrightness, Turn)):
                if node.target.value != "all" and int(node.target.value) >= self.count:
                    self.error(node.target, f"LED index {node.target.value} outside 0..{self.count - 1}")
                if isinstance(node, SetBrightness) and int(node.brightness.value) > 100:
                    self.error(node.brightness, f"brightness {node.brightness.value}% outside 0..100%")
