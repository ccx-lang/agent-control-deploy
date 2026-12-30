"""Entry point of the lead, so that commands in notices need no role setting."""

import os

os.environ["AGENT_CONTROL_ROLE"] = "lead"

from control import controller  # noqa: E402,F401
