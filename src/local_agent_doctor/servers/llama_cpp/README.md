# llama_cpp

Adapter for llama.cpp `llama-server`. Reads `/props` for slots, chat template and template capabilities; checks the three API surfaces. Contract: [adapters.md](../../../../docs/specs/adapters.md#per-server-v01).

Tool calls need `--jinja`, which is on by default in current releases ([technical-servers-tool-calling.md](../../../../docs/research/technical-servers-tool-calling.md#llamacpp)).
