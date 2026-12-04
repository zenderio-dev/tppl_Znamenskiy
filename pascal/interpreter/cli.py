import json
import sys
from pathlib import Path

from .errors import PascalError
from .interpreter import Interpreter


def main(args):
    if len(args) != 1:
        print("Usage: python main.py <file>", file=sys.stderr)
        return 1

    filename = args[0]
    try:
        source = Path(filename).read_text(encoding="utf-8")
        result = Interpreter().eval(source)
    except (OSError, UnicodeError) as error:
        print(f"{filename}:1:1: runtime: cannot read file: {error}", file=sys.stderr)
        return 1
    except PascalError as error:
        print(
            f"{filename}:{error.line}:{error.column}: {error.category}: {error}",
            file=sys.stderr,
        )
        return 1

    print(json.dumps(result, sort_keys=True))
    return 0
