#!/bin/sh
exec python3 -I - "$@" <<'PY'
import re
import sys

try:
    total = 0
    for argument in sys.argv[1:]:
        if re.fullmatch(r"[+-]?[0-9]+", argument) is None:
            sys.exit(f"invalid integer: {argument!r}")
        total += int(argument, 10)
    print(total)
except ValueError as error:
    sys.exit(f"cannot sum integers: {error}")
PY
