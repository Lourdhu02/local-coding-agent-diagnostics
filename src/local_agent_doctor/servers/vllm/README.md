# vllm

Adapter for vLLM. Reads `/version` and `/v1/models`; checks `/v1/chat/completions`, `/v1/responses` and `/v1/messages`. Contract: [adapters.md](../../../../docs/specs/adapters.md#per-server-v01).

Launch flags (tool-call parser, reasoning parser, speculative decoding, prefix caching) are not exposed over HTTP and come from the setup file.
