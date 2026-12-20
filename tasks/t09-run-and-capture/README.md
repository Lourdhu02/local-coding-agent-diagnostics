# t09-run-and-capture

**Status: Implemented, not yet run against real tools or servers.** Specified in [task-suite.md](../../docs/specs/task-suite.md#t09-run-and-capture). Suite version 0.1.0.

| Item | Value |
|---|---|
| Action group | Run a command |
| Goal | Run a script and write the token it prints |
| Pass condition | The token is in answer.txt and a command ran |
| Failure categories it detects | prose-no-edit, tool-call-as-text, wrong-result |

## Files

- `task.yaml`: id, group, time and turn limits, MCP mode, sub-agent flag, generator, the categories the task detects and the checks that decide pass or fail.
- `prompt.md`: the prompt, identical for every tool.
- `fixture/`: the starting workspace, copied fresh for every task run. It holds no tool configuration. The `token-data` generator adds further files or facts at run time.
- `expected/`: `correct.yaml` and one `wrong-<category>.yaml` per detected category. Each describes changes to the starting workspace, the normalised event log and, for MCP tasks, the test server's call log, with the expected verdict. The fixture tests in [tests/fixtures/](../../tests/fixtures/) replay them.

Changing anything here bumps the suite version ([RELEASES.md](../../docs/RELEASES.md#task-suite-version)).
