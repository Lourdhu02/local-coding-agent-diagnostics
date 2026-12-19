# 0010. Evaluate Harbor as the runner before writing one

- Status: Accepted (2026-12-19)
- Date: 2026-12-18
- Related: [competitors.md](../research/competitors.md), [ARCHITECTURE.md](../ARCHITECTURE.md), [ADR 0008](0008-container-sandbox-per-task-run.md)

## Context

Harbor (8,183 stars, Apache-2.0, on PyPI as `harbor` 0.29.0) runs installed agents, including Claude Code, OpenCode and Codex, in Docker. Its agent adapters accept a custom base URL, and it ships an Ollama example. spark-evals already uses it on DGX Spark. [V] Writing a runner, container handling and three agent installers is a large part of the 70-hour budget. [I] This project's own value is the small task suite, failure categories, probes and likely fixes, and the table. [I]

## Decision

In milestone 1, before writing the runner, run `t01-edit-constant` through Harbor with each of the three agents against a local vLLM or llama.cpp server on DGX Spark. Then decide:

- If it works and exposes each agent's event stream, the `runner` and `sandbox` modules become a thin layer that writes tasks in Harbor's task format and reads its trial output.
- If it does not, write the runner as specified in [ARCHITECTURE.md](../ARCHITECTURE.md) and keep the tasks exportable to Harbor's format.

Record the outcome in a new ADR that supersedes this one.

## Consequences

- Possible large time saving and shared maintenance of agent installers with a larger project.
- Harbor becomes a dependency with its own release pace; its version joins run metadata.
- Tasks in Harbor's format can also be run by Harbor users, which helps reach.

## Alternatives considered

- Write the runner without checking: repeats work that exists. [I]
- Build the whole tool as a Harbor dataset only: loses probes, diagnosis and the one-command user flow. [I]
