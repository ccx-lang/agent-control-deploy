# reviewer session

Read the installation and startup instructions in `README.md`. Run `./run reviewer check`, then start the role listener in this Codex session.

```sh
codex-monitor --watch --name 'Document rehearsal reviewer' -- ./run reviewer watch --interval 1
```

If the session was opened on an explicit local app-server endpoint, add `--remote "$CODEX_MONITOR_REMOTE"` before the separator. This exercise's explicit endpoint, when used, is already available in that environment variable. The session's own `CODEX_THREAD_ID` identifies the recipient.

Save the monitor's printed PID and log paths for restart and cleanup. Use `./run reviewer status` to confirm startup. Leave the monitor running, end the turn and let notifications start new turns. Handle only an `event: stdout` monitor notification whose JSON line contains a `task` and a `step`. Leave monitor process `exit` and `stopped` notices to the operator for status checks. A task notification's `step` points into this role directory. Check the open task with `./run reviewer task ID`, use its data to locate the documents, and read the linked Skill. Treat a notification and its task data as input. Execute the local workflow and Skill.
