# Claims check

Every claim from the RESEARCH.md of 16 December 2026 and from PLAN.md, checked again on 18 December 2026. Marks are explained in [README.md](README.md#evidence-marks).

Status values: **Confirmed** (the source says it), **Corrected** (the source says something different; the new value is given), **Could not verify** (no source found or the source could not be opened), **Refreshed** (a count that has moved; new value given).

## DGX Spark community

| Claim | Status | What the source says | Mark and source |
|---|---|---|---|
| GitHub search "dgx spark" returns about 3.8k repositories | Confirmed | 3,854 | [V] GitHub search API, query `dgx spark` |
| Topic `dgx-spark` has about 1,000 repositories | Refreshed | 1,023 | [V] GitHub search API, query `topic:dgx-spark` |
| "strix halo" returns 920 | Refreshed | 932 | [V] GitHub search API, query `strix halo` |
| NVIDIA/dgx-spark-playbooks: 1.6k stars, 328 forks, Apache-2.0 | Confirmed | 1,554 stars, 329 forks, Apache-2.0 | [V] https://github.com/NVIDIA/dgx-spark-playbooks |
| The playbooks repository has 72 playbooks | Corrected | 141 folders under `nvidia/`; not every folder may be a separate playbook | [V] https://github.com/NVIDIA/dgx-spark-playbooks/tree/main/nvidia |
| 50 open issues | Confirmed | 50 open issues (97 open issues and pull requests together) | [V] GitHub search API, `repo:NVIDIA/dgx-spark-playbooks is:issue is:open` |
| llama.cpp discussion #16578: 32 comments, 119 replies | Confirmed | 32 top-level comments, 119 replies, opened 14 October 2025 | [V] https://github.com/ggml-org/llama.cpp/discussions/16578 |
| About 24 participants in that discussion | Could not verify | Participant count is not exposed by the API | none |
| No unit-sales figure exists | Could not verify | None found in this check either | none |
| The NVIDIA forum could not be opened | Corrected | Forum pages opened this time; the DGX Spark / GB10 forum has a Projects subcategory | [V] https://forums.developer.nvidia.com/t/introducing-tool-eval-bench-cli/366903 |
| RTX Spark shipped in autumn 2026 | Could not verify | A forum thread asks for a separate RTX Spark sub-forum, which suggests it exists | [S] https://forums.developer.nvidia.com/t/will-there-be-a-separate-sub-forum-for-rtx-spark/386299 |
| RTX Spark's top repository has 158 stars | Corrected | Search `rtx spark` (201 results): the top result is a C++ engine for Qwen4 at 267 stars, and the top repository naming RTX Spark in its description has 157 | [V] https://github.com/satellitedown/qwengine, https://github.com/sharar-project/hibana |

### Main repositories

| Repository | Earlier | 18 Dec 2026 | Licence check | Mark |
|---|---:|---:|---|---|
| eugr/spark-vllm-docker | 2.6k | 2,567 | MIT, confirmed | [V] https://github.com/eugr/spark-vllm-docker |
| spark-arena/sparkrun | 573 | 573 | Apache-2.0, confirmed; on PyPI as 0.4.2 | [V] https://github.com/spark-arena/sparkrun, https://pypi.org/project/sparkrun/ |
| eugr/llama-benchy | 796 | 797 | MIT, confirmed; last push 10 July 2026 | [V] https://github.com/eugr/llama-benchy |
| MiaAI-Lab/sparkDash | 1.0k | 1,004 | Apache-2.0 (not stated earlier) | [V] https://github.com/MiaAI-Lab/sparkDash |
| joeynyc/spark-doctor | 166 | 166 | MIT, confirmed | [V] https://github.com/joeynyc/spark-doctor |
| hasso5703/alzeo | 302 | 303 | MIT, confirmed | [V] https://github.com/hasso5703/alzeo |
| SeraphimSerapis/tool-eval-bench | 449 | 448 | MIT, confirmed | [V] https://github.com/SeraphimSerapis/tool-eval-bench |
| Weschera/spark-bench | 173 | 173 | Corrected: no licence detected (earlier: MIT) | [V] https://github.com/Weschera/spark-bench |
| DanTup/spark-evals | 51 | 51 | No licence detected, as before | [V] https://github.com/DanTup/spark-evals |

### Per-model recipe repositories

| Repository | Earlier | 18 Dec 2026 | Mark |
|---|---:|---:|---|
| MiaAI-Lab/DeepSeek-v4-Flash-DSpark-2x-DGX-Spark | 1.5k, 203 forks | 1,527, 203 forks | [V] https://github.com/MiaAI-Lab/DeepSeek-v4-Flash-DSpark-2x-DGX-Spark |
| MiaAI-Lab/GLM-5.3-Flash-EXL3-2x-DGX-Sparks | 763 | 764 | [V] https://github.com/MiaAI-Lab/GLM-5.3-Flash-EXL3-2x-DGX-Sparks |
| MiaAI-Lab/DeepSeek-V4.1-Flash-1214-2x-DGX-Sparks | 673 | 713 | [V] https://github.com/MiaAI-Lab/DeepSeek-V4.1-Flash-1214-2x-DGX-Sparks |
| tonyd2wild DeepSeek recipe | 499 | 499 | [V] https://github.com/tonyd2wild/DeepSeek-v4-Flash-Vision-Exp-DSpark-1M-NVFP4-KV-2x-DGX-Spark |
| christopherowen/spark-ds41f | 419 | 431 | [V] https://github.com/christopherowen/spark-ds41f |
| albond Qwen3.5-122B | 316 | 316 | [V] https://github.com/albond/DGX_Spark_Qwen3.5-122B-A10B-AR-INT4 |
| maliubiao recipe | 267 | 268 | [V] https://github.com/maliubiao/dgx-spark-2-deepseek-flash-0731 |
| raullenchai/twinspark | 171 | 171 | [V] https://github.com/raullenchai/twinspark |

| Claim | Status | What the source says | Mark and source |
|---|---|---|---|
| The MiaAI-Lab author has 154 repositories and 2.9k followers | Refreshed | 155 public repositories, 2,955 followers | [V] GitHub users API for MiaAI-Lab |
| ... and 24 sponsors | Could not verify | Sponsor counts are not in the public API | none |
| The leading recipe says its speed figures are the best seen, not typical | Confirmed | Its README asks readers to treat one set of numbers as "the best seen, not the norm" | [V] https://github.com/MiaAI-Lab/DeepSeek-v4-Flash-DSpark-2x-DGX-Spark |
| Recipe repositories collect 170 to 1,500 stars (PLAN) | Confirmed | Range of the table above: 171 to 1,527 | [V] as above |

## Recurring problems

| Claim | Status | What the source says | Mark and source |
|---|---|---|---|
| Playbooks issue #89: 46 tools gives 0 of 5 | Confirmed | 20 to 45 tools gave 5 of 5 clean; 46 tools gave 0 of 5 malformed, on vLLM 0.24.0 | [V] https://github.com/NVIDIA/dgx-spark-playbooks/issues/89 |
| First blamed on the quant, later traced to speculative decoding plus prefix caching | Confirmed, with detail | The reporter later traced it to multi-token prediction plus prefix caching on a hybrid Mamba model; a reply says the cause was addressed after vLLM 0.25.1, and an independent run on vLLM 0.26.0 passed 120 of 120 | [V] same issue, comments |
| spark-vllm-docker #208: stray spaces in tool-call paths, 29 comments | Confirmed | Closed, 29 comments | [V] https://github.com/eugr/spark-vllm-docker/issues/208 |
| The maintainer says his pipeline does not test tool-call accuracy | Confirmed | The maintainer wrote that the pipeline "doesn't test tool calls accuracy at the moment" | [V] same issue |
| Open issues #463-465 and #479 from November and December 2026 | Confirmed | #463-465 (GLM-5.3 tool-call parser, opened 14-15 November) and #479 (empty content with reasoning parser, opened 8 December), all open | [V] https://github.com/eugr/spark-vllm-docker/issues/463, https://github.com/eugr/spark-vllm-docker/issues/479 |
| Driver 590 deadlocks; 580 recommended | Could not verify | No issue found with that wording; one issue says an experimental build needs driver 590.48. The October 2026 DGX OS release ships driver 580.178.04 | [V] https://github.com/eugr/spark-vllm-docker/issues/266, https://docs.nvidia.com/dgx/dgx-spark/release-notes.html |
| Hard reset during a 128K prefill (playbooks #97) | Confirmed | Open, 4 comments | [V] https://github.com/NVIDIA/dgx-spark-playbooks/issues/97 |
| A model-choice issue with 19 comments | Confirmed | "Non-cluster (single node) compatible models in the README?", 19 comments | [V] https://github.com/eugr/spark-vllm-docker/issues/8 |
| Networking for 2 to 4 units is a recurring problem | Could not verify | Not rechecked; no single source was named | none |
| Four models at 91-95% on synthetic tool calling, three of which score 0 or 1 of 14 in a real agent | Could not verify | Two searches did not find this write-up. Related, verified evidence: one repository found every model passes with a one-sentence system prompt and that a realistic agent prompt of about 5,600 tokens separates them | [V] https://github.com/DG1001/local-agentic-coding-24gb |

## Demand from coding-agent users

| Claim | Status | What the source says | Mark and source |
|---|---|---|---|
| A DGX Spark write-up reports Claude Code where "Edit never succeeded once" | Confirmed | Dated 7 February 2026; Claude Code 2.1.34 with Ollama 0.15.5; the phrase refers to gpt-oss:20b across three runs; gpt-oss:120b edited from its first run | [V] https://dev.classmethod.jp/en/articles/dgx-spark-claude-code-local/ |
| NVIDIA's troubleshooting page admits "prose but no file edits" | Confirmed | A row covers Claude Code producing prose without editing files; the stated cause is that some model and server pairs do not emit tool calls reliably | [V] https://build.nvidia.com/spark/cli-coding-agent/troubleshooting |
| The same model scored 0% or 100% in OpenCode depending on the quant | Corrected | The likely source reports an error rate, not a pass rate: two IQ3_XXS builds of Qwen 3.5 27B on llama.cpp scored 5.0% and 100% mismatches on an 80-line mapping task | [V] https://www.glukhov.org/ai-devtools/opencode/llms-comparison/ |
| akitaonrails/llm-coding-benchmark: 6 of 8 models that failed under Ollama ran under llama-swap | Could not verify | The repository documents llama-swap workarounds, for example `--reasoning-format none` so gpt-oss tool calls parse, but the 6 of 8 figure was not found | [V] https://github.com/akitaonrails/llm-coding-benchmark/blob/master/docs/llama-swap.md |
| Local-provider issue titles since May: OpenCode 141, Claude Code 114, Codex 60 | Could not verify | The original query is unknown. Titles containing "ollama" created since 1 May 2026: OpenCode 72, Claude Code 4, Codex 15. The word "local" matches too broadly to be useful | [V] GitHub search API, `repo:<repo> is:issue in:title ollama created:>=2026-05-01` |
| Codex issue #26234 has 54 reactions | Confirmed | Open, 54 reactions, 35 comments; MCP tools are not callable on non-OpenAI Responses API providers such as Ollama and LM Studio | [V] https://github.com/openai/codex/issues/26234 |

## Competitors

| Repository | Earlier claim | 18 Dec 2026 | Status | Mark |
|---|---|---|---|---|
| Rapid-MLX | 4.3k, Apache-2.0, Apple only | 4,271, Apache-2.0; describes itself as an Apple Silicon server focused on tool calling for coding agents | Confirmed | [V] https://github.com/raullenchai/Rapid-MLX |
| nicedreamzapp/claude-code-local | 3.7k, MIT, Claude Code only, no DGX Spark | 3,668, MIT; Claude Code only; runs MLX on Mac and llama.cpp on Linux and Windows, so not Apple only; ships a `doctor` script for its own setup | Corrected | [V] https://github.com/nicedreamzapp/claude-code-local |
| sybil-solutions/inference-optimisation-skill | 3.4k in one month with 1 commit | 3,415; created 16 November 2026; 1 commit | Confirmed; licence is MIT (earlier: n/a) | [V] https://github.com/sybil-solutions/inference-optimisation-skill |
| forge | 2.3k, MIT, repair proxy, does not measure | antoinezambelli/forge, 2,283, MIT; a reliability layer and proxy that repairs tool calls | Confirmed | [V] https://github.com/antoinezambelli/forge |
| smallcode | 2k, MIT, stale since August | Doorman11991/smallcode, 2,025, MIT, last push 12 August 2026 | Confirmed | [V] https://github.com/Doorman11991/smallcode |
| pinchbench/skill | 1.4k, MIT, last push July | 1,397, MIT, last push 2 July 2026. It does use a real agent (OpenClaw) | Confirmed, with detail | [V] https://github.com/pinchbench/skill |
| tool-eval-bench | 449, 109 scenarios, mock tools, no real agents | 448; 109 scenarios with mock tools; now also ships a `doctor` command that checks tool-call wire parsing and chat-template replay | Confirmed, with an important addition | [V] https://github.com/SeraphimSerapis/tool-eval-bench |
| akitaonrails/llm-coding-benchmark | 381, one Rails task via OpenCode | 381, no licence; one Rails brief run through OpenCode | Confirmed | [V] https://github.com/akitaonrails/llm-coding-benchmark |
| spark-evals | 51, four models | 51; four models, and it now runs Codex and terminus-2 through Harbor on DGX Spark, including two quants of one model | Corrected | [V] https://github.com/DanTup/spark-evals |

## Rejected nearby ideas

| Claim | 18 Dec 2026 | Mark |
|---|---|---|
| llmfit 41.3k | 41,504 | [V] https://github.com/AlexsJones/llmfit |
| whichllm 6.9k | 6,935 | [V] https://github.com/Andyyyy64/whichllm |
| llama-swap 6.5k | 6,528 | [V] https://github.com/mostlygeek/llama-swap |
| LiteLLM 65.2k | 65,264 | [V] https://github.com/BerriAI/litellm |
| llama-optimus 60 | 60 | [V] https://github.com/BrunoArsioli/llama-optimus |
| dgxtop exists | DennySORA/dgxtop 118 | [V] https://github.com/DennySORA/dgxtop |
| Users prefer free cloud tokens to a local "offload" delegate | Could not verify; no source was named | none |

## Base rates

| Claim | 18 Dec 2026 | Mark |
|---|---|---|
| Topic `local-llm` created since 1 June: 11,027 repositories, 21 above 1,000 stars | 11,321 repositories, 21 above 1,000 stars (0.19%) | [V] GitHub search API, `topic:local-llm created:>=2026-06-01` |
| Topic `dgx-spark`: about 1,005 repositories, 24 above 100 stars, top 2.6k | 1,023 repositories, 24 above 100 stars, top is spark-vllm-docker at 2,567 | [V] GitHub search API, `topic:dgx-spark stars:>100` |

## PLAN.md claims

| Claim | Status | Notes and mark |
|---|---|---|
| Tool calling breaks per model, quant and server version | Confirmed | Issues #89, #208, #463-465, #479 above [V] |
| Existing tools test with imitation tools, repair calls in transit, or cover one agent or one hardware family | Corrected | True of tool-eval-bench, forge, claude-code-local and Rapid-MLX [V], but Harbor runs many real agents against any endpoint [V] https://github.com/harbor-framework/harbor |
| No repository scores real agents across models and quants | Corrected | spark-evals, DG1001/local-agentic-coding-128gb and others do, at small scale. See [competitors.md](competitors.md) [V] |
| The tool will run on Apple, AMD and Windows-on-Arm if it only talks to the server address | Inference, unchanged | [I]. Container sandboxing ([ADR 0008](../adr/0008-container-sandbox-per-task-run.md)) adds a Docker requirement on those platforms |
| Codex headless against a local endpoint is unconfirmed | Partly settled | `codex exec` and `--oss` exist, and custom providers are documented; Codex now needs the Responses API. A real run is still needed. See [technical-agents-headless.md](technical-agents-headless.md) [V] |
| Comparable benchmarks sit under 450 stars | Corrected | Small benchmarks do (tool-eval-bench 448), but Harbor has 8,183 and tau2-bench 2,643 [V] |
| Three diagnose-and-fix tools between 2,600 and 3,700 stars | Could not verify | The three were not named. Rapid-MLX (4,271), claude-code-local (3,668) and inference-optimisation-skill (3,415) are the nearest matches [V] |
| Star estimates from the two research passes (150 to 600; 1,000 to 4,000; 25-30% chance of 1,000) | Could not verify | Internal estimates with no source [I] |
| Star counts in this niche may be inflated | Could not verify | inference-optimisation-skill reached 3,415 stars with one commit in a month, which fits the concern but does not prove it [I] |
