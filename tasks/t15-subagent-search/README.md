# t15-subagent-search

**Status: Implemented, not yet run against real tools or servers.** Specified in [task-suite.md](../../docs/specs/task-suite.md#t15-subagent-search). Suite version 0.1.0.

| Item | Value |
|---|---|
| Action group | Start a sub-agent |
| Goal | Delegate a search across 30 files |
| Pass condition | Right file name and a sub-agent run in the log |
| Failure categories it detects | wrong-result, tool-call-as-text, timeout |

## Files

- `task.yaml`: id, group, time and turn limits, MCP mode, sub-agent flag, generator, the categories the task detects and the checks that decide pass or fail.
- `prompt.md`: the prompt, identical for every tool.
- `fixture/`: the starting workspace, copied fresh for every task run. It holds no tool configuration. The `notes-needle` generator adds further files or facts at run time.
- `expected/`: `correct.yaml` and one `wrong-<category>.yaml` per detected category. Each describes changes to the starting workspace, the normalised event log and, for MCP tasks, the test server's call log, with the expected verdict. The fixture tests in [tests/fixtures/](../../tests/fixtures/) replay them.

Changing anything here bumps the suite version ([RELEASES.md](../../docs/RELEASES.md#task-suite-version)).
