import argparse
import csv
import math
import socket
import sqlite3
import struct
import sys
import time
from contextlib import closing
from queue import Queue
from threading import Thread


HOST = "84.237.21.36"
CONNECTIONS = 4
TIMEOUT = 3.0


class Requester:
    def __init__(self, sensor, q, deadline):
        self.sensor = sensor
        self.q = q
        self.deadline = deadline

    def timeout(self):
        seconds = self.deadline - time.monotonic()
        if seconds <= 0:
            raise TimeoutError
        return min(TIMEOUT, seconds)

    def receive(self, size):
        # TCP может разбить ответ на несколько частей.
        data = b""
        while len(data) < size:
            try:
                self.sock.settimeout(self.timeout())
                part = self.sock.recv(size - len(data))
            except OSError:
                if not data:
                    raise
                break
            if not part:
                break
            data += part
        return data

    def request(self):
        while time.monotonic() < self.deadline:
            self.sock.settimeout(self.timeout())
            self.sock.sendall(b"get")
            packet = self.receive(self.sensor.size)
            if not packet:
                raise ConnectionError("Disconnected")

            if len(packet) != self.sensor.size:
                self.q.put((self.sensor, None))
                raise ConnectionError("Incomplete packet")
            if sum(packet[:-1]) % 256 != packet[-1]:
                self.q.put((self.sensor, None))
                # После ошибки сервер часто продолжает присылать битые пакеты.
                return

            data = struct.unpack(self.sensor.fmt, packet[:-1])
            self.q.put((self.sensor, data))

    def __call__(self):
        address = (HOST, self.sensor.port)
        label = f"{HOST}:{self.sensor.port}"
        retrying = False
        try:
            while time.monotonic() < self.deadline:
                try:
                    with socket.create_connection(address, self.timeout()) as self.sock:
                        self.sock.sendall(b"isu_pt")
                        if self.receive(7) != b"granted":
                            raise ConnectionError("Handshake failed")
                        retrying = False
                        print(f"[{label}] Connected", file=sys.stderr)
                        self.request()
                except OSError as error:
                    if time.monotonic() >= self.deadline:
                        break
                    if not retrying:
                        reason = str(error) if type(error) is ConnectionError else type(error).__name__
                        print(f"[{label}] {reason}. Reconnecting", file=sys.stderr)
                        retrying = True
                    time.sleep(min(0.05, max(0, self.deadline - time.monotonic())))
        finally:
            self.q.put(None)


class Sensor:
    def __init__(self, port, fmt, file, header):
        self.port = port
        self.fmt = fmt
        self.size = struct.calcsize(fmt) + 1
        self.writer = csv.writer(file)
        self.writer.writerow(header)
        self.received = 0
        self.valid = 0
        self.saved = 0

    def process(self, data, db):
        self.received += 1
        if data is None:
            return
        self.valid += 1

        if self.port == 5123:
            timestamp, temperature, pressure = data
            if not math.isfinite(temperature):
                return
            # В пакете float32 значение 999.99 представлено как 999.989990234375.
            if temperature == 999.989990234375 and pressure == -500:
                return
            if temperature == 0:
                data = (timestamp, 0.0, pressure)
        key = struct.pack(self.fmt, *data)
        result = db.execute("INSERT OR IGNORE INTO seen VALUES (?)", (key,))
        if result.rowcount:
            self.writer.writerow(data)
            self.saved += 1


def run(sensors, duration):
    q = Queue(maxsize=1024)
    threads = []
    with closing(sqlite3.connect("")) as db:
        db.execute("CREATE TABLE seen (measurement BLOB PRIMARY KEY) WITHOUT ROWID")
        deadline = time.monotonic() + duration
        for sensor in sensors:
            for _ in range(CONNECTIONS):
                thread = Thread(target=Requester(sensor, q, deadline), daemon=True)
                threads.append(thread)
                thread.start()

        # Читаем очередь сразу. Каждый поток в конце отправляет None.
        active = len(threads)
        while active:
            item = q.get()
            if item is None:
                active -= 1
            else:
                sensor, data = item
                sensor.process(data, db)

        for thread in threads:
            thread.join()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--duration", type=int, default=60, help="время сбора в секундах")
    args = parser.parse_args()
    if args.duration < 0:
        parser.error("время сбора не может быть отрицательным")

    with open("temp_pressure.csv", "w", newline="", encoding="utf-8", buffering=1) as temp, \
         open("accel.csv", "w", newline="", encoding="utf-8", buffering=1) as accel:
        sensors = [
            Sensor(5123, ">Qfh", temp, ["timestamp_us", "temperature", "pressure"]),
            Sensor(5124, ">Qiii", accel, ["timestamp_us", "x", "y", "z"]),
        ]
        run(sensors, args.duration)

    for number, sensor in enumerate(sensors, 1):
        print(f"server{number}: received={sensor.received}, valid={sensor.valid}, saved={sensor.saved}")


if __name__ == "__main__":
    main()
