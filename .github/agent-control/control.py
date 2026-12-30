"""GitHub collaboration for this repository using read-only observations.

Each role acts through its own GitHub App. Status labels say whose turn it is, and the login of an
App proves who opened a pull request or gave a verdict.
"""

import json
import os
from pathlib import Path
import subprocess
import sys
import time

from agent_control import Controller, Outcome, SourceResult
from github_app import APPS, ISSUE_WORK_LABEL, PULL_WORK_LABEL, REPO, awaiting_stop, environment, login
from webhook import read_signal, signal_path


ROLE = os.environ.get("AGENT_CONTROL_ROLE")
SOURCE = "github"
QUERY_INTERVAL = 60
SIGNAL_CHECK_INTERVAL = 0.25
SIGNAL_DEBOUNCE = 0.5
SIGNAL_FILE = signal_path(REPO)
last_query_started = None
last_signal = None
if ROLE not in APPS:
    raise ValueError("run lead.py, implementer.py, or reviewer.py instead of control.py")
print(f"GitHub repository: {REPO} ({ROLE})", file=sys.stderr, flush=True)

LABELS = {label["name"]: set(label["kinds"]) for label in json.loads(
    (Path(__file__).resolve().parent.parent / "labels.json").read_text(encoding="utf-8")
)}
controller = Controller(ROLE, workflow=f"{ROLE}.md", event_table="events.json")


def github(path):
    result = subprocess.run(["gh", "api", "--method", "GET", "--paginate", "--slurp", path],
                            capture_output=True, text=True, timeout=90, env=environment(ROLE))
    if result.returncode:
        raise RuntimeError(f"GitHub GET {path}: {result.stderr.strip()[:300]}")
    return [entry for page in json.loads(result.stdout) for entry in (page if isinstance(page, list) else [page])]


def author(entry):
    return (entry.get("user") or {}).get("login")


def event_order(event):
    return event.get("created_at", ""), event["id"]


def latest_label(events, name):
    return max((event for event in events if event.get("event") in {"labeled", "unlabeled"}
                and event["label"]["name"] == name), key=event_order, default=None)


def verdict(timeline, round_start, head, reviewer):
    """The reviewer App's verdict on `head` since the review label was applied."""
    result = None
    # Timeline order distinguishes a review from a new round in the same second.
    start = next(index for index, entry in enumerate(timeline) if entry is round_start)
    for entry in timeline[start + 1:]:
        if entry.get("event") != "reviewed" or entry.get("commit_id") != head or author(entry) != reviewer:
            continue
        state = (entry.get("state") or "").upper()
        if state in {"APPROVED", "CHANGES_REQUESTED"}:
            result = {"id": entry["id"], "state": state, "url": entry.get("html_url")}
        elif state == "DISMISSED":
            result = None
    return result


def item_state(raw, kind, query, repository, account):
    statuses = sorted(label["name"] for label in raw["labels"] if label["name"].startswith("status:"))
    status = statuses[0] if len(statuses) == 1 else None
    item = {"repo": repository, "number": raw["number"], "kind": kind, "status": status,
            "title": raw["title"], "url": raw["html_url"]}
    if kind == "pull":
        item.update(head=raw["head"]["sha"], base=raw["base"]["ref"], draft=raw["draft"])
    if statuses and (not status or (status in LABELS and kind not in LABELS[status])):
        item["problem"] = "GitHub item has incompatible or multiple status labels"
    elif status and (status != "status:changes" or author(raw) == account("implementer")):
        if status == "status:review" and ROLE == "reviewer" and author(raw) == account("reviewer"):
            return item
        timeline = query(f"issues/{item['number']}/timeline?per_page=100")
        event = latest_label(timeline, status)
        if event is None or event["event"] != "labeled":
            item["problem"] = "GitHub has not returned the current label application"
            return item
        if status == "status:review":
            item["review"] = verdict(timeline, event, item["head"], account("reviewer"))
        if status == "status:in-progress":
            # Claiming a ready Issue continues the same task.
            ready = [entry for entry in timeline if entry.get("event") == "labeled"
                     and entry["label"]["name"] == "status:ready" and event_order(entry) < event_order(event)]
            event = max(ready, key=event_order, default=event)
        # Closing an item ends its task; reopening it with the same label starts another.
        reopened = [entry for entry in timeline if entry.get("event") == "reopened"]
        event = max([event, *reopened], key=event_order)
        key = json.dumps([repository, kind, item["number"], event["id"], item.get("head")], separators=(",", ":"))
        item["key"] = key
    return item


def withdrawn_items(query, repository, implementer):
    for status in (ISSUE_WORK_LABEL, PULL_WORK_LABEL):
        for raw in query(f"issues?state=closed&labels={status}&per_page=100"):
            if not awaiting_stop(raw, implementer=implementer):
                continue
            number = raw["number"]
            kind = "pull" if "pull_request" in raw else "issue"
            if kind == "pull":
                detail = query(f"pulls/{number}")[0]
                if detail["state"] != "closed" or detail.get("merged") is not False:
                    continue
            timeline = query(f"issues/{number}/timeline?per_page=100")
            lifecycle = max((entry for entry in timeline if entry.get("event") in {"closed", "reopened"}),
                            key=event_order, default=None)
            item = {"repo": repository, "number": number, "kind": kind, "status": status, "withdrawn": True,
                    "title": raw["title"], "url": raw["html_url"]}
            if lifecycle is not None and lifecycle["event"] == "closed":
                item["key"] = json.dumps([repository, kind, number, "withdrawn", lifecycle["id"]], separators=(",", ":"))
            else:
                item["problem"] = "GitHub has not returned the current closure"
            yield item


def observation(item):
    kind = item["kind"]
    row = {"data": item, "message": {kind: f"#{item['number']}"}}
    if "key" in item:
        row["key"] = item["key"]
        if item.get("withdrawn"):
            row["event"] = "item.withdrawn"
        elif review := item.get("review"):
            row["event"] = "pull.reviewed"
            row["key"] = f"{item['key']}:{review['id']}"
        else:
            row["event"] = f"{kind}.{item['status'].removeprefix('status:')}"
    return row


def task_status(task, snapshot):
    previous = task["data"]
    observed = snapshot.get(str(previous["number"]))
    event = task.get("event") or observation(previous).get("event")
    if observed is None:
        if event == "item.withdrawn":
            return Outcome("done", "GitHub withdrawal no longer needs acknowledgment")
        return Outcome("cancelled", "GitHub item closed")
    current = observed["data"]
    if "problem" in current:
        return Outcome("unknown", current["problem"])
    if event == "item.withdrawn":
        if observed.get("key") != task["key"]:
            return Outcome("cancelled", "GitHub withdrawal was superseded")
    elif current.get("withdrawn"):
        return Outcome("cancelled", "GitHub item withdrawn")
    elif current["status"] == "status:blocked" and previous["status"] != "status:blocked":
        return Outcome("hold", "GitHub item is blocked")
    elif current.get("key") == previous["key"]:
        if event == "pull.reviewed":
            if (current.get("review") or {}).get("id") != previous["review"]["id"]:
                return Outcome("cancelled", "GitHub review was withdrawn or superseded")
        elif previous["status"] == "status:review" and current.get("review"):
            return Outcome("done", "GitHub review verdict was recorded")
    elif current["status"] is None or current.get("head") != previous.get("head"):
        return Outcome("cancelled", "GitHub label or revision was withdrawn")
    else:
        return Outcome("done", "GitHub workflow moved to a different handoff")
    return Outcome()


def observe(query, repository, account):
    issues = query("issues?state=open&per_page=100")
    pulls = query("pulls?state=open&per_page=100")
    items = ([(raw, "issue") for raw in issues if "pull_request" not in raw]
             + [(raw, "pull") for raw in pulls])
    snapshot = {str(raw["number"]): observation(item_state(raw, kind, query, repository, account)) for raw, kind in items}
    if ROLE == "implementer":
        snapshot.update((str(item["number"]), observation(item))
                        for item in withdrawn_items(query, repository, account("implementer")))
    return SourceResult(snapshot=snapshot)


def fixture(responses, cursor, now):
    def query(path):
        response = responses[path]
        if isinstance(response, dict) and "error" in response:
            raise OSError(response["error"])
        return response

    return observe(query, "fixture:repository", lambda role: f"fixture-{role}[bot]")


def collect(cursor, now):
    global last_query_started, last_signal

    if last_query_started is not None:
        deadline = last_query_started + QUERY_INTERVAL
        while (remaining := deadline - time.monotonic()) > 0:
            signal = read_signal(SIGNAL_FILE)
            if signal is not None and signal != last_signal:
                time.sleep(min(remaining, SIGNAL_DEBOUNCE))
                break
            time.sleep(min(remaining, SIGNAL_CHECK_INTERVAL))

    # A delivery during the query must remain visible to the next worker.
    last_signal = read_signal(SIGNAL_FILE)
    last_query_started = time.monotonic()
    return observe(lambda path: github(f"repos/{REPO}/{path}"), REPO, login)


# The worker waits for the next query so the runner can accept a completed snapshot immediately.
controller.source(SOURCE, collect, every=0.1, fresh_for=180, status=task_status, fixture=fixture)
