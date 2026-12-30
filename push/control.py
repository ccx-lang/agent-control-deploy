import json
import sys

from agent_control import Controller

controller = Controller("reviewer", event_table="events.json")
# For a queried source you own, import complete_when_absent and opt in only if
# its snapshot lists every pending item. Otherwise provide your own status function.
# controller.source("documents", collect, status=complete_when_absent)


@controller.on_alert
def report(alert):
    # Send to your application's alert destination here.
    print(json.dumps(alert, ensure_ascii=False), file=sys.stderr)
