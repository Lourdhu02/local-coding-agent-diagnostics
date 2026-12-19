# 0002. Measure real agents through their headless modes

- Status: Accepted
- Date: 2026-12-18
- Related: [PLAN.md](../../PLAN.md), [METHODOLOGY.md](../METHODOLOGY.md)

## Context

Existing tools test tool calling with imitation tools, repair calls in transit, or cover one agent or one hardware family ([PLAN.md](../../PLAN.md)). tool-eval-bench has 109 scenarios with mock tools and no real agents. [V] One write-up reports four models at 91-95% on synthetic tool calling, three of which score 0 or 1 of 14 in a real coding agent. [S] Users report the failures inside the agents they actually use: Claude Code, OpenCode and Codex.

## Decision

Run the real agent programs, unmodified, through their own headless commands: `claude -p` for Claude Code and `opencode run` for OpenCode. Codex is included only once its headless mode is confirmed to work against a local endpoint; the research assumed this and did not confirm it.

The tool does not modify, proxy or repair the traffic between agent and server.

## Consequences

- Results reflect what users see, including agent-specific prompt and tool formats.
- Agent updates can change results; agent versions must be recorded with every run.
- Each agent needs an adapter, and an agent without a headless mode cannot be supported.
- Runs are slower and need a sandboxed workspace, because the agent really runs commands and edits files ([SECURITY.md](../../SECURITY.md)).

## Alternatives considered

- Mock tools against the server's API: faster, but already done by tool-eval-bench, and the research suggests it does not predict real-agent results. [S]
- A repair proxy: forge already does this and does not measure. [V]
