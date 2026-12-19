# Local Coding Agent Diagnostics: research summary

First collected 16 December 2026; checked again on 18 December 2026. The full evidence, with sources for every line below, is in [docs/research/](docs/research/README.md).

Marks: `[V]` page opened and read, `[S]` search summary only, `[W]` weak source (vendor blog, aggregator), `[I]` inference.

## The problem is real

- Tool calling breaks per model, quant, server version and server flags. In playbooks issue #89, 45 tools passed and 46 tools gave 0 of 5; the cause was later traced to speculative decoding plus prefix caching on a hybrid model, fixed in a later vLLM. [V]
- Open issues in November and December 2026 show unknown tool names dropped, prose swallowing tool calls, and empty replies when a reasoning parser keeps everything in the think block. [V]
- NVIDIA's own coding-agent troubleshooting page lists Claude Code producing prose without editing files. [V]
- A DGX Spark write-up found the Edit tool never succeeded with gpt-oss:20b under Claude Code and Ollama. [V]
- Two IQ3_XXS quants of the same 27B model, from different producers, scored 5% and 100% mismatches on the same OpenCode task. [V]

Details: [claims-check.md](docs/research/claims-check.md), [technical-servers-tool-calling.md](docs/research/technical-servers-tool-calling.md).

## How the agents connect

- Claude Code (`claude -p`) needs the Anthropic Messages API. Anthropic does not support routing it to non-Claude models. [V]
- Codex (`codex exec`) needs the OpenAI Responses API; Chat Completions support was removed in early 2026. Its MCP tools do not reach the model on non-OpenAI providers today. [V]
- OpenCode (`opencode run`) uses Chat Completions through an OpenAI-compatible provider. [V]
- vLLM and llama.cpp serve all three APIs natively; Ollama serves all three with gaps. No translation proxy is needed. [V]
- `claude -p` denies tool calls that need approval unless a permission mode is set, which would look like a model failure. [V]

Details: [technical-agents-headless.md](docs/research/technical-agents-headless.md).

## The gap, after checking again

- Several small repositories already run real agents against local models and quants: spark-evals (Codex through Harbor on DGX Spark, 51 stars), DG1001/local-agentic-coding-128gb (opencode and Claude Code on GB10, 2 stars), and others. [V]
- Harbor (8,183 stars) runs Claude Code, OpenCode, Codex and many other agents in Docker against a custom endpoint. [V]
- tool-eval-bench (448 stars) already ships a `doctor` that checks tool-call parsing and chat templates, with mock tools. [V]
- None of them is a packaged tool that runs small per-action tasks, classifies each failure, and links it to a server setting with a likely fix. [I]

The gap holds only in that narrower form. Details: [competitors.md](docs/research/competitors.md).

## Safety

Agent sandboxes differ and Claude Code's own docs say its sandbox is not a security boundary. The proposal is one container per task run on an internal network. [V] for the facts, [I] for the proposal. Details: [technical-sandboxing.md](docs/research/technical-sandboxing.md).

## Hardware

DGX Spark: 128 GB unified memory at 273 GB/s; October 2026 software is DGX OS 7.6.0, driver 580.178.04, CUDA 13.0.3. [V] Details: [technical-hardware.md](docs/research/technical-hardware.md).

## Launch

The DGX Spark / GB10 Projects forum is where comparable tools launched. Show HN needs something people can try. r/LocalLLaMA rules could only be read from a mirror. [V]/[S] Proposed package name: `local-agent-doctor`, free on PyPI. [V] Details: [launch-and-community.md](docs/research/launch-and-community.md).

## Rejected nearby ideas

Unchanged from the first pass; star counts refreshed in [claims-check.md](docs/research/claims-check.md#rejected-nearby-ideas):

- Cross-hardware speed leaderboard: Spark Arena, llama-benchy and others already do it.
- "Which model fits" tools: llmfit 41.5k, whichllm 6.9k. [V]
- Spark launcher or cluster wizard: spark-vllm-docker, sparkrun. [V]
- Dashboard or doctor for the hardware: sparkDash 1.0k, dgxtop, spark-doctor. [V]
- Router or proxy: llama-swap 6.5k, LiteLLM 65.3k. [V]
- Config autotuner: llama-optimus has 60 stars. [V]
- Local "offload" delegate for frontier agents: users prefer free cloud tokens. Could not verify.

## Could not verify

- The write-up with four models at 91-95% synthetic and 0 or 1 of 14 in a real agent.
- Driver 590 deadlocks.
- The issue counts with local-provider titles from the first pass (the original query is unknown).
- The 6 of 8 figure for akitaonrails/llm-coding-benchmark.
- Unit sales, sponsor counts, and whether recipe stars are organic.
- Live r/LocalLLaMA rules.
- Whether each agent completes a task against a local server in this project's setup. That is milestone 1.
