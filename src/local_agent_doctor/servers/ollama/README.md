# ollama

Adapter for Ollama. Checks the three API surfaces, noting the Anthropic subset (no `tool_choice`, no `count_tokens`) and the non-stateful Responses API. Contract: [adapters.md](../../../../docs/specs/adapters.md#per-server-v01).

Context length defaults depend on VRAM; the adapter must record the allocated context ([technical-servers-tool-calling.md](../../../../docs/research/technical-servers-tool-calling.md#ollama)).
