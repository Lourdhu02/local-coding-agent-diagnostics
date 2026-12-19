# 0003. Talk to the model server only through its address

- Status: Accepted (2026-12-19)
- Date: 2026-12-18
- Related: [PLAN.md](../../PLAN.md), [ARCHITECTURE.md](../ARCHITECTURE.md)

## Context

[PLAN.md](../../PLAN.md) states this as a condition: if the tool stays pure Python and talks only to the server's address, it also runs on Apple, AMD and Windows-on-Arm machines, where little tooling exists yet. RTX Spark (Windows on Arm, up to 128 GB) shipped in autumn 2026, and its top repository has 158 stars. [S/V] Competing tools are often tied to one platform: Rapid-MLX is Apple only. [V]

## Decision

The tool reaches the model server only over its network address. It does not import GPU libraries, read hardware counters, start or stop the server, or call vendor SDKs. Server checks use only what the server exposes over HTTP. Hardware details in the run metadata are entered by the user or read from standard operating system information, not from vendor tools.

## Consequences

- The same tool runs on any platform where Python and the agent run.
- Some useful diagnostics are out of reach, such as memory pressure or temperature during a run. Recipe weeks collect those with separate scripts.
- Server checks are limited to what each server reports about itself, which differs between servers.
- A model server that cannot be reached through an address is out of scope.

## Alternatives considered

- Launch and manage servers from the tool: duplicates sparkrun and spark-vllm-docker [V] and ties the tool to particular hardware.
- Read hardware state through vendor tools: duplicates hardware dashboards and doctors listed as out of scope in [ROADMAP.md](../../ROADMAP.md#out-of-scope).

## Open point

Proposed rather than Accepted because PLAN states it as a condition. It should be accepted or revised during milestone 1, once the agent adapters show whether any check needs more than the server address.
