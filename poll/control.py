import json
import subprocess
from pathlib import Path
from agent_control import Controller, SourceResult, complete_when_absent

controller = Controller("versions", event_table="events.json")

def collect(cursor, now):
    raw = subprocess.check_output(["curl", "-qfsS", "--max-time", "12",
                                   "https://pypi.org/pypi/pip/json"])
    info = json.loads(raw)["info"]
    version = info["version"]
    if info["name"] != "pip" or not version:
        raise ValueError("invalid pip metadata")
    log = Path(__file__).with_name("reviewed.txt")
    seen = log.read_text().splitlines() if log.exists() else []
    return SourceResult(snapshot={} if version in seen else {
        version: {"event": "version.new", "data": {
            "version": version, "python": info["requires_python"]}}})

controller.source("packages", collect, status=complete_when_absent)
