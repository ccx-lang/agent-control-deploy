"""Entry point of the reviewer, so that commands in notices need no role setting."""

import os

os.environ["AGENT_CONTROL_ROLE"] = "reviewer"

from control import controller  # noqa: E402,F401
