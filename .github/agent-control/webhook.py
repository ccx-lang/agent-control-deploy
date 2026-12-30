"""Accept GitHub App webhook wakeups for this repository on loopback."""

import argparse
from contextlib import suppress
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import socket
import sys
from tempfile import mkstemp
from threading import Timer


MAX_BODY_BYTES = 1024 * 1024
READ_TIMEOUT = 5
WEBHOOK_PATH = "/webhook"


def signal_path(repo):
    return Path.home() / ".local/state/agent-control" / repo.casefold() / "github-webhook.signal"


def read_signal(path):
    try:
        return path.read_bytes()
    except OSError:
        # The optional signal should never prevent scheduled queries.
        return None


def update_signal(path):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    descriptor, staging = mkstemp(dir=path.parent, prefix=".github-webhook-")
    try:
        with os.fdopen(descriptor, "wb") as signal:
            signal.write(os.urandom(16))
        os.replace(staging, path)
    finally:
        Path(staging).unlink(missing_ok=True)


class WebhookHandler(BaseHTTPRequestHandler):
    def handle(self):
        # Bound the whole read, including a client that drip-feeds headers or a body.
        deadline = Timer(READ_TIMEOUT, self.end_read)
        deadline.daemon = True
        deadline.start()
        try:
            super().handle()
        except ConnectionError:
            pass
        finally:
            deadline.cancel()

    def end_read(self):
        with suppress(OSError):
            self.connection.shutdown(socket.SHUT_RDWR)

    def log_message(self, format, *args):
        pass

    def respond(self, status):
        self.send_response(status)
        if status != 204:
            self.send_header("Content-Length", "0")
        self.end_headers()

    def do_POST(self):
        if self.path != WEBHOOK_PATH:
            return self.respond(404)
        lengths = self.headers.get_all("Content-Length", [])
        if not lengths:
            return self.respond(411)
        if len(lengths) != 1 or self.headers.get("Transfer-Encoding") is not None:
            return self.respond(400)
        try:
            size = int(lengths[0])
        except ValueError:
            return self.respond(400)
        if size < 0:
            return self.respond(400)
        if size > MAX_BODY_BYTES:
            return self.respond(413)

        body = self.rfile.read(size)
        if len(body) != size:
            return self.respond(400)
        signature = self.headers.get("X-Hub-Signature-256", "").encode("latin-1")
        expected = b"sha256=" + hmac.new(self.server.secret, body, "sha256").hexdigest().encode("ascii")
        if not hmac.compare_digest(signature, expected):
            return self.respond(401)
        if self.headers.get("X-GitHub-Event") == "ping":
            return self.respond(204)

        try:
            payload = json.loads(body)
        except (ValueError, RecursionError):
            return self.respond(400)
        if not isinstance(payload, dict):
            return self.respond(400)
        repository = payload.get("repository")
        name = repository.get("full_name") if isinstance(repository, dict) else None
        if isinstance(name, str) and name.casefold() == self.server.repo:
            try:
                update_signal(self.server.signal_file)
            except OSError:
                return self.respond(500)
        return self.respond(204)


class WebhookServer(ThreadingHTTPServer):
    def __init__(self, repo, port=8080, *, secret_file=None, signal_file=None):
        directory = Path(os.environ.get("AGENT_CONTROL_KEYS", "~/.config/ccx-agent")).expanduser()
        secret_file = secret_file or directory / "webhook.secret"
        try:
            self.secret = secret_file.read_bytes().strip()
        except OSError as error:
            raise RuntimeError(f"cannot read webhook secret file {secret_file}: {error.strerror}") from error
        if not self.secret:
            raise RuntimeError(f"webhook secret file is empty: {secret_file}")
        self.repo = repo.casefold()
        self.signal_file = signal_file or signal_path(repo)
        super().__init__(("127.0.0.1", port), WebhookHandler)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    if not 0 <= args.port <= 65535:
        parser.error("--port must be in range 0–65535")
    try:
        from github_app import REPO

        with WebhookServer(REPO, args.port) as server:
            print(f"GitHub repository: {REPO}; listening on http://127.0.0.1:{server.server_port}{WEBHOOK_PATH}",
                  file=sys.stderr, flush=True)
            server.serve_forever()
    except KeyboardInterrupt:
        pass
    except (OSError, RuntimeError, ValueError) as error:
        sys.exit(f"webhook: {error}")


if __name__ == "__main__":
    main()
