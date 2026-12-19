# 0009. Package and command name: local-agent-doctor

- Status: Accepted (2026-12-19)
- Date: 2026-12-18
- Related: [launch-and-community.md](../research/launch-and-community.md#package-and-command-name), [RELEASES.md](../RELEASES.md#publishing-and-provenance)

## Context

RELEASES.md says the PyPI trusted publisher must be set up for a chosen name before the first release. The repository name is too long for a command. On 18 December 2026, `local-agent-doctor` and its form without hyphens returned 404 from the PyPI JSON API, no GitHub repository had that name, and the npm registry also returned 404. [V] `agent-doctor`, `agentprobe`, `agentcheck`, `agentfit` and `agent-triage` are taken on PyPI. [V]

## Decision

Use `local-agent-doctor` as the PyPI package name and the command name, and `local_agent_doctor` as the Python import name. Keep the repository name `local-coding-agent-diagnostics`.

Register the name on PyPI as a pending trusted publisher before the first release candidate.

## Consequences

- Install and command lines in the docs use this name, marked planned until release.
- "Doctor" is also used by tool-eval-bench and claude-code-local for their own checks. The README must state in one line how this tool differs: it runs real agents and diagnoses per action.
- If the name is taken before registration, the fallback is `coding-agent-doctor`, also free on the same date. [V]

## Alternatives considered

- `local-coding-agent-diagnostics`: free but long to type. [V]
- `toolcall-doctor`: free on PyPI, but a small repository with a related purpose already uses it. [V]
