import argparse
import sys
from pathlib import Path

from .device import Device
from .errors import GlowError
from .interpreter import Interpreter, print_trace
from .parser import Parser
from .validator import Validator


def main(args):
    parser = argparse.ArgumentParser(description="Glow LED interpreter")
    parser.add_argument("file", help="program.glow in UTF-8")
    parser.add_argument("--port", help="Linux serial port; without it, run simulation")
    parser.add_argument("--device-leds", type=int, default=8, help="device frame size in LEDs (default: 8)")
    try:
        options = parser.parse_args(args)
    except SystemExit as error:
        return error.code
    if options.device_leds <= 0:
        print("device LED count must be positive", file=sys.stderr)
        return 1
    try:
        source = Path(options.file).read_text(encoding="utf-8")
        program = Parser().parse(source)
        errors = Validator().check(program, options.device_leds if options.port else None)
        if errors:
            for error in errors:
                print(f"{options.file}:{error.line}:{error.column}: {error.category}: {error}", file=sys.stderr)
            return 1
        interpreter = Interpreter()
        if options.port:
            with Device(options.port, options.device_leds) as device:
                duration = interpreter.run(program, device.emit, real_time=True)
        else:
            duration = interpreter.run(program, print_trace)
    except GlowError as error:
        print(f"{options.file}:{error.line}:{error.column}: {error.category}: {error}", file=sys.stderr)
        return 1
    except (OSError, UnicodeError) as error:
        print(f"{options.file}:1:1: runtime: {error}", file=sys.stderr)
        return 1
    print(f"Время завершения программы {duration} ms.")
    return 0
