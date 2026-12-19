# 0001. Record architecture decisions

- Status: Accepted
- Date: 2026-12-18

## Context

The project has one maintainer and will make decisions that shape the public results table: which agents count, how a pass is defined, what the tool may talk to. Contributors and people reading the table need to see why those choices were made, and a future maintainer needs the history.

## Decision

Record design and scope decisions as short Markdown files in `docs/adr/`, numbered in order, using [0000-template.md](0000-template.md). A new ADR is proposed in a pull request. Accepted ADRs are not rewritten; a later ADR supersedes them.

[GOVERNANCE.md](../../GOVERNANCE.md) lists which decisions need an ADR.

## Consequences

- Reasons for decisions are findable without searching old issues.
- Writing an ADR takes time, so small decisions stay in issues and pull requests.
- Decisions already stated in [PLAN.md](../../PLAN.md) are recorded as ADRs 0002 to 0005 so the plan's reasoning is in one place.

## Alternatives considered

- Decisions only in issues: hard to find later and easy to contradict without noticing.
- A single design document: edits overwrite the reasons that came before.
