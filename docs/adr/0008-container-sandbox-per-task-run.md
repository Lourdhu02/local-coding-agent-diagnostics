# 0008. One container per task run

- Status: Accepted (2026-12-19)
- Date: 2026-12-18
- Related: [SECURITY.md](../../SECURITY.md), [technical-sandboxing.md](../research/technical-sandboxing.md), [ADR 0003](0003-talk-only-to-model-server-address.md)

## Context

The tool runs agents that execute commands and edit files, driven by models nobody controls, on fixtures that may come from contributors. Each agent's own sandbox is different, and Claude Code's documentation says its Bash sandbox is not a security boundary and points to containers or virtual machines. [V] Without `--bare`, `claude -p` also runs project hooks and MCP servers with no trust prompt. [V] Harbor already runs each trial in Docker. [V]

## Decision

Run every task run in a fresh container from a pinned image that holds the agent at a recorded version. Mount only the task workspace. Attach the container to an internal network that reaches the model server and nothing else. Write agent configuration fresh into the container for each run.

Offer `--sandbox none` for platforms without a container runtime. It prints a warning, marks the run `unsandboxed`, and such runs are not accepted into the public table.

## Consequences

- Runs are equal across agents and do not touch the user's files or credentials.
- Docker or Podman becomes a requirement for normal use, which weakens the "pure Python, runs anywhere" aim of ADR 0003. ADR 0003 still holds for the model server: the tool reaches it only by address.
- Agent images must be built, pinned and updated; image digests become part of run metadata.
- Agent attempts to reach their vendor fail inside the container and must not be scored as task failures.

## Alternatives considered

- Throwaway folder on the host: unsafe with untrusted fixtures and models. [I]
- Each agent's own sandbox: unequal and, for Claude Code, documented as not a boundary. [V]
- Virtual machine per run: safest but slow for 20 tasks x 3 repeats x 3 agents. [I]
- Leave isolation to the user, as SECURITY.md first said: too easy to skip, and results would differ by how each user isolated. [I]
