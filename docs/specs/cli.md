# CLI spec

**Status: Draft, v0.1.** Command name `local-agent-doctor` is Proposed ([ADR 0009](../adr/0009-package-name-local-agent-doctor.md)). Commands, options and exit codes become part of the public contract at v0.1.0 ([RELEASES.md](../RELEASES.md#versioning)).

Planned install, one line: `uv tool install local-agent-doctor` (planned, not available).

## Commands

| Command | What it does | Writes |
|---|---|---|
| `probe` | Sends probes to the server address and prints findings with likely fixes. No agent runs | Probe record in the store |
| `agents` | Lists supported agents found on the machine or in the container image, with versions | Nothing |
| `tasks` | Lists tasks with their group, limits and suite version | Nothing |
| `run` | Probes the server, then runs the selected tasks for the selected agents, with repeats | Run record, outcomes and transcripts in the store; prints a summary |
| `report` | Builds a local HTML report for one run or several | HTML file |
| `export` | Writes a result file for one run, with secrets and personal paths removed | Result file |
| `import` | Reads a result file into the local store for reproduction or table building | Rows in the store |
| `table` | Builds the public table page and its data from accepted runs | Files under `results/` |

Planned example, one line: `local-agent-doctor run --server http://127.0.0.1:8000 --agent claude-code --agent opencode` (planned).

## Common options

| Option | Commands | Meaning | Default |
|---|---|---|---|
| `--server URL` | probe, run | Model server base address, without an API path | required |
| `--server-kind NAME` | probe, run | `vllm`, `llama-cpp`, `ollama`, `lm-studio`, `sglang` or `other` | detected from the server, else `other` |
| `--model NAME` | probe, run | Model name as the server knows it | the only model listed, else required |
| `--setup FILE` | probe, run | YAML file with server launch flags, quant details and hardware fields that cannot be read from the server | none; missing fields are asked for or left empty and the run is marked incomplete |
| `--store PATH` | all except agents, tasks | SQLite store | a file in the user data folder |
| `--quiet`, `--verbose` | all | Less or more output | normal |
| `--json` | all | Machine-readable output on stdout | off |

## `run` options

| Option | Meaning | Default |
|---|---|---|
| `--agent NAME` | `claude-code`, `opencode` or `codex`; repeatable | every supported agent found |
| `--task ID` | Task id or group name; repeatable | all tasks |
| `--repeats N` | Runs per task per agent | 3 |
| `--time-limit SECONDS` | Per task run | 600 |
| `--sandbox MODE` | `container` or `none` | `container` |
| `--image REF` | Agent container image | the pinned image for this tool version |
| `--keep-workspaces` | Keep task workspaces for inspection | off |
| `--seed N` | Seed for task fixtures that vary per run and, where the server supports it, sampling | random, recorded |
| `--sampling KEY=VALUE` | Temperature, top_p, top_k, max tokens; repeatable | server defaults, recorded |

`--sandbox none` prints a warning before starting and marks the run `unsandboxed`. Unsandboxed runs are not accepted into the public table.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Command completed; for `run`, every judged task passed or was not supported |
| 1 | `run` completed and at least one task failed |
| 2 | Usage or configuration error (bad option, unreadable setup file) |
| 3 | Server unreachable, or no API surface needed by any selected agent was found |
| 4 | No selected agent could be started (not installed, image missing) |
| 5 | Sandbox could not be created (container runtime missing or failed) |
| 6 | Run completed but some task runs ended in `error`, so the run cannot be judged in full |
| 130 | Interrupted; partial results are stored and marked incomplete |

When both failures and errors occur, the exit code is 6.

## Outputs

- **Terminal summary:** one line per agent and task with counts, for example "t03 claude-code 1 of 3 pass, 2 fail: bad-arguments". Then likely fixes, worded as in [RESULTS.md](../RESULTS.md#how-a-likely-fix-is-worded).
- **JSON (`--json`):** the same summary as one JSON document, using field names from [results-format.md](results-format.md).
- **Store:** every run, task outcome, normalised event log and probe finding, as in [results-format.md](results-format.md).
- **Result file:** described in [results-format.md](results-format.md#result-file).
- **Report:** a static HTML file. All model output in it is escaped ([SECURITY.md](../../SECURITY.md)).

## Privacy rules for all outputs

- API keys and tokens never appear in any output.
- `export` replaces hostnames, user names and absolute paths with placeholders and lists what it replaced.
- No output is sent anywhere by the tool. Submitting a result file is a manual step.
