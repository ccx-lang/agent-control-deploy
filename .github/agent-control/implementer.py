"""Entry point of the implementer, so that commands in notices need no role setting."""

import os

os.environ["AGENT_CONTROL_ROLE"] = "implementer"

from control import controller  # noqa: E402,F401
