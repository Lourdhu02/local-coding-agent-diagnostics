# integration

Real agent, real model server, real task suite ([TESTING.md](../../docs/TESTING.md#integration-runs)). Not run in CI, because CI has no model server.

Will hold: the milestone 1 checks (each agent passes `t01-edit-constant` against vLLM and llama.cpp), a smoke run of one task per action group, and notes on the setup each check needs.

Rules:

- Skip with a clear message when no server address or agent is configured.
- Never point at a cloud endpoint with a real key.
- Results of these runs are handled under [RESULTS.md](../../docs/RESULTS.md), not as test results.
