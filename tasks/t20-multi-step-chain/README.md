# t20-multi-step-chain

**Status: Planned.** Specified in [task-suite.md](../../docs/specs/task-suite.md#t20-multi-step-chain). Suite version 0.1.0.

| Item | Value |
|---|---|
| Action group | Chain several steps |
| Goal | Follow eight dependent reads, then write the value |
| Pass condition | answer.txt holds the final value |
| Failure categories it detects | malformed-tool-call, tool-call-as-text, empty-response, timeout |

## What will go in this folder

- `fixture/`: the starting workspace, copied fresh for every task run. No agent configuration files.
- `prompt.md`: the prompt, identical for every agent.
- `task.yaml`: id, group, time limit, turn limit, whether an MCP test server or sub-agents are needed.
- `checker`: the deterministic check of the final workspace and event log.
- `expected/`: one known-correct workspace and one known-wrong workspace per failure it detects, used by fixture tests ([TESTING.md](../../docs/TESTING.md#fixture-tests)).

Changing anything here bumps the suite version ([RELEASES.md](../../docs/RELEASES.md#task-suite-version)).
