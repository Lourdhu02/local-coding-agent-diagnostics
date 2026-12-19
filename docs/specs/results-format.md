# Results data format

**Status: Draft, schema version 0.1.** The result file format and the store schema are part of the public contract ([RELEASES.md](../RELEASES.md#versioning)). Field lists follow [METHODOLOGY.md](../METHODOLOGY.md#what-every-run-must-record).

## Entities

| Entity | One per | Holds |
|---|---|---|
| Setup | Model, quant, server, launch flags, hardware and system | Everything that defines a table row except the agent |
| Run | One invocation of `run` | Tool version, suite version, setup, agents, repeats, limits, sandbox mode, dates |
| Task outcome | Task x agent x repeat | Outcome, failure category, duration, turns, event log reference |
| Event log | Task outcome | The agent's events normalised into one format (below) |
| Probe finding | Probe x run | Check name, result, evidence, likely fix |

## Run record fields

| Field | Type | Required | Notes |
|---|---|---|---|
| `schema_version` | text | yes | "0.1" |
| `run_id` | text | yes | Random identifier |
| `tool_version` | text | yes | |
| `suite_version` | text | yes | From [task-suite.md](task-suite.md) |
| `started_at`, `finished_at` | UTC timestamp | yes | |
| `status` | `complete`, `incomplete` | yes | |
| `sandbox` | `container`, `none` | yes | |
| `agent_image` | text | if container | Image reference with digest |
| `repeats` | integer | yes | |
| `time_limit_s`, `turn_limit` | integer | yes | Turn limit empty if the agent has none |
| `seed` | integer | yes | |
| `sampling` | object | yes | temperature, top_p, top_k, max_tokens, seed; empty values mean server default |
| `setup_id` | text | yes | Reference to the setup |
| `submitter` | text | no | Name for credit, chosen by the submitter |

## Setup fields

| Group | Fields | Source |
|---|---|---|
| Model | `model_name`, `model_repo`, `model_revision` | Server and setup file |
| Quant | `quant_format`, `quant_bits`, `quant_producer` | Setup file |
| Server | `server_kind`, `server_version`, `server_image`, `server_image_digest`, `launch_flags` (tool-call parser, reasoning parser, chat template, context length, slots, speculative decoding, prefix caching, KV cache type, parallelism) | Probes where possible, else setup file |
| Hardware | `machine`, `accelerator`, `memory_gb`, `units`, `interconnect`, `driver_version`, `cuda_version` | Setup file or standard OS information |
| System | `os_name`, `os_version`, `kernel_version`, `dgx_os_version` | OS information or setup file |

Launch flags cannot be read from most servers ([technical-servers-tool-calling.md](../research/technical-servers-tool-calling.md#what-a-probe-can-read-without-an-agent)), so a setup without them is stored but marked `incomplete` and kept out of the main table.

## Task outcome fields

| Field | Type | Notes |
|---|---|---|
| `task_id` | text | For example `t03-edit-path-with-spaces` |
| `agent` | text | `claude-code`, `opencode`, `codex` |
| `agent_version` | text | |
| `api_surface` | `anthropic-messages`, `openai-responses`, `openai-chat` | The endpoint family the agent used |
| `repeat` | integer | 1-based |
| `outcome` | `pass`, `fail`, `error`, `not-supported` | |
| `category` | text | Required when `outcome` is `fail` or `error`; values in [METHODOLOGY.md](../METHODOLOGY.md#failure-categories) |
| `category_evidence` | text | One line saying what in the event log or workspace led to the category |
| `duration_s` | number | |
| `turns` | integer | Empty if unknown |
| `tool_calls` | integer | Structured tool calls seen in the event log |
| `exit_code` | integer | Agent process exit code |
| `event_log_ref` | text | Path inside the result file |

## Normalised event log

One JSON object per line. Adapters map each agent's own stream ([adapters.md](adapters.md)) to these event kinds:

| Kind | Fields |
|---|---|
| `start` | agent, version, model, api_surface |
| `assistant_text` | text (truncated to a set length) |
| `tool_call` | tool name, arguments (secrets removed), call id, sub-agent id if any |
| `tool_result` | call id, status, short output |
| `command` | command line, exit code |
| `file_change` | path relative to the workspace, kind (create, modify, delete) |
| `subagent_start`, `subagent_end` | sub-agent id |
| `api_error` | HTTP status, error type, short message |
| `end` | reason (finished, limit, crash), final text |

## Result file

- One compressed archive per run: the run record, setup, task outcomes, event logs and probe findings, each as JSON or JSON Lines.
- File name pattern: `<date>_<model>_<quant>_<server>_<run_id>`, lower case, hyphens only.
- Contains a manifest listing what `export` replaced (hostnames, user names, paths).
- Never contains API keys, environment dumps or files from outside task workspaces.

## SQLite store

Tables mirror the entities: `setups`, `runs`, `task_outcomes`, `probe_findings`, plus `schema_meta` holding the schema version. Event logs are stored as files next to the database and referenced by path. A schema change bumps `schema_version` and ships a migration ([TESTING.md](../TESTING.md#what-needs-a-regression-test)). The store is shared with vlm-object-detection-benchmark ([ADR 0004](../adr/0004-share-components-with-vlm-benchmark.md)); tables specific to this project carry no prefix, shared tables are documented there.

## Public table schema

One row per setup x agent x API surface. Columns:

| Column | Content |
|---|---|
| Model | Name linking to the model repository and revision |
| Quant | Format, bits, producer |
| Server | Kind and version |
| API surface | As above |
| Agent | Name and version |
| One column per action group | Pass count over runs, for example "8 of 9"; colour scale from the count; "n/s" for not supported |
| Main failure | Most frequent failure category, if any |
| Likely fix | Short text with a link to the probe finding |
| Run date | Date of the most recent accepted run |
| Raw data | Link to the result files under `results/` |

Rows from different suite versions never share a column ([RESULTS.md](../RESULTS.md#required-metadata)).
