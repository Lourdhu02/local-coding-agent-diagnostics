# t20-multi-step-chain

**Status: Implemented, not yet run against real tools or servers.** Specified in [task-suite.md](../../docs/specs/task-suite.md#t20-multi-step-chain). Suite version 0.1.0.

| Item | Value |
|---|---|
| Action group | Chain several steps |
| Goal | Follow eight dependent reads, then write the value |
| Pass condition | answer.txt holds the final value |
| Failure categories it detects | malformed-tool-call, tool-call-as-text, empty-response, timeout |

## Files

- `task.yaml`: id, group, time and turn limits, MCP mode, sub-agent flag, generator, the categories the task detects and the checks that decide pass or fail.
- `prompt.md`: the prompt, identical for every tool.
- `fixture/`: the starting workspace, copied fresh for every task run. It holds no tool configuration.
- `expected/`: `correct.yaml` and one `wrong-<category>.yaml` per detected category. Each describes changes to the starting workspace, the normalised event log and, for MCP tasks, the test server's call log, with the expected verdict. The fixture tests in [tests/fixtures/](../../tests/fixtures/) replay them.

Changing anything here bumps the suite version ([RELEASES.md](../../docs/RELEASES.md#task-suite-version)).
