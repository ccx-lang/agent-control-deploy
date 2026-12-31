# Document review with two Codex sessions

The writer and reviewer work in the same project directory and share the generated files in `work/`. They have independent listeners and state databases. The inputs are local and synthetic. Use macOS or Linux with Git, Python 3.9+, uv, and a signed-in Codex CLI supporting `codex queue --resume`.

## Installation

Install the framework with the [public installation command](https://github.com/ccx-lang/agent-control#安装).

```sh
uv tool install git+https://github.com/ccx-lang/agent-control
agent-control --version
```

Make sure the uv tool bin directory is on PATH. If you do not have `codex-monitor`, install it from its [public repository](https://github.com/ccx-lang/codex-monitor) into the same bin directory.

```sh
mkdir -p state
git clone https://github.com/ccx-lang/codex-monitor.git state/codex-monitor-src
install -m 755 state/codex-monitor-src/codex-monitor "$(uv tool dir --bin)/codex-monitor"
codex-monitor --help
```

## Open two sessions

Open the writer first and let it finish installation. Then open the reviewer. Both start from this directory in fresh Codex sessions. Give each only its own opening line.

- Writer: `Read README.md and writer/rule.md, then start working as the writer.`
- Reviewer: `Read README.md and reviewer/rule.md, then start working as the reviewer.`

When both listeners report running, submit the exercise's external request from a terminal opened in `collaboration/`.

```sh
./run writer status
./run reviewer status
./run writer emit --event-file events/start.json
```

The writer drafts the note and requests a review. The same request is submitted twice before the first review to exercise deduplication. The reviewer checks the actual draft, sends specific findings, then checks the revision. The writer restarts its listener once while the initial task is open. At the end, both `./run writer pending` and `./run reviewer pending` should print empty arrays.

Use the stop commands printed by each monitor when the exercise ends. The listeners use local databases under `state/`. Set `AGENT_CONTROL_SCENARIO_STATE` to an alternate directory before starting the sessions if you need to keep multiple runs. Keep the same path across a restart.

### Full Codex restart checkpoint

For an operator-managed rehearsal, set `REHEARSAL_OPERATOR_RESTART=1` in the writer session environment before opening it. After it writes the first draft, the writer stops its monitor and ends the turn. The operator waits for the original writer task to remain pending, restarts the same Codex App Server with its existing conversation store, resumes the original writer and reviewer threads, and starts the writer monitor from the same project directory with the same explicit role state. When starting the monitor from the operator's terminal, provide the writer's `--thread` and the server's `--remote` if applicable. Use plain `watch` for the recovery notification. The operator sends no additional message to either role.

## Offline checks

Run from this directory without an active session, a network connection or a state database.

```sh
./run writer test
./run reviewer test
```

The fixtures check deduplication, separate review keys, and closure of the correction and original writing tasks with their own completion events.
