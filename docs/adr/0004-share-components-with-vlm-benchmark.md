# 0004. Share server adapters, result store and report with vlm-object-detection-benchmark

- Status: Accepted
- Date: 2026-12-18
- Related: [PLAN.md](../../PLAN.md), [ARCHITECTURE.md](../ARCHITECTURE.md)

## Context

The maintainer's earlier project, vlm-object-detection-benchmark, is planned to build model-server adapters, a SQLite result store and a report generator before this project starts. [PLAN.md](../../PLAN.md) relies on reusing them to fit the first version into about 70 hours.

## Decision

Reuse the server adapters, the SQLite result store and the report generator from vlm-object-detection-benchmark rather than writing new ones. Changes needed by this project are made so that both projects can use them.

## Consequences

- Less code to write and maintain across the two projects.
- This project's schedule depends on those components existing and being usable for text-only coding agents, not only vision models.
- A change to a shared component can affect both projects' results, so shared code needs tests in both.

## Open point

How the code is shared is not decided: a small shared package published separately, or a copy with a recorded origin and version. This will be settled in a later ADR before milestone 4.

## Alternatives considered

- Write separate components here: simpler to reason about, but roughly doubles the work and splits fixes between two copies.
