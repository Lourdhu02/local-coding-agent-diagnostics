# Testing

**Status: Planned.** There are no tests yet because there is no code. This describes what tests the project will expect. Commands are in [DEVELOPMENT.md](DEVELOPMENT.md).

The tool's value is that its pass and fail verdicts can be trusted. Most testing effort goes into the code that decides those verdicts: task checkers, failure classification and server checks.

Tests will live under [tests/](../tests/README.md): `unit/`, `fixtures/`, `golden/` and `integration/`. Expected workspaces for each task live with the task under [tasks/](../tasks/README.md).

## Kinds of test

### Unit tests

Small, fast tests with no network, no agent and no model server. They cover parsing of agent transcripts and tool calls, server response parsing, failure classification rules, result store reads and writes, and report formatting. Run on every pull request on Linux, Windows and macOS.

### Fixture tests

Every task in the suite ships with at least:

- one known-correct final workspace, which its checker must pass, and
- one known-wrong final workspace for each failure the task is meant to catch, which its checker must fail.

For example, an "edit a file" task needs a wrong workspace where the file is unchanged, because prose with no edit is the failure the project exists to catch. A task without these fixtures is not accepted.

### Golden-file tests

Recorded agent transcripts and server responses are stored as files and replayed through diagnosis. The expected failure category and likely fix are stored next to them. The same approach covers the generated report: a small fixed result store must produce the same table page.

When behaviour changes on purpose, regenerate the golden files in the same pull request and explain the difference in the description. Before a recording is committed, remove API keys, tokens, hostnames and personal paths from it.

### Integration runs

Real agent, real model server, real task suite. These do not run in CI, because CI has no model server. They are run by hand by the maintainer or a contributor, and their results are handled as described in [RESULTS.md](RESULTS.md), not as test results.

## What needs a regression test

A pull request must add or update a test when it:

- fixes a bug in a checker, in failure classification, in a server check or in transcript parsing,
- adds a failure category or changes how one is detected,
- adds a task or changes a task's prompt, fixture or checker,
- changes an agent or server adapter's handling of output,
- changes the result store schema (include a test that reads data written by the previous schema, or a migration test),
- changes the report or public table output.

Documentation-only and configuration-only changes do not need tests.

## Coverage

There is no project-wide coverage percentage gate. A number does not show whether a verdict is right. Instead:

- every checker has fixture tests for each outcome it can return,
- every failure category has at least one golden transcript that produces it,
- coverage may be reported in CI for information, but it does not fail a build.

## Flaky tests

Unit, fixture and golden-file tests must be deterministic. A test that passes and fails without code changes is treated as a bug and either fixed or removed in the next pull request that touches it. Do not retry tests to hide flakiness.
