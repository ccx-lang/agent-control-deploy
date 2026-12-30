"""Carry out one step of the GitHub collaboration as a role's App.

    python3 .github/agent-control/act.py ROLE ACTION [NUMBER] [OPTIONS]

Each action first checks the role, the status label and the commit. It changes nothing and says why
when one of them does not fit. `act.py --help` lists the actions.
"""

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import quote

try:
    from github_app import REPO, awaiting_stop, environment, git_environment, login, verify_checkout, withdrawal_label
except ValueError as error:
    if __name__ == "__main__":
        sys.exit(f"act: {error}")
    raise


CLOSES = re.compile(r"^Closes #(\d+)$", re.M)
PASSED = {"success", "neutral", "skipped"}


class Refused(Exception):
    pass


def run(role, command, body=None):
    result = subprocess.run(command, input=body, capture_output=True, text=True, timeout=120, env=environment(role))
    if result.returncode:
        raise Refused(f"{' '.join(command[:4])}: {(result.stderr or result.stdout).strip()[:500]}")
    return result.stdout


def api(role, method, path, body=None):
    command = ["gh", "api", "--method", method, path]
    if method == "GET":
        pages = json.loads(run(role, [*command, "--paginate", "--slurp"]))
        return [entry for page in pages for entry in page] if isinstance(pages[0], list) else pages[0]
    text = run(role, [*command, "--input", "-"], json.dumps(body or {}))
    return json.loads(text) if text.strip() else None


def git(*arguments):
    result = subprocess.run(["git", *arguments], env=git_environment(), capture_output=True, text=True, timeout=30)
    if result.returncode:
        raise Refused(f"git {arguments[0]}: {result.stderr.strip()[:500]}")
    return result.stdout.strip()


def require(condition, message):
    if not condition:
        raise Refused(message)


def read_text(path):
    text = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
    require(text.strip(), f"{path} is empty")
    return text.strip()


def closed_issues(body):
    return [int(number) for number in CLOSES.findall((body or "").replace("\r", ""))]


def item(args, kind, *statuses, allow_closed=False):
    """Read an Issue or pull request and check its state and status label."""
    raw = api(args.role, "GET", f"repos/{REPO}/issues/{args.number}")
    actual = "pull" if "pull_request" in raw else "issue"
    require(kind in (None, actual), f"#{args.number} is not {'a pull request' if kind == 'pull' else 'an Issue'}")
    require(allow_closed or raw["state"] == "open", f"#{args.number} is closed")
    found = [label["name"] for label in raw["labels"] if label["name"].startswith("status:")]
    require(not statuses or (len(found) == 1 and found[0] in statuses),
            f"#{args.number} has {', '.join(found) or 'no status label'}; {args.action} needs {' or '.join(statuses)}")
    return {**raw, "kind": actual, "status": found[0] if found else None}


def pull(args, *statuses):
    raw = item(args, "pull", *statuses)
    detail = api(args.role, "GET", f"repos/{REPO}/pulls/{args.number}")
    return {**raw, "head": detail["head"]["sha"], "branch": detail["head"]["ref"]}


def set_status(args, raw, status):
    # One request replaces the label, so that no listener sees two status labels or none.
    labels = [label["name"] for label in raw["labels"] if not label["name"].startswith("status:")]
    api(args.role, "PUT", f"repos/{REPO}/issues/{raw['number']}/labels", {"labels": [*labels, *([status] if status else [])]})


def comment(args, text, number=None):
    api(args.role, "POST", f"repos/{REPO}/issues/{number or args.number}/comments", {"body": text})


def require_approval(args, raw):
    reviews = [review for review in api(args.role, "GET", f"repos/{REPO}/pulls/{args.number}/reviews?per_page=100")
               if (review.get("user") or {}).get("login") == login("reviewer") and review["commit_id"] == raw["head"]
               and review["state"] in {"APPROVED", "CHANGES_REQUESTED", "DISMISSED"}]
    require(reviews and reviews[-1]["state"] == "APPROVED",
            f"{login('reviewer')} has not approved the current head {raw['head'][:10]}")


def open_threads(args):
    owner, name = REPO.split("/")
    query = """query($owner:String!,$name:String!,$number:Int!){repository(owner:$owner,name:$name){
      pullRequest(number:$number){reviewThreads(first:100){pageInfo{hasNextPage}
        nodes{id isResolved comments(first:1){nodes{author{__typename login} url}}}}}}}"""
    answer = api(args.role, "POST", "graphql",
                 {"query": query, "variables": {"owner": owner, "name": name, "number": args.number}})
    threads = answer["data"]["repository"]["pullRequest"]["reviewThreads"]
    require(not threads["pageInfo"]["hasNextPage"], "more than 100 review threads; resolve them on GitHub")
    result = []
    for thread in threads["nodes"]:
        if not thread["isResolved"]:
            first = thread["comments"]["nodes"][0]
            author = first["author"] or {}
            # GraphQL omits the [bot] suffix that REST logins carry.
            by_reviewer = author.get("__typename") == "Bot" and f"{author['login']}[bot]" == login("reviewer")
            result.append((thread["id"], by_reviewer, first["url"]))
    return result


def push(args, base=None):
    branch = git("branch", "--show-current")
    default = api(args.role, "GET", f"repos/{REPO}")["default_branch"]
    require(branch and branch not in {base, default}, f"switch to a feature branch; the current one is {branch or 'detached'}")
    require(not git("status", "--porcelain", "--untracked-files=no"), "commit the changes first")
    # Without force, GitHub refuses a push that rewrites commits which were already reviewed.
    run(args.role, ["git", "push", f"https://github.com/{REPO}.git", f"HEAD:refs/heads/{branch}"])
    return branch, git("rev-parse", "HEAD")


def create(args):
    raw = api(args.role, "POST", f"repos/{REPO}/issues",
              {"title": args.title, "body": read_text(args.body_file), "labels": ["status:ready"]})
    return raw["number"], "status:ready"


def ready(args):
    raw = item(args, "issue")
    require(raw["status"] is None, f"#{args.number} already has {raw['status']}")
    set_status(args, raw, "status:ready")
    return args.number, "status:ready"


def claim(args):
    raw = item(args, "issue", "status:ready", "status:in-progress")
    if raw["status"] == "status:in-progress":
        comments = api(args.role, "GET", f"repos/{REPO}/issues/{args.number}/comments?per_page=100")
        require(any((entry.get("user") or {}).get("login") == login(args.role) for entry in comments),
                f"#{args.number} is in progress but was not claimed by {login(args.role)}")
    else:
        # The comment proves the claim, so an interrupted one can be repeated.
        comment(args, "已领取，开始实现。")
        set_status(args, raw, "status:in-progress")
    return args.number, "status:in-progress"


def open_pull(args):
    item(args, "issue", "status:in-progress")
    body = read_text(args.body_file)
    branch = git("branch", "--show-current")
    require(branch, "switch to a feature branch; HEAD is detached")
    owner = REPO.split("/")[0]
    existing = api(args.role, "GET", f"repos/{REPO}/pulls?state=open&head={owner}:{quote(branch)}&per_page=100")
    for raw in existing:
        # A pull request without a status label was left by an interrupted run.
        require(raw["user"]["login"] == login(args.role) and args.number in closed_issues(raw["body"])
                and not any(label["name"].startswith("status:") for label in raw["labels"]),
                f"{branch} already has pull request #{raw['number']}")
    push(args, args.base)
    raw = existing[0] if existing else api(args.role, "POST", f"repos/{REPO}/pulls", {
        "title": args.title, "head": branch, "base": args.base, "body": f"Closes #{args.number}\n\n{body}"})
    set_status(args, raw, "status:review")
    return raw["number"], "status:review"


def submit(args):
    raw = pull(args, "status:changes")
    require(raw["user"]["login"] == login(args.role), f"#{args.number} was not opened by {login(args.role)}")
    require(git("branch", "--show-current") == raw["branch"], f"switch to {raw['branch']}, the branch of #{args.number}")
    text = read_text(args.body_file)
    _, head = push(args)
    comment(args, f"头提交：{head}\n\n{text}")
    set_status(args, raw, "status:review")
    return args.number, "status:review"


def review(args):
    raw = pull(args, "status:review")
    require(raw["user"]["login"] != login(args.role), "a reviewer cannot review its own pull request")
    require(raw["head"] == args.head, f"the head is now {raw['head']}; review that commit")
    event = "APPROVE" if args.action == "approve" else "REQUEST_CHANGES"
    body = {"event": event, "commit_id": args.head, "body": read_text(args.body_file)}
    if args.action == "request-changes" and args.comments:
        body["comments"] = json.loads(Path(args.comments).read_text(encoding="utf-8"))
    api(args.role, "POST", f"repos/{REPO}/pulls/{args.number}/reviews", body)
    return args.number, f"{event}; the lead continues"


def send_back(args):
    raw = pull(args, "status:review", "status:approved")
    comment(args, read_text(args.body_file))
    set_status(args, raw, "status:changes")
    return args.number, "status:changes"


def release(args):
    raw = pull(args, "status:review")
    require_approval(args, raw)
    # The approval confirms the reviewer's own threads. Threads of other people stay open.
    for thread, by_reviewer, _ in open_threads(args):
        if by_reviewer:
            api(args.role, "POST", "graphql", {"variables": {"id": thread}, "query":
                "mutation($id:ID!){resolveReviewThread(input:{threadId:$id}){thread{isResolved}}}"})
    set_status(args, raw, "status:approved")
    return args.number, "status:approved"


def require_checks(args, head):
    runs = json.loads(run(args.role, ["gh", "api", f"repos/{REPO}/commits/{head}/check-runs?per_page=100",
                                      "--paginate", "--slurp"]))
    failed = [check["name"] for page in runs for check in page["check_runs"] if check["conclusion"] not in PASSED]
    status = api(args.role, "GET", f"repos/{REPO}/commits/{head}/status")
    if status["total_count"] and status["state"] != "success":
        failed.append(f"commit status {status['state']}")
    require(not failed, f"checks have not passed: {', '.join(failed)}")


def merge(args):
    text = read_text(args.body_file)
    detail = api(args.role, "GET", f"repos/{REPO}/pulls/{args.number}")
    if detail["merged"]:
        # The label goes last, so it marks a merge whose cleanup was interrupted.
        require(any(label["name"] == "status:approved" for label in detail["labels"]),
                f"#{args.number} is already merged and cleaned up")
    else:
        raw = pull(args, "status:approved")
        require_approval(args, raw)
        blocking = [url for _, _, url in open_threads(args)]
        require(not blocking, f"unresolved review threads: {', '.join(blocking)}")
        require_checks(args, raw["head"])
        api(args.role, "PUT", f"repos/{REPO}/pulls/{args.number}/merge", {
            "merge_method": "squash", "sha": raw["head"], "commit_message": text,
            "commit_title": f"{raw['title']} (#{args.number})"})
    for number in closed_issues(detail["body"]):
        issue = api(args.role, "GET", f"repos/{REPO}/issues/{number}")
        set_status(args, issue, None)
        if issue["state"] == "open":
            comment(args, f"已由 #{args.number} 完成，合并到 `{detail['base']['ref']}`。", number)
            api(args.role, "PATCH", f"repos/{REPO}/issues/{number}", {"state": "closed", "state_reason": "completed"})
    head = detail["head"]
    head_repository = (head["repo"] or {}).get("full_name")
    if isinstance(head_repository, str) and head_repository.casefold() == REPO:
        # Leave a branch that moved on after the merge.
        branches = api(args.role, "GET", f"repos/{REPO}/git/matching-refs/heads/{quote(head['ref'])}")
        if any(ref["ref"] == f"refs/heads/{head['ref']}" and ref["object"]["sha"] == head["sha"] for ref in branches):
            api(args.role, "DELETE", f"repos/{REPO}/git/refs/heads/{quote(head['ref'])}")
    set_status(args, detail, None)
    return args.number, "merged"


def add_comment(args):
    raw = item(args, None)
    require(args.role != "reviewer" or raw["kind"] == "pull", "the reviewer comments on pull requests only")
    comment(args, read_text(args.body_file))
    return args.number, raw["status"]


def block(args):
    raw = item(args, None)
    require(raw["status"] not in {None, "status:blocked"}, f"#{args.number} has {raw['status'] or 'no status label'}")
    comment(args, f"受阻，原状态 `{raw['status']}`。\n\n{read_text(args.body_file)}")
    set_status(args, raw, "status:blocked")
    return args.number, "status:blocked"


def unblock(args):
    raw = item(args, None, "status:blocked")
    allowed = {"issue": {"ready", "in-progress"}, "pull": {"review", "changes"}}[raw["kind"]]
    require(args.to in allowed, f"--to must be {' or '.join(sorted(allowed))} for #{args.number}")
    comment(args, read_text(args.body_file))
    set_status(args, raw, f"status:{args.to}")
    return args.number, f"status:{args.to}"


def cancel(args):
    raw = item(args, None, allow_closed=True)
    reason = f"撤回原因\n\n{read_text(args.body_file)}"
    changes = {"state": "closed"}
    path = f"repos/{REPO}/issues/{args.number}"
    pull_request = raw["kind"] == "pull"
    if pull_request:
        path = f"repos/{REPO}/pulls/{args.number}"
        require(api(args.role, "GET", path).get("merged") is False, f"#{args.number} is already merged")
    else:
        require(raw["state"] == "open" or raw.get("state_reason") == "not_planned",
                f"#{args.number} is already closed as {raw.get('state_reason') or 'completed'}")
        changes["state_reason"] = "not_planned"
    if raw["state"] == "open" or awaiting_stop(raw):
        comments = api(args.role, "GET", f"repos/{REPO}/issues/{args.number}/comments?per_page=100")
        latest = comments[-1] if comments else {}
        if (latest.get("user") or {}).get("login") != login(args.role) or latest.get("body") != reason:
            comment(args, reason)
    if raw["state"] == "open":
        closed = api(args.role, "PATCH", path, changes)
        require(not pull_request or closed.get("merged") is False, f"#{args.number} is already merged")
        raw["labels"] = closed["labels"]
    statuses = [label["name"] for label in raw["labels"] if label["name"].startswith("status:")]
    keep = withdrawal_label(raw)
    if keep not in statuses:
        keep = None
    if statuses != ([keep] if keep else []):
        set_status(args, raw, keep)
    return args.number, "closed"


def stop(args):
    raw = item(args, None, allow_closed=True)
    pending = awaiting_stop(raw)
    if pending and raw["kind"] == "pull":
        detail = api(args.role, "GET", f"repos/{REPO}/pulls/{args.number}")
        pending = detail["state"] == "closed" and detail.get("merged") is False
    require(pending, f"#{args.number} is not awaiting acknowledgment of a withdrawal")
    set_status(args, raw, None)
    return args.number, "stopped"


BODY = ("--body-file", {"required": True, "metavar": "FILE", "help": "Markdown text, or - for standard input"})
TITLE = ("--title", {"required": True})
HEAD = ("--head", {"required": True, "metavar": "SHA", "help": "the full commit that was reviewed"})
COMMENTS = ("--comments", {"metavar": "FILE", "help": "JSON list of {path, line, body} inline comments"})
ACTIONS = {
    "create": (("lead",), create, "open an Issue that is ready to claim", (TITLE, BODY)),
    "ready": (("lead",), ready, "make an existing Issue ready to claim", ()),
    "claim": (("implementer",), claim, "claim a ready Issue, or confirm an earlier claim", ()),
    "open": (("implementer",), open_pull, "push the current branch and open a pull request for an Issue",
             (("--base", {"required": True, "metavar": "BRANCH", "help": "the branch that the Issue names"}), TITLE, BODY)),
    "submit": (("implementer",), submit, "push the revision of a returned pull request and ask for review", (BODY,)),
    "approve": (("reviewer",), review, "approve the reviewed commit", (HEAD, BODY)),
    "request-changes": (("reviewer",), review, "ask for changes to the reviewed commit", (HEAD, BODY, COMMENTS)),
    "comment": (("lead", "implementer", "reviewer"), add_comment,
                "comment on an open item without changing its status", (BODY,)),
    "return": (("lead",), send_back, "return a pull request to the implementer", (BODY,)),
    "release": (("lead",), release, "release an approved pull request for merging", ()),
    "merge": (("lead",), merge, "merge a released pull request and clean up", (BODY,)),
    "block": (("lead", "implementer"), block, "mark an item as blocked", (BODY,)),
    "unblock": (("lead",), unblock, "resume a blocked item",
                (("--to", {"required": True, "choices": ("ready", "in-progress", "review", "changes")}), BODY)),
    "cancel": (("lead",), cancel, "withdraw an Issue or pull request and record why", (BODY,)),
    "stop": (("implementer",), stop, "acknowledge a withdrawn Issue or pull request", ()),
}


def parse(arguments):
    listing = "\n".join(f"  {'all' if len(roles) == 3 else '/'.join(roles):17} {name:16} {text}" for name, (roles, _, text, _) in ACTIONS.items())
    parser = argparse.ArgumentParser(prog="act.py", epilog=f"actions:\n{listing}",
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("role", choices=("lead", "implementer", "reviewer"))
    actions = parser.add_subparsers(dest="action", required=True, metavar="ACTION")
    for name, (_, _, text, options) in ACTIONS.items():
        action = actions.add_parser(name, description=text)
        if name != "create":
            action.add_argument("number", type=int, help="Issue or pull request")
        for flag, settings in options:
            action.add_argument(flag, **settings)
    args = parser.parse_args(arguments)
    roles = ACTIONS[args.action][0]
    if args.role not in roles:
        parser.error(f"{args.action} is done by the {' or '.join(roles)}, not the {args.role}")
    return args


def main(arguments=None):
    args = parse(arguments)
    try:
        verify_checkout(Path.cwd())
        print(f"GitHub repository: {REPO} ({args.role})", file=sys.stderr, flush=True)
        number, status = ACTIONS[args.action][1](args)
    except (OSError, Refused, RuntimeError, ValueError, subprocess.SubprocessError) as error:
        print(f"act: {args.action} stopped: {error}", file=sys.stderr)
        return 1
    # GitHub redirects between both forms when a comment, block or unblock was on the other kind.
    on_issue = args.action in {"create", "ready", "claim", "comment", "block", "unblock", "cancel", "stop"}
    print(json.dumps({"action": args.action, "number": number, "status": status,
                      "url": f"https://github.com/{REPO}/{'issues' if on_issue else 'pull'}/{number}"}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
