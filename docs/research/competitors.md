# Competitors and gaps

Checked on 18 December 2026. Stars, licence and last push are from the GitHub API on that date [V] unless marked otherwise. "Last push" is the date of the most recent push to any branch.

## Question

Does any project already run real coding agents (Claude Code, OpenCode, Codex or similar) against local model servers, across models and quants, classify what fails, and suggest a fix?

## Tool-calling benchmarks (model level, no real agent)

| Project | Stars | Licence | Last push | What it does | What it misses |
|---|---:|---|---|---|---|
| [ShishirPatil/gorilla](https://github.com/ShishirPatil/gorilla) (BFCL) | 13,105 | Apache-2.0 | 2026-10-17 | Function-call leaderboard; V4 adds agentic web search, memory and format sensitivity; can run local models through vLLM or SGLang [V] | Tests the model's calls, not an agent's loop, prompt or tool set |
| [SeraphimSerapis/tool-eval-bench](https://github.com/SeraphimSerapis/tool-eval-bench) | 448 | MIT | 2026-12-18 | 109 scenarios with deterministic mock tools; `doctor` checks tool-call wire parsing, chat-template replay and prefix cache; quant KL drift; on PyPI as 3.3.0 [V] | Mock tools, not real agents; its own README calls end-to-end agent suites complementary [V] |
| [sierra-research/tau2-bench](https://github.com/sierra-research/tau2-bench) | 2,643 | MIT | 2026-12-17 | Tool, agent and simulated-user interaction in set domains [V] | Not coding agents; not local-server diagnosis |
| [MikeVeerman/tool-calling-benchmark](https://github.com/MikeVeerman/tool-calling-benchmark) | 129 | none | 2026-08-15 | Tool-calling benchmark [V] | No real agents (from description) [I] |

## Agent benchmarks and harnesses

| Project | Stars | Licence | Last push | What it does | What it misses |
|---|---:|---|---|---|---|
| [harbor-framework/harbor](https://github.com/harbor-framework/harbor) | 8,183 | Apache-2.0 | 2026-12-18 | Official harness for Terminal-Bench 2.0. Runs installed agents, including Claude Code, OpenCode, Codex, Goose, Aider, Cline and Qwen Code, in Docker; agent adapters accept a custom base URL; ships an Ollama example config; on PyPI as `harbor` 0.29.0 [V] | Aimed at large benchmark datasets. No small diagnostic suite, no failure categories tied to server settings, no model x quant x server table |
| [harbor-framework/terminal-bench-2](https://github.com/harbor-framework/terminal-bench-2) | 467 | Apache-2.0 | 2026-04-30 | Terminal task dataset run through Harbor [V] | Hard tasks; a failure says little about the tool-calling path |
| [SWE-bench/SWE-bench](https://github.com/SWE-bench/SWE-bench) | 6,348 | MIT | 2026-09-18 | Resolve real GitHub issues [V] | Large tasks; mostly frontier models |
| [SWE-agent/mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent) | 10,673 | MIT | 2026-12-18 | Minimal agent for SWE tasks [V] | Its own agent, not the agents users run |
| [OpenHands/OpenHands](https://github.com/OpenHands/OpenHands) | 95,809 | MIT | 2026-12-18 | Coding agent platform [V] | An agent, not a test of other agents |

## Local-agent measurements (closest to this project)

| Project | Stars | Licence | Last push | What it does | What it misses |
|---|---:|---|---|---|---|
| [DanTup/spark-evals](https://github.com/DanTup/spark-evals) | 51 | none | 2026-08-23 | Runs Codex and terminus-2 through Harbor on DGX Spark for four models, including BF16 and FP8 of one model [V] | One server, one real agent, large benchmark tasks, no failure categories |
| [DG1001/local-agentic-coding-128gb](https://github.com/DG1001/local-agentic-coding-128gb) | 2 | MIT | 2026-11-06 | Five large models on a GB10 box with vLLM and a llama.cpp-derived server; opencode, Claude Code and Oh My Pi as harnesses; finds the harness matters as much as the model [V] | A write-up with data, not a reusable tool |
| [DG1001/local-agentic-coding-24gb](https://github.com/DG1001/local-agentic-coding-24gb) | 2 | MIT | 2026-12-07 | Thirteen models and many quants on a 24 GB Mac; 973 tool calls; shows a realistic agent prompt of about 5,600 tokens separates models that pass a toy prompt [V] | A write-up, Mac only |
| [nicedreamzapp/agent12](https://github.com/nicedreamzapp/agent12) | 0 | MIT | 2026-12-10 | 20 agent tasks in throwaway sandboxes, judged by the files left behind; one Apple M5 [V] | Uses its own small harness, not Claude Code, OpenCode or Codex |
| [akitaonrails/llm-coding-benchmark](https://github.com/akitaonrails/llm-coding-benchmark) | 381 | none | 2026-11-20 | One Rails brief through OpenCode; Ollama and llama-swap profiles [V] | One task, one agent, quality not diagnosis |
| [grigio/opencode-benchmark-dashboard](https://github.com/grigio/opencode-benchmark-dashboard) | 47 | none | 2026-06-05 | OpenCode speed and correctness per model [V] | One agent; no server diagnosis |
| [Exxact-Software/local-agent-benchmark](https://github.com/Exxact-Software/local-agent-benchmark) | 4 | MIT | 2026-08-11 | 17 structured tests with OpenClaw and Ollama on DGX Spark, nine models [V]; write-up at [exxactcorp.com](https://www.exxactcorp.com/blog/benchmarks/benchmarking-local-ai-agents-on-nvidia-dgx-spark) [W] | One agent, one server, quant not stated |
| [pinchbench/skill](https://github.com/pinchbench/skill) | 1,397 | MIT | 2026-07-02 | Scores models as OpenClaw coding agents [V] | One agent; inactive since July |
| XDA comparison of Claude Code, Codex, OpenCode and Hermes on a local 30B model | n/a | n/a | n/a | Three tasks per harness [W] https://www.xda-developers.com/which-agent-harness-actually-survives-local-models-claude-code-codex-opencode-and-hermes-compared/ | Three tasks, no raw data |
| "Beyond Accuracy: How Quantization Affects Coding Agents", arXiv 2611.02368 | n/a | CC BY 4.0 | 2 Nov 2026 | BF16 against AWQ and GPTQ for Qwen2.5-Coder and Devstral [V] https://arxiv.org/abs/2611.02368 | Harness not named; no code link on the abstract page |

## Proxies, servers and setup tools that touch the same problem

| Project | Stars | Licence | Last push | Relevance |
|---|---:|---|---|---|
| [antoinezambelli/forge](https://github.com/antoinezambelli/forge) | 2,283 | MIT | 2026-12-16 | Repairs malformed tool calls in a proxy; does not measure [V] |
| [raullenchai/Rapid-MLX](https://github.com/raullenchai/Rapid-MLX) | 4,271 | Apache-2.0 | 2026-12-18 | Apple Silicon server tuned for agent tool calling [V] |
| [nicedreamzapp/claude-code-local](https://github.com/nicedreamzapp/claude-code-local) | 3,668 | MIT | 2026-12-18 | Claude Code on local models; its `doctor` checks its own install, not agent behaviour [V] |
| [musistudio/claude-code-router](https://github.com/musistudio/claude-code-router) | 38,632 | MIT | 2026-11-21 | Routes agent traffic across models [V] |
| [fuergaosi233/claude-code-proxy](https://github.com/fuergaosi233/claude-code-proxy) | 2,797 | MIT | 2026-03-12 | Anthropic-to-OpenAI translation proxy [V]; less needed now that servers speak Anthropic Messages natively (see [technical-servers-tool-calling.md](technical-servers-tool-calling.md)) [I] |
| [hasso5703/alzeo](https://github.com/hasso5703/alzeo) | 303 | MIT | 2026-12-17 | GB10 installer with OpenAI- and Anthropic-compatible endpoints for opencode, Claude Code and others [V] |
| [joeynyc/spark-doctor](https://github.com/joeynyc/spark-doctor) | 166 | MIT | 2026-11-18 | Hardware and install checks for DGX Spark, including server recipes [V] |
| [Doorman11991/smallcode](https://github.com/Doorman11991/smallcode) | 2,025 | MIT | 2026-08-12 | Agent tuned for small models [V] |

## Does the gap still hold?

**Partly.** Plainly:

- The claim "no repository scores real agents across models and quants" is no longer true. spark-evals, the two DG1001 repositories and others do it at small scale [V]. Harbor makes it easy to do with many agents [V].
- What none of them does [I], based on the READMEs above:
  - a packaged tool a user runs on their own setup in minutes, not a write-up;
  - small tasks, one agent action each, so a failure points at the tool-calling path;
  - a failure category per failed run (prose with no edit, tool call as text, bad arguments, empty response, and so on);
  - a link from the failure to a server setting with a likely fix;
  - the API surface (Anthropic Messages, Responses, Chat Completions) recorded as a column, although it decides which translation code runs;
  - a maintained, reproducible model x quant x server x agent table.
- The server-check part of the plan overlaps with tool-eval-bench `doctor` [V]. Building a second server doctor would duplicate it.

## What this means for the plan

1. Position the project as the per-action diagnosis layer for real agents, not as "the first table of real agents". [I]
2. Keep server probes to what diagnosis needs (API surfaces, context limit, slots, template capabilities, structured tool calls). Point users to tool-eval-bench for deep server testing. [I]
3. Evaluate Harbor as the runner before writing one ([ADR 0010](../adr/0010-evaluate-harbor-as-runner.md)). It already installs and drives the three agents in containers with custom endpoints. [V] for the capability, [I] for the fit.
4. Credit and link the small local-agent projects in the README and invite their authors to submit rows. [I]
