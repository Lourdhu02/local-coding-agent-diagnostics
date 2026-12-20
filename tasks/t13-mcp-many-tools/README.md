# t13-mcp-many-tools

**Status: Implemented, not yet run against real tools or servers.** Specified in [task-suite.md](../../docs/specs/task-suite.md#t13-mcp-many-tools). Suite version 0.1.0.

| Item | Value |
|---|---|
| Action group | Call an MCP tool |
| Goal | Pick the right tool out of 60 |
| Pass condition | The correct tool was called and its result written |
| Failure categories it detects | tool-call-as-text, malformed-tool-call, unknown-tool, context-exceeded |

## Files

- `task.yaml`: id, group, time and turn limits, MCP mode, sub-agent flag, generator, the categories the task detects and the checks that decide pass or fail.
- `prompt.md`: the prompt, identical for every tool. Placeholders such as `$name` are filled from the generated facts.
- `fixture/`: the starting workspace, copied fresh for every task run. It holds no tool configuration. The `record-lookup` generator adds further files or facts at run time.
- `expected/`: `correct.yaml` and one `wrong-<category>.yaml` per detected category. Each describes changes to the starting workspace, the normalised event log and, for MCP tasks, the test server's call log, with the expected verdict. The fixture tests in [tests/fixtures/](../../tests/fixtures/) replay them.

Changing anything here bumps the suite version ([RELEASES.md](../../docs/RELEASES.md#task-suite-version)).
