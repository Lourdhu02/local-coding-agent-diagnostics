# 0005. Build the diagnostics tool first and treat the table as its output

- Status: Accepted
- Date: 2026-12-18
- Related: [PLAN.md](../../PLAN.md), [RESULTS.md](../RESULTS.md)

## Context

The project could be a published results table, a tool people run on their own setup, or both. [PLAN.md](../../PLAN.md) records that a results table alone draws less interest than a tool that diagnoses and suggests fixes; comparable benchmarks sit under 450 stars. [V] Users' recurring problem is their own setup failing, not a lack of league tables ([RESEARCH.md](../../RESEARCH.md)).

## Decision

Build the tool that runs the tasks, classifies failures and suggests fixes first. The public table is produced by the same tool from stored results, not maintained by hand. Every row in the table must be reproducible with the released tool.

## Consequences

- Anyone can check a row by running the tool on the same setup.
- Community submissions use the same format as the maintainer's runs.
- The table cannot show anything the tool cannot measure.
- The first public table waits until the tool works end to end.

## Alternatives considered

- Publish a hand-built table first and add the tool later: faster to show, but rows could not be reproduced by others, and the research suggests it would draw less use.
