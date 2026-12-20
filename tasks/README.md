# tasks

Task data for the suite specified in [docs/specs/task-suite.md](../docs/specs/task-suite.md). The code that loads it lives in [src/local_agent_doctor/tasks/](../src/local_agent_doctor/tasks/). The suite version and task order are in [suite.yaml](suite.yaml): version 0.1.0, Draft.

| Task | Group |
|---|---|
| [t01-edit-constant](t01-edit-constant/README.md) | Edit a file |
| [t02-create-file](t02-create-file/README.md) | Edit a file |
| [t03-edit-path-with-spaces](t03-edit-path-with-spaces/README.md) | Edit a file |
| [t04-edit-non-ascii](t04-edit-non-ascii/README.md) | Edit a file |
| [t05-rename-function-one-file](t05-rename-function-one-file/README.md) | Edit a file |
| [t06-rename-symbol-three-files](t06-rename-symbol-three-files/README.md) | Edit several files |
| [t07-add-field-two-files](t07-add-field-two-files/README.md) | Edit several files |
| [t08-delete-right-file](t08-delete-right-file/README.md) | Edit several files |
| [t09-run-and-capture](t09-run-and-capture/README.md) | Run a command |
| [t10-fix-failing-check](t10-fix-failing-check/README.md) | Run a command |
| [t11-read-error-output](t11-read-error-output/README.md) | Run a command |
| [t12-mcp-single-tool](t12-mcp-single-tool/README.md) | Call an MCP tool |
| [t13-mcp-many-tools](t13-mcp-many-tools/README.md) | Call an MCP tool |
| [t14-mcp-structured-arguments](t14-mcp-structured-arguments/README.md) | Call an MCP tool |
| [t15-subagent-search](t15-subagent-search/README.md) | Start a sub-agent |
| [t16-subagent-two-edits](t16-subagent-two-edits/README.md) | Start a sub-agent |
| [t17-large-workspace-needle](t17-large-workspace-needle/README.md) | Handle a long context |
| [t18-long-file-tail-edit](t18-long-file-tail-edit/README.md) | Handle a long context |
| [t19-long-prompt-early-instruction](t19-long-prompt-early-instruction/README.md) | Handle a long context |
| [t20-multi-step-chain](t20-multi-step-chain/README.md) | Chain several steps |

## Layout

| Path | Holds |
|---|---|
| `suite.yaml` | Suite version and the ordered task list |
| `tNN-*/task.yaml` | Task id, group, limits, MCP mode, sub-agent flag, generator, detected categories and checks |
| `tNN-*/prompt.md` | The prompt, identical for every tool |
| `tNN-*/fixture/` | The starting workspace |
| `tNN-*/expected/` | Known-correct and known-wrong cases replayed by the fixture tests |
| [_shared/](_shared/) | The test MCP server used by t12 to t14 |

Checks are declarative: each entry in `checks` names a check kind and its parameters, and the kinds are implemented in [src/local_agent_doctor/scoring/](../src/local_agent_doctor/scoring/). Large or seeded starting files (t09, t12, t13, t15, t17, t18 and t19) come from named generators in [src/local_agent_doctor/tasks/generators.py](../src/local_agent_doctor/tasks/generators.py), so the same seed always gives the same workspace.

## Naming rules

- Folder name: `tNN-short-hyphenated-goal`, numbered in suite order. Numbers are never reused, even after a task is removed.
- A new task gets the next free number and goes through the "Propose a task" route in [CONTRIBUTING.md](../CONTRIBUTING.md).
- Each task folder holds only its own fixture, prompt, definition, checker and expected workspaces.
- Shared test helpers, such as the test MCP server, live in `_shared/`, not inside one task.
- Fixtures are untrusted until reviewed, and must never contain agent configuration ([SECURITY.md](../SECURITY.md)).
