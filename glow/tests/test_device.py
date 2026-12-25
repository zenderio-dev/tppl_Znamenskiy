import os
import sys
import threading
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from interpreter.device import Device, make_frame
from interpreter.interpreter import LED


class DeviceTests(unittest.TestCase):
    def test_padding_overflow(self):
        """Кадр нельзя молча обрезать при превышении размера устройства."""
        # Подготовка
        leds = [LED(), LED()]
        # Действие
        with self.assertRaises(ValueError) as caught:
            make_frame(leds, 1)
        # Проверка
        self.assertIn("more LEDs", str(caught.exception))

    def test_ready_and_partial_io(self):
        """Полная отправка и побайтовое чтение учитывают READY перед OK."""
        # Подготовка
        device = Device("unused")
        device.fd = 10
        response = [bytes([byte]) for byte in b"READY\nOK\n"]
        # Действие
        with patch("interpreter.device.select.select", return_value=([10], [10], [])), \
             patch("interpreter.device.os.write", side_effect=lambda fd, data: min(3, len(data))) as write, \
             patch("interpreter.device.os.read", side_effect=response):
            device.emit(0, [LED()])
        # Проверка
        self.assertGreater(write.call_count, 1)
        self.assertEqual(write.call_args_list[0].args[1], b"F" + b"000000" * 8 + b"\n")

    def test_rejected_frame(self):
        """ERR не считается подтверждением принятого кадра."""
        # Подготовка
        device = Device("unused")
        device.fd = 10
        # Действие
        with patch("interpreter.device.select.select", return_value=([], [10], [])), \
             patch("interpreter.device.os.write", side_effect=lambda fd, data: len(data)), \
             patch.object(device, "read_line", return_value=b"ERR"), \
             self.assertRaises(OSError) as caught:
            device.emit(0, [LED()])
        # Проверка
        self.assertIn("rejected", str(caught.exception))

    def test_read_failures(self):
        """Таймаут, разрыв и слишком длинный ответ завершаются ошибкой."""
        # Подготовка
        device = Device("unused")
        device.fd = 10
        cases = [(False, b"", "timed out"), (True, b"", "disconnected"), (True, b"x", "invalid")]
        # Действие
        for readable, data, message in cases:
            with self.subTest(message=message), \
                 patch.object(device, "remaining", return_value=1), \
                 patch("interpreter.device.select.select", return_value=([10] if readable else [], [], [])), \
                 patch("interpreter.device.os.read", return_value=data), \
                 self.assertRaises(OSError) as caught:
                device.read_line(1)
            # Проверка
            self.assertIn(message, str(caught.exception))

    def test_write_failures_and_deadline(self):
        """Нет готовности порта, нулевая запись и истёкший срок не зависают."""
        # Подготовка
        device = Device("unused")
        device.fd = 10
        # Действие
        for writable, message in [(False, "timed out"), (True, "disconnected")]:
            with self.subTest(message=message), \
                 patch("interpreter.device.select.select", return_value=([], [10] if writable else [], [])), \
                 patch("interpreter.device.os.write", return_value=0), \
                 self.assertRaises(OSError) as caught:
                device.emit(0, [LED()])
            # Проверка
            self.assertIn(message, str(caught.exception))
        with patch("interpreter.device.time.monotonic", return_value=2):
            with self.assertRaises(OSError):
                device.remaining(1)

    def test_startup_without_ready(self):
        """Если плата молчит при запуске, после трёх секунд можно отправлять кадры."""
        # Подготовка
        device = Device("port")
        device.fd = 10
        # Действие
        with patch("interpreter.device.select.select", return_value=([], [], [])) as wait, \
             patch.object(device, "read_line") as read:
            device.wait_ready()
        # Проверка
        wait.assert_called_once_with([10], [], [], 3)
        read.assert_not_called()

    def test_unexpected_startup_response(self):
        """При запуске неожиданный ответ не считается сигналом READY."""
        # Подготовка
        device = Device("port")
        device.fd = 10
        # Действие
        with patch("interpreter.device.select.select", return_value=([10], [], [])), \
             patch.object(device, "read_line", return_value=b"ERR"), \
             self.assertRaises(OSError) as caught:
            device.wait_ready()
        # Проверка
        self.assertIn("unexpected response", str(caught.exception))

    def test_port_setup_and_cleanup(self):
        """Порт настраивается на 115200 и закрывается даже при ошибке в блоке."""
        # Подготовка
        termios = SimpleNamespace(error=OSError, tcgetattr=Mock(side_effect=[[0] * 7, [0] * 7]),
                                  tcsetattr=Mock(), B115200=115200, CLOCAL=1, CREAD=2, TCSANOW=0)
        tty = SimpleNamespace(setraw=Mock())
        # Действие
        with patch("interpreter.device.sys.platform", "linux"), \
             patch("interpreter.device.os.O_NOCTTY", 0, create=True), \
             patch("interpreter.device.os.O_NONBLOCK", 0, create=True), \
             patch.dict(sys.modules, {"termios": termios, "tty": tty}), \
             patch("interpreter.device.os.open", return_value=10), \
             patch("interpreter.device.select.select", return_value=([10], [], [])), \
             patch.object(Device, "read_line", return_value=b"READY") as read, \
             patch("interpreter.device.os.close") as close:
            with self.assertRaises(RuntimeError):
                with Device("port"):
                    read.assert_called_once()
                    raise RuntimeError("stop")
        # Проверка
        close.assert_called_once_with(10)
        self.assertEqual(termios.tcsetattr.call_args_list[0].args[2][4:6], [115200, 115200])
        self.assertEqual(termios.tcsetattr.call_count, 2)

    def test_setup_failure(self):
        """Ошибка настройки не оставляет открытый файловый дескриптор."""
        # Подготовка
        termios = SimpleNamespace(error=OSError, tcgetattr=Mock(side_effect=OSError("bad port")))
        # Действие
        with patch("interpreter.device.sys.platform", "linux"), \
             patch("interpreter.device.os.O_NOCTTY", 0, create=True), \
             patch("interpreter.device.os.O_NONBLOCK", 0, create=True), \
             patch.dict(sys.modules, {"termios": termios, "tty": SimpleNamespace()}), \
             patch("interpreter.device.os.open", return_value=10), \
             patch("interpreter.device.os.close") as close:
            with self.assertRaises(OSError):
                with Device("port"):
                    pass
        # Проверка
        close.assert_called_once_with(10)

    def test_unsupported_system(self):
        """Режим устройства явно сообщает, если запущен вне Linux."""
        # Подготовка
        device = Device("port")
        # Действие
        with patch("interpreter.device.sys.platform", "win32"), self.assertRaises(OSError) as caught:
            device.__enter__()
        # Проверка
        self.assertIn("requires Linux", str(caught.exception))

    @unittest.skipUnless(sys.platform == "linux", "Linux PTY required")
    def test_not_a_terminal(self):
        """Обычный файл вместо порта даёт понятную ошибку конфигурации."""
        # Подготовка
        import tempfile

        with tempfile.NamedTemporaryFile() as file:
            # Действие
            with self.assertRaises(OSError) as caught:
                with Device(file.name):
                    pass
        # Проверка
        self.assertIn("cannot configure device", str(caught.exception))

    @unittest.skipUnless(sys.platform == "linux", "Linux PTY required")
    def test_real_pty_exchange(self):
        """Linux: реальный PTY принимает кадр, READY и OK без сторонних библиотек."""
        # Подготовка
        import pty

        master, slave = pty.openpty()
        received = []

        def emulator():
            data = bytearray()
            while not data.endswith(b"\n"):
                data.extend(os.read(master, 1))
            received.append(bytes(data))
            os.write(master, b"READY\nOK\n")

        worker = threading.Thread(target=emulator, daemon=True)
        # Действие
        try:
            with Device(os.ttyname(slave)) as device:
                worker.start()
                device.emit(0, [LED()])
                worker.join(timeout=2)
        finally:
            os.close(slave)
            os.close(master)
        # Проверка
        self.assertFalse(worker.is_alive())
        self.assertEqual(received, [b"F" + b"000000" * 8 + b"\n"])
