import json
import subprocess
from pathlib import Path

from agent_control import Controller, SourceResult, complete_when_absent

controller = Controller("versions", event_table="events.json")


def pending_version(metadata, reviewed):
    info = metadata["info"]
    version = info["version"]
    if info["name"] != "pip" or not version:
        raise ValueError("invalid pip metadata")
    if version in reviewed.splitlines():
        return SourceResult(snapshot={})

    details = {"version": version, "python": info["requires_python"]}
    return SourceResult(snapshot={version: {
        "event": "version.new",
        "data": details,
        "message": details,
    }})


def collect(cursor, now):
    raw = subprocess.check_output(["curl", "-qfsS", "--max-time", "12",
                                   "https://pypi.org/pypi/pip/json"])
    metadata = json.loads(raw)
    log = Path(__file__).with_name("reviewed.txt")
    reviewed = log.read_text() if log.exists() else ""
    return pending_version(metadata, reviewed)


def fixture(raw, cursor, now):
    if "error" in raw:
        raise OSError(raw["error"])
    return pending_version(raw["metadata"], raw["reviewed"])


controller.source("packages", collect, status=complete_when_absent, fixture=fixture)
