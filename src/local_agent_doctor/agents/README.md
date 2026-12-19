# agents

Implements the agent adapter contract in [adapters.md](../../../docs/specs/adapters.md#agent-adapter). Facts behind it: [technical-agents-headless.md](../../../docs/research/technical-agents-headless.md).

| Folder | Agent | Status |
|---|---|---|
| [claude_code/](claude_code/README.md) | Claude Code | Planned for v0.1 |
| [opencode/](opencode/README.md) | OpenCode | Planned for v0.1 |
| [codex/](codex/README.md) | Codex | Planned for v0.1, conditional ([ADR 0007](../../../docs/adr/0007-agents-supported-in-v0-1.md)) |

Will also hold: the shared adapter interface and the normalised event log types from [results-format.md](../../../docs/specs/results-format.md#normalised-event-log).

Rules:

- One folder per agent, named after the agent in lower case with underscores.
- Adding an agent needs an issue using the agent request form and recorded transcripts for the golden tests ([TESTING.md](../../../docs/TESTING.md)).
- Adapters never read or write the user's global agent configuration.
