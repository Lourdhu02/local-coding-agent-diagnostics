# t15-subagent-search

**Status: Planned.** Specified in [task-suite.md](../../docs/specs/task-suite.md#t15-subagent-search). Suite version 0.1.0.

| Item | Value |
|---|---|
| Action group | Start a sub-agent |
| Goal | Delegate a search across 30 files |
| Pass condition | Right file name and a sub-agent run in the log |
| Failure categories it detects | wrong-result, tool-call-as-text, timeout |

## What will go in this folder

- `fixture/`: the starting workspace, copied fresh for every task run. No agent configuration files.
- `prompt.md`: the prompt, identical for every agent.
- `task.yaml`: id, group, time limit, turn limit, whether an MCP test server or sub-agents are needed.
- `checker`: the deterministic check of the final workspace and event log.
- `expected/`: one known-correct workspace and one known-wrong workspace per failure it detects, used by fixture tests ([TESTING.md](../../docs/TESTING.md#fixture-tests)).

Changing anything here bumps the suite version ([RELEASES.md](../../docs/RELEASES.md#task-suite-version)).
