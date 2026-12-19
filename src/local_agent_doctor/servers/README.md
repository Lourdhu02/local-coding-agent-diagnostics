# servers

Implements the server adapter contract in [adapters.md](../../../docs/specs/adapters.md#server-adapter). Facts behind it: [technical-servers-tool-calling.md](../../../docs/research/technical-servers-tool-calling.md).

| Folder | Server | Status |
|---|---|---|
| [vllm/](vllm/README.md) | vLLM | First table |
| [llama_cpp/](llama_cpp/README.md) | llama.cpp `llama-server` | First table |
| [ollama/](ollama/README.md) | Ollama | If time allows |

Will also hold: a generic adapter for any server that answers the three API surfaces, recorded as "untested server".

Rules:

- Adapters talk to the server only over HTTP ([ADR 0003](../../../docs/adr/0003-talk-only-to-model-server-address.md)). They never start, stop or reconfigure it.
- One folder per server kind.
