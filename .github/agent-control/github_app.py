"""Act on GitHub as a collaboration role's GitHub App.

    python3 .github/agent-control/github_app.py ROLE COMMAND [ARG ...]

runs COMMAND, for example `gh` or `git`, with a one-hour installation token of the role's App that
covers only the repository selected by the checkout's Git origin. The token reaches the command through its environment and is never
printed or saved. Private keys stay outside the repository, in AGENT_CONTROL_KEYS
(default: ~/.config/ccx-agent), as one SLUG.*.pem file per App.
"""

import base64
from datetime import datetime
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen


CONFIG = Path(__file__).resolve().with_name("apps.json")
ROLES = ("lead", "implementer", "reviewer")
REPOSITORY = r"[a-zA-Z0-9-]+/[a-zA-Z0-9_.-]+"
GITHUB_ORIGIN = re.compile(rf"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)({REPOSITORY})/?")
RENEW_BEFORE = 600
ISSUE_WORK_LABEL = "status:in-progress"
PULL_WORK_LABEL = "status:changes"
tokens = {}


def load_apps():
    try:
        apps = json.loads(CONFIG.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ValueError(f"read {CONFIG}: {error}; configure the role Apps in apps.json") from error
    if not isinstance(apps, dict) or set(apps) != set(ROLES):
        raise ValueError(f"{CONFIG}: fill in lead, implementer and reviewer")
    for role, app in apps.items():
        if not isinstance(app, dict) or not isinstance(app.get("client_id"), str) or not app["client_id"].strip():
            raise ValueError(f"{CONFIG}: set {role}.client_id to the App's Client ID")
        if not isinstance(app.get("slug"), str) or not re.fullmatch(r"[a-zA-Z0-9-]+", app["slug"]):
            raise ValueError(f"{CONFIG}: set {role}.slug to the App's GitHub slug")
    slugs = {app["slug"].casefold() for app in apps.values()}
    clients = {app["client_id"] for app in apps.values()}
    if len(slugs) != len(ROLES) or len(clients) != len(ROLES):
        raise ValueError(f"{CONFIG}: give each role a different GitHub App")
    return apps


def git_environment():
    # A Git hook can inherit repository paths and config overrides for another checkout.
    return {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}


def checkout_repository(directory):
    """Read the local Git origin without contacting its remote."""
    repositories = set()
    for options in ((), ("--push",)):
        direction = "push" if options else "fetch"
        try:
            result = subprocess.run(["git", "-C", str(directory), "remote", "get-url", *options, "--all", "origin"],
                                    capture_output=True, text=True, timeout=5, env={**git_environment(), "LC_ALL": "C"})
        except (OSError, subprocess.SubprocessError) as error:
            raise ValueError(f"cannot check Git origin for {directory}; check that Git and the checkout are available") from error
        if result.returncode or not result.stdout.strip():
            raise ValueError(f"no Git origin {direction} URL for {directory}; clone the target GitHub repository "
                             "or set origin to its HTTPS or SSH URL")
        for url in result.stdout.splitlines():
            match = GITHUB_ORIGIN.fullmatch(url)
            repo = match[1].removesuffix(".git").casefold() if match else ""
            if not re.fullmatch(REPOSITORY, repo) or repo.endswith(("/.", "/..")):
                raise ValueError(f"Git origin {direction} for {directory}: set origin to "
                                 "https://github.com/OWNER/REPO.git or git@github.com:OWNER/REPO.git; "
                                 "SSH host aliases are unsupported")
            repositories.add(repo)
        if len(repositories) != 1:
            raise ValueError(f"Git origin {direction} for {directory} names different repositories: "
                             f"{', '.join(sorted(repositories))}; set all origin URLs to the same GitHub repository")
    return repositories.pop()


try:
    REPO = checkout_repository(CONFIG.parent)
    selected = os.environ.get("AGENT_CONTROL_REPO")
    if selected is not None and selected.casefold() != REPO:
        raise ValueError(f"AGENT_CONTROL_REPO disagrees with Git origin {REPO}; unset it and run in the intended checkout")
    APPS = load_apps()
except ValueError as error:
    if __name__ == "__main__":
        sys.exit(f"github_app: {error}")
    raise


def verify_checkout(directory):
    actual = checkout_repository(directory)
    if actual != REPO:
        raise ValueError(f"Git origin for {directory} is {actual}; run from the checkout for {REPO}")


def login(role):
    return f"{APPS[role]['slug']}[bot]"


def withdrawal_label(item, *, implementer=None):
    if "pull_request" not in item:
        return ISSUE_WORK_LABEL
    if (item.get("user") or {}).get("login") == (implementer or login("implementer")):
        return PULL_WORK_LABEL
    return None


def awaiting_stop(item, *, implementer=None):
    label = withdrawal_label(item, implementer=implementer)
    statuses = [entry["name"] for entry in item["labels"] if entry["name"].startswith("status:")]
    if item.get("state") != "closed" or label is None or statuses != [label]:
        return False
    if "pull_request" in item:
        pull = item["pull_request"]
        return "merged_at" in pull and pull["merged_at"] is None
    return item.get("state_reason") == "not_planned"


def private_key(role):
    directory = Path(os.environ.get("AGENT_CONTROL_KEYS", "~/.config/ccx-agent")).expanduser()
    keys = sorted(directory.glob(f"{APPS[role]['slug']}.*pem"))
    if len(keys) != 1:
        raise RuntimeError(f"expected one {APPS[role]['slug']}.*pem in {directory}, found {len(keys)}")
    return keys[0]


def encode(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=")


def app_jwt(role, now):
    claims = {"iat": int(now) - 60, "exp": int(now) + 300, "iss": APPS[role]["client_id"]}
    unsigned = encode(b'{"alg":"RS256","typ":"JWT"}') + b"." + encode(json.dumps(claims).encode())
    result = subprocess.run(["openssl", "dgst", "-sha256", "-sign", str(private_key(role))],
                            input=unsigned, capture_output=True, timeout=10)
    if result.returncode:
        raise RuntimeError(f"openssl cannot sign with {private_key(role)}")
    return (unsigned + b"." + encode(result.stdout)).decode()


def request(method, path, jwt, body=None):
    headers = {"Authorization": f"Bearer {jwt}", "Accept": "application/vnd.github+json",
               "Content-Type": "application/json", "User-Agent": "agent-control"}
    data = None if body is None else json.dumps(body).encode()
    try:
        with urlopen(Request(f"https://api.github.com/{path}", data, headers, method=method), timeout=30) as response:
            return json.load(response)
    except HTTPError as error:
        raise RuntimeError(f"GitHub {method} {path} returned {error.code}; check the App's client ID, "
                           f"private key and installation on {REPO}") from error


def installation_token(role):
    """Return a token of the role's App for REPO, renewed before it expires."""
    now = time.time()
    token, expires = tokens.get(role, (None, 0))
    if expires - now < RENEW_BEFORE:
        jwt = app_jwt(role, now)
        installation = request("GET", f"repos/{REPO}/installation", jwt)["id"]
        issued = request("POST", f"app/installations/{installation}/access_tokens", jwt,
                         {"repositories": [REPO.split("/", 1)[1]]})
        token = issued["token"]
        expires = datetime.fromisoformat(issued["expires_at"].replace("Z", "+00:00")).timestamp()
        tokens[role] = token, expires
    return token


def environment(role):
    """The current environment, with gh and git over HTTPS or SSH remotes acting as the role's App."""
    # An empty helper drops the user's own credential helpers for this command.
    config = (
        ("credential.https://github.com.helper", ""),
        ("credential.https://github.com.helper",
         '!f() { test "$1" = get && echo username=x-access-token && echo "password=$GH_TOKEN"; }; f'),
        ("url.https://github.com/.insteadOf", "git@github.com:"),
        ("url.https://github.com/.insteadOf", "ssh://git@github.com/"),
    )
    values = {**git_environment(), "GH_TOKEN": installation_token(role), "GH_HOST": "github.com", "GH_REPO": REPO,
              "GH_PROMPT_DISABLED": "1", "GIT_TERMINAL_PROMPT": "0", "GIT_SSH_COMMAND": "false", "GIT_CONFIG_COUNT": str(len(config))}
    for index, (key, value) in enumerate(config):
        values[f"GIT_CONFIG_KEY_{index}"] = key
        values[f"GIT_CONFIG_VALUE_{index}"] = value
    return values


def main(arguments):
    if len(arguments) < 2 or arguments[0] not in APPS:
        sys.exit(f"usage: github_app.py {{{','.join(APPS)}}} COMMAND [ARG ...]")
    role, *command = arguments
    try:
        verify_checkout(Path.cwd())
        print(f"GitHub repository: {REPO} ({role})", file=sys.stderr, flush=True)
        os.execvpe(command[0], command, environment(role))
    except (OSError, RuntimeError, ValueError) as error:
        sys.exit(f"github_app: {error}")


if __name__ == "__main__":
    main(sys.argv[1:])
