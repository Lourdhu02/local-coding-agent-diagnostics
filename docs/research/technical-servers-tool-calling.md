# Servers: API surfaces and tool calling

Checked on 18 December 2026.

## API surfaces per server

| Server | Latest release | Chat Completions | Responses (`/v1/responses`) | Anthropic Messages (`/v1/messages`) | Sources |
|---|---|---|---|---|---|
| vLLM | v0.35.0, 8 Dec 2026 | Yes | Yes | Yes, plus `count_tokens` | [V] https://docs.vllm.ai/en/latest/serving/online_serving/ |
| llama.cpp `llama-server` | v1.2.0, 16 Dec 2026 | Yes | Yes, plus `input_tokens` | Yes, plus `count_tokens`; tool use needs `--jinja` | [V] https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md |
| Ollama | v0.40.24, 17 Dec 2026 | Yes | Yes since v0.13.3, non-stateful only | Yes (subset); no `tool_choice`, no `count_tokens`, no prompt caching | [V] https://docs.ollama.com/api/openai-compatibility, https://docs.ollama.com/api/anthropic-compatibility |
| LM Studio | not checked | Yes | Yes since 0.3.29 | Yes since 0.4.1 | [S] https://lmstudio.ai/docs/developer/openai-compat, https://lmstudio.ai/changelog/lmstudio-v0.4.1 |
| SGLang | v1.0.0, 4 Dec 2026 | Yes | Mentioned only for one parser | Not found | [V] https://docs.sglang.io/advanced_features/tool_parser.html |

Releases [V]: GitHub releases API for vllm-project/vllm, ggml-org/llama.cpp, ollama/ollama, sgl-project/sglang.

Consequences [I]:

- vLLM and llama.cpp serve all three surfaces, so all three agents can talk to them with no proxy. They are the proposed servers for the first table.
- Ollama is what NVIDIA's coding-agent playbook uses [V] https://build.nvidia.com/spark/cli-coding-agent/troubleshooting, so it is the third server if time allows.
- The same model on the same server can pass through three different conversion paths (the Anthropic and Responses handlers in llama.cpp convert to its chat pipeline [S] https://huggingface.co/blog/ggml-org/anthropic-messages-api-in-llamacpp). A failure may sit in that conversion, not in the model.

## How tool calls are produced

### vLLM

[V] https://docs.vllm.ai/en/latest/features/tool_calling/

- `--enable-auto-tool-choice` is mandatory for automatic tool choice, and `--tool-call-parser` picks the parser. Without a loaded parser, named or `required` tool choice returns 400.
- About 40 parsers are listed, including `hermes`, `qwen3_xml`, `qwen4`, `glm45`, `glm47`, `deepseek_v3` to `deepseek_v41`, `openai` (gpt-oss), `kimi_k2`, `mistral`, `llama3_json` and `pythonic`.
- Most parsers extract calls from raw model text, so arguments "may occasionally be malformed". Some parsers cannot mix text and calls in one turn; Llama 3 does not support parallel calls.
- The `strict` field applies across Chat Completions, Responses and Anthropic Messages.

### llama.cpp

[V] https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md

- `--jinja` is now enabled by default. Tool calling may still need `--chat-template-file` with a tool-aware template.
- `--reasoning-format` decides whether thinking goes to `reasoning_content` or stays in `content`.
- `GET /props` reports `total_slots`, the model's `chat_template` and `chat_template_caps`. This lets a probe read slots and template capabilities without guessing. [I]
- `-c` sets context size; 0 means "loaded from model". `-np` sets slots; `--kv-unified-per-slot` caps context per slot.
- gpt-oss output can be misparsed as tool calls unless `--reasoning-format none` is set [V] https://github.com/akitaonrails/llm-coding-benchmark/blob/master/docs/llama-swap.md.
- The Codex compatibility pull request for `/v1/responses` was closed without merging [V] https://github.com/ggml-org/llama.cpp/pull/21174. A report of Codex failing with "tool type must be function" against llama.cpp was seen only in a summary [S] https://github.com/ggml-org/llama.cpp/issues/19138.

### Ollama

- Default context depends on VRAM: 4k under 24 GiB, 32k for 24-48 GiB, 256k at 48 GiB or more. `OLLAMA_CONTEXT_LENGTH` changes it; `ollama ps` shows the allocated context. Agents and coding tools should use at least 64000 tokens. [V] https://docs.ollama.com/context-length
- A DGX Spark write-up raised `num_ctx` to 65536 to stabilise Claude Code [V] https://dev.classmethod.jp/en/articles/dgx-spark-claude-code-local/.

### SGLang

- `--tool-call-parser` with parsers such as `qwen`, `qwen3_coder`, `glm`, `gpt-oss`, `kimi_k2`, `deepseekv31`, `mistral`, `pythonic` [V] https://docs.sglang.io/advanced_features/tool_parser.html.

## Known failure modes with evidence

| Failure | Evidence | Mark | Proposed category |
|---|---|---|---|
| Malformed tool-call text past a tool-count cliff (45 tools pass, 46 fail) | https://github.com/NVIDIA/dgx-spark-playbooks/issues/89 | [V] | `tool-call-as-text` |
| Corruption over multi-step runs with speculative decoding plus prefix caching on a hybrid model; fixed in later vLLM | same issue, comments | [V] | `tool-call-as-text` or `malformed-tool-call` |
| Stray spaces in file paths inside tool-call arguments | https://github.com/eugr/spark-vllm-docker/issues/208 | [V] | `bad-arguments` |
| Calls to unknown tool names dropped silently, leading to empty responses and client retry loops | https://github.com/eugr/spark-vllm-docker/issues/463 | [V] | `unknown-tool` |
| A stray tool-call opener in prose swallows the rest of the message and the real call | https://github.com/eugr/spark-vllm-docker/issues/464 | [V] | `tool-call-as-text` |
| Empty content and null reasoning when the whole reply stays inside the think block (about 10% of long samples) | https://github.com/eugr/spark-vllm-docker/issues/479 | [V] | `empty-response` |
| Agent says it will edit but never does | https://build.nvidia.com/spark/cli-coding-agent/troubleshooting | [V] | `prose-no-edit` |
| Edit tool never succeeds with a small model | https://dev.classmethod.jp/en/articles/dgx-spark-claude-code-local/ | [V] | `prose-no-edit` or `bad-arguments` |
| MCP tools never visible to the model through Codex on non-OpenAI providers | https://github.com/openai/codex/issues/26234 | [V] | `api-incompatible` |
| Server rejects agent request fields (Anthropic beta fields, Responses item types) with 400 | https://code.claude.com/docs/en/llm-gateway-protocol, https://github.com/openai/codex/issues/45393 | [V] | `api-incompatible` |
| Context too small for the agent's system prompt and tools | https://docs.ollama.com/context-length | [V] | `context-exceeded` |
| Quant source changes task adherence at the same bit width | https://www.glukhov.org/ai-devtools/opencode/llms-comparison/ | [V] | any; recorded through quant metadata |

## What a probe can read without an agent

| Item | vLLM | llama.cpp | Ollama | Mark |
|---|---|---|---|---|
| Version | `GET /version` | release in `/props` [I] | `GET /api/version` [I] | [V] vLLM endpoint list; others [I] |
| Model list | `GET /v1/models` | `GET /v1/models` | `GET /v1/models` | [V] |
| Context length | in `/v1/models` [I] | `/props` | `ollama ps` or API [I] | partly [V] |
| Slots | not exposed [I] | `/props` `total_slots` | `OLLAMA_NUM_PARALLEL` not exposed [I] | partly [V] |
| Chat template | not exposed [I] | `/props` `chat_template`, `chat_template_caps` | `/api/show` [I] | partly [V] |
| Launch flags (parser, speculative decoding, prefix caching) | not exposed [I] | not exposed [I] | not applicable | [I] |

Launch flags must therefore be entered by the user or read from a recipe file. The diagnosis cannot assume them. [I]
