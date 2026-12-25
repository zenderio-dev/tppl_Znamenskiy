import os
import select
import sys
import time


def make_frame(leds, device_leds=8):
    if len(leds) > device_leds:
        raise ValueError("program has more LEDs than the device")
    colors = ["".join(f"{component:02X}" for component in led.effective_color()) for led in leds]
    colors.extend(["000000"] * (device_leds - len(leds)))
    return "F" + "".join(colors) + "\n"


class Device:
    def __init__(self, path, device_leds=8, timeout=2):
        self.path = path
        self.device_leds = device_leds
        self.timeout = timeout
        self.startup_timeout = 3

    def __enter__(self):
        if sys.platform != "linux":
            raise OSError("device mode requires Linux; use simulation on this system")
        import termios
        import tty

        self.fd = os.open(self.path, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        try:
            self.original = termios.tcgetattr(self.fd)
            tty.setraw(self.fd)
            settings = termios.tcgetattr(self.fd)
            settings[4] = settings[5] = termios.B115200
            settings[2] |= termios.CLOCAL | termios.CREAD
            termios.tcsetattr(self.fd, termios.TCSANOW, settings)
            self.wait_ready()
        except (OSError, termios.error) as error:
            os.close(self.fd)
            raise OSError(f"cannot configure device: {error}") from error
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        import termios

        try:
            termios.tcsetattr(self.fd, termios.TCSANOW, self.original)
        except termios.error as error:
            raise OSError(f"cannot restore device settings: {error}") from error
        finally:
            os.close(self.fd)

    def remaining(self, deadline):
        seconds = deadline - time.monotonic()
        if seconds <= 0:
            raise OSError("device response timed out")
        return seconds

    def read_line(self, deadline):
        data = bytearray()
        while True:
            readable, _, _ = select.select([self.fd], [], [], self.remaining(deadline))
            if not readable:
                raise OSError("device response timed out")
            char = os.read(self.fd, 1)
            if not char:
                raise OSError("device disconnected")
            if char == b"\n":
                return bytes(data).strip()
            data.extend(char)
            if len(data) > 64:
                raise OSError("invalid device response")

    def wait_ready(self):
        deadline = time.monotonic() + self.startup_timeout

        readable, _, _ = select.select(
            [self.fd], [], [], self.startup_timeout
        )

        if readable:
            response = self.read_line(deadline)
            if response != b"READY":
                raise OSError(f"unexpected response: {response!r}")

    def emit(self, time_ms, leds):
        data = make_frame(leds, self.device_leds).encode("ascii")
        deadline = time.monotonic() + self.timeout
        while data:
            _, writable, _ = select.select([], [self.fd], [], self.remaining(deadline))
            if not writable:
                raise OSError("device write timed out")
            written = os.write(self.fd, data)
            if written == 0:
                raise OSError("device disconnected")
            data = data[written:]
        response = self.read_line(deadline)
        # Приложенный симулятор сначала присылает READY.
        while response == b"READY":
            response = self.read_line(deadline)
        if response != b"OK":
            raise OSError(f"device rejected frame: {response!r}")
