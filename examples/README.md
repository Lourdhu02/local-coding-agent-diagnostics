# examples

Example setup files for `--setup`. They hold the fields the tool cannot read from the server: model repository and revision, quant details, launch flags and hardware ([cli.md](../docs/specs/cli.md#common-options)).

| File | Server |
|---|---|
| [setup-vllm.yaml](setup-vllm.yaml) | vLLM on one DGX Spark |
| [setup-llama-cpp.yaml](setup-llama-cpp.yaml) | llama.cpp |
| [setup-ollama.yaml](setup-ollama.yaml) | Ollama |

Copy one, change every value to match your setup, then pass it to `probe` or `run`:

```sh
local-agent-doctor run --server http://127.0.0.1:8000 --setup setup-vllm.yaml
```

Server kind, server version, context length and slots are read from the server when it reports them; values in the file take precedence for launch flags. Operating system fields are filled in by the tool. A run with any required field missing is marked incomplete and is not accepted into the public table.

Rules: setup files contain no keys and no real hostnames. The tool refuses a setup file with a field whose name looks like a key, token, secret or password. A sample result file and report will be added once a real run exists.
