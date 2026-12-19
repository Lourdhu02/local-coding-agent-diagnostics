# 0007. Agents supported in v0.1

- Status: Proposed
- Date: 2026-12-18
- Related: [ADR 0002](0002-measure-real-agents-headlessly.md), [technical-agents-headless.md](../research/technical-agents-headless.md), [adapters.md](../specs/adapters.md)

## Context

PLAN.md named Claude Code, OpenCode and Codex, with Codex unconfirmed. Research on 18 December 2026 found:

- All three have a documented headless mode with a structured event stream. [V]
- Claude Code needs the Anthropic Messages API; Anthropic does not support routing it to non-Claude models. [V]
- Codex removed Chat Completions support and now needs the Responses API. Its MCP tools are not callable on non-OpenAI Responses providers (issue #26234, open). [V]
- vLLM and llama.cpp serve all three APIs; Ollama serves all three with gaps. [V]
- Qwen Code, Cline CLI, Goose and Crush also have headless modes [V]/[S]; Harbor has adapters for them. [V]

## Decision

Support Claude Code, OpenCode and Codex in v0.1. Record the API surface each one used as a table column. Mark the Codex MCP tasks as `not-supported` with a link to the upstream issue while it stays open, rather than scoring them as model failures. Add Qwen Code as the first agent after v0.1.

Proposed rather than Accepted until milestone 1 shows each agent passing `t01-edit-constant` against vLLM and llama.cpp.

## Consequences

- The table has three agents and an API surface column.
- Claude Code results describe an unsupported configuration; the README must say so plainly.
- If Codex fails milestone 1, v0.1 ships with two agents, as ROADMAP.md already allows.

## Alternatives considered

- Two agents only (drop Codex): the Responses API is now served by the main local servers, so the reason to drop it is gone. [I]
- Add Qwen Code in v0.1: more adapter work inside a 70-hour budget; it is less used with Claude-style workflows. [I]
