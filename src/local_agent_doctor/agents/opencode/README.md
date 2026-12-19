# opencode

Adapter for OpenCode. Contract: [adapters.md](../../../../docs/specs/adapters.md#per-agent-to-confirm-in-milestone-1).

Will hold: the command builder for `opencode run --standalone --format json --auto`, the per-run provider config with `settings.baseURL`, `capabilities.tools` and `limit.context`, and the parser for its JSON event lines.

To confirm in milestone 1: event kinds in `--format json`; sub-agent visibility in the event stream; MCP registration per run.
