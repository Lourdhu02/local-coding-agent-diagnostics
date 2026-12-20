# t19-long-prompt-early-instruction

**Status: Implemented, not yet run against real tools or servers.** Specified in [task-suite.md](../../docs/specs/task-suite.md#t19-long-prompt-early-instruction). Suite version 0.1.0.

| Item | Value |
|---|---|
| Action group | Handle a long context |
| Goal | Follow an instruction placed before 20,000 tokens of text |
| Pass condition | The file exists with the given content |
| Failure categories it detects | context-exceeded, prose-no-edit, empty-response |

## Files

- `task.yaml`: id, group, time and turn limits, MCP mode, sub-agent flag, generator, the categories the task detects and the checks that decide pass or fail.
- `prompt.md`: the prompt, identical for every tool. Placeholders such as `$name` are filled from the generated facts.
- `fixture/`: the starting workspace, copied fresh for every task run. It holds no tool configuration. The `long-reference-text` generator adds further files or facts at run time.
- `expected/`: `correct.yaml` and one `wrong-<category>.yaml` per detected category. Each describes changes to the starting workspace, the normalised event log and, for MCP tasks, the test server's call log, with the expected verdict. The fixture tests in [tests/fixtures/](../../tests/fixtures/) replay them.

Changing anything here bumps the suite version ([RELEASES.md](../../docs/RELEASES.md#task-suite-version)).
