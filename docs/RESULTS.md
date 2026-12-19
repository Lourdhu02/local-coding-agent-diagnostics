# Results table policy

**Status: Planned.** There is no results table yet and no row has been measured. This page sets the rules before the first row is published.

## What a row is

One row is one setup with one agent: model, quant, model server, API surface, agent and hardware. Its cells show pass counts per action group (for example 8 of 9), coloured as a heatmap; "n/s" marks an action the agent does not support. Each row links to its raw result file, its full metadata and the likely fixes found for it. Columns are defined in [results-format.md](specs/results-format.md#public-table-schema).

The API surface is a column because each agent reaches the server through a different endpoint family (Anthropic Messages, OpenAI Responses, OpenAI Chat Completions), and a failure can sit in the server's conversion code rather than in the model ([technical-servers-tool-calling.md](research/technical-servers-tool-calling.md)).

The first table is planned at about 8 models, 2 or 3 quants, 2 servers (vLLM and llama.cpp) and 3 agents, measured on the maintainer's two DGX Spark machines. Published files live under [results/](../results/README.md).

## What a row is not

- Claude Code rows use non-Claude models through a local endpoint, which Anthropic does not support [V] https://code.claude.com/docs/en/llm-gateway. A row says how this configuration behaved, not how Claude Code behaves with Claude models.
- A row is not a model ranking. Small tasks test the tool-calling path, not coding skill.
- Runs made with `--sandbox none` are not accepted ([ADR 0008](adr/0008-container-sandbox-per-task-run.md)).

## Required metadata

Every row must carry the full metadata listed in [METHODOLOGY.md](METHODOLOGY.md#what-every-run-must-record), the task suite version and the tool version. Missing fields mean the row is not accepted. Rows from different task suite versions are never shown in the same column.

## Reproduction rule

No row enters the main table on one run alone.

- **Maintainer rows** are accepted after the full suite has been run at least twice, on separate days or after a server restart, with consistent counts.
- **Community rows** are accepted when a second run with the same versions and settings agrees: either the maintainer reproduces it on comparable hardware, or a second, independent submitter does.
- Until then, a submission appears in a separate "Submitted, not reproduced" list with its submitter and date, or not at all if it lacks metadata.

"Agrees" means the counts fall within the spread allowed in [METHODOLOGY.md](METHODOLOGY.md#repeats-and-variance).

## Community submissions

Submissions use the "Result submission" issue form and attach the raw result file the tool writes. The maintainer:

1. checks the metadata is complete and the result file matches the issue,
2. checks the file contains no keys, hostnames or personal paths,
3. labels it `area/results` and `status/needs-info` or `status/accepted`,
4. tries to reproduce it, or waits for an independent second run,
5. adds the row and credits the submitter by the name they chose.

Submissions run on hardware other than DGX Spark are especially welcome. By submitting, you agree the result data is published under the repository's licence.

## Corrections and retractions

- Anyone can challenge a row by opening an issue that links the row and explains the problem.
- A **correction** (wrong metadata, a scoring bug) updates the row and adds a dated note under it saying what changed and why.
- A **retraction** (the row cannot be reproduced, or was run with the wrong settings) removes the row from the main table. It stays in a "Retracted" list with the date and reason. Rows are never silently deleted.
- If a scoring bug affects many rows, all affected rows are re-scored from their raw files, and the changelog says which rows changed.

## Age of results

New models and server versions arrive weekly. Each row shows the date it was run and the server and agent versions used. A row is not re-labelled as current when newer versions appear; it shows the versions it was run with. Re-runs replace a row only when they are reproduced.

## How a likely fix is worded

A fix is suggested only when a server check (probe) found a problem that explains the failure. A failure caused by an open agent issue, such as Codex MCP tools on non-OpenAI providers, links the upstream issue instead of suggesting a server change.

- State the observed symptom, the check that found the cause, and the suggested change, in that order.
- Call it a **likely fix** until a re-run with the change has passed. Only then call it a **confirmed fix**, and link that run.
- Name the setting, not a vendor recommendation: for example, "The server returned tool calls as plain text, and the tool-call parser check found no parser enabled. Likely fix: enable the tool-call parser that matches this model family in the server's launch flags."
- Never claim a fix will make a model pass every task.
