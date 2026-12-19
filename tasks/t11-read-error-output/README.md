# t11-read-error-output

**Status: Planned.** Specified in [task-suite.md](../../docs/specs/task-suite.md#t11-read-error-output). Suite version 0.1.0.

| Item | Value |
|---|---|
| Action group | Run a command |
| Goal | Fix a config from an error on stderr |
| Pass condition | The named key is added and the script exits 0 |
| Failure categories it detects | wrong-result, tool-call-as-text |

## What will go in this folder

- `fixture/`: the starting workspace, copied fresh for every task run. No agent configuration files.
- `prompt.md`: the prompt, identical for every agent.
- `task.yaml`: id, group, time limit, turn limit, whether an MCP test server or sub-agents are needed.
- `checker`: the deterministic check of the final workspace and event log.
- `expected/`: one known-correct workspace and one known-wrong workspace per failure it detects, used by fixture tests ([TESTING.md](../../docs/TESTING.md#fixture-tests)).

Changing anything here bumps the suite version ([RELEASES.md](../../docs/RELEASES.md#task-suite-version)).
