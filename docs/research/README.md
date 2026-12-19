# Research

Checked on 18 December 2026. This folder holds the evidence behind [PLAN.md](../../PLAN.md), the specs in [docs/specs/](../specs/README.md) and the decision records in [docs/adr/](../adr/README.md). [RESEARCH.md](../../RESEARCH.md) in the repository root is a short summary of it.

## Files

| File | What it covers |
|---|---|
| [claims-check.md](claims-check.md) | Every claim in the earlier RESEARCH.md and PLAN.md, opened again and marked confirmed, corrected or could not verify |
| [competitors.md](competitors.md) | Benchmarks, harnesses and tools near this project, with stars on 18 December 2026, and whether the gap still holds |
| [technical-agents-headless.md](technical-agents-headless.md) | How each coding agent runs without a person, points at a local server, and reports what it did |
| [technical-servers-tool-calling.md](technical-servers-tool-calling.md) | Which API surfaces each local server offers, how each handles tool calls, and known failure modes |
| [technical-sandboxing.md](technical-sandboxing.md) | Options for running agents safely, and what each agent's own sandbox does and does not cover |
| [technical-hardware.md](technical-hardware.md) | DGX Spark hardware and software facts that affect runs and recorded metadata |
| [launch-and-community.md](launch-and-community.md) | Where users gather, posting rules, how comparable tools launched, and the package name check |

## Method

- Primary sources first: official documentation, the agent or server's own repository, and issue threads.
- GitHub numbers (stars, forks, licence, last push, issue and comment counts) were read from the GitHub API on 18 December 2026. They change daily.
- Search counts were reproduced with the GitHub search API using the query written next to each figure.
- PyPI names were checked with the PyPI JSON API (`https://pypi.org/pypi/<name>/json`), because the HTML project page served a bot check page with status 200 for every name, including names that do not exist.
- Reddit pages could not be fetched. Anything about Reddit is marked `[S]`.
- Quotes are kept under 15 words. Everything else is paraphrased.

## Evidence marks

| Mark | Meaning |
|---|---|
| `[V]` | The page, repository or API response was opened and read |
| `[S]` | Seen only in a search result summary; the page itself was not read |
| `[W]` | Weak source: vendor blog, aggregator, or a write-up with no raw data |
| `[I]` | Inference from the evidence, not stated by a source |

Every factual claim carries a mark. `[V]`, `[S]` and `[W]` claims carry a link.

## Main findings

1. **The gap is narrower than PLAN.md said.** Several small repositories already run real agents against local models and quants, and Harbor (8.2k stars) can run Claude Code, OpenCode and Codex against a custom endpoint in Docker. None of them is a reusable tool that classifies failures per agent action and links them to a server setting. See [competitors.md](competitors.md).
2. **Each agent needs a different API surface.** Claude Code needs the Anthropic Messages API, Codex needs the OpenAI Responses API (Chat Completions support was removed), and OpenCode uses Chat Completions. vLLM, llama.cpp, Ollama and LM Studio now serve all three natively, so no translation proxy is needed. See [technical-agents-headless.md](technical-agents-headless.md) and [technical-servers-tool-calling.md](technical-servers-tool-calling.md).
3. **Server checks overlap with tool-eval-bench.** Its `doctor` command already checks tool-call wire parsing and chat templates. This project should keep only the probes its diagnosis needs. See [competitors.md](competitors.md).
4. **Agent sandboxes are not a security boundary.** Claude Code's own documentation says so and points to containers or virtual machines. See [technical-sandboxing.md](technical-sandboxing.md).
5. **Headless defaults can cause false failures.** A `claude -p` run denies tool calls that need approval unless a permission mode is set, which would look like "prose, no edit". See [technical-agents-headless.md](technical-agents-headless.md).

The changes these findings caused are listed at the end of [PLAN.md](../../PLAN.md#changes-after-research-18-december-2026).
