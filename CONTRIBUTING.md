# Contributing

Thanks for your interest. The project is pre-release and has no code yet, so the most useful help right now is evidence and review, not pull requests with code. Read [PLAN.md](PLAN.md) and [ROADMAP.md](ROADMAP.md) first, then search existing issues and discussions.

## Ways to help before code exists

- **Report an agent failure you have seen** with a local model: agent, model, quant, server, their versions and what went wrong. Use the "Result submission" issue form and mark it as a manual observation.
- **Confirm headless mode** for an agent against a local endpoint. Codex is the open question. Include the exact command, versions and output.
- **Propose a task** for the suite. It must be small, have exactly one right answer that a script can check, and exercise one action: edit a file, edit several files, run a command, call an MCP tool, start a sub-agent, handle a long context or chain several steps. See [docs/specs/task-suite.md](docs/specs/task-suite.md) for the current tasks.
- **Request an agent or model server** with the "Agent or server request" form.
- **Review the method** in [docs/METHODOLOGY.md](docs/METHODOLOGY.md) and [docs/RESULTS.md](docs/RESULTS.md). Open a discussion or a docs pull request.

## Issues first

- **Bugs:** use the bug form. Include versions, the exact command and a minimal reproducer. Remove API keys, tokens and private paths from logs.
- **Features, new tasks and scope changes:** open an issue and wait for the `status/accepted` label before writing code. A pull request for an unaccepted feature may be closed so that nobody loses work on something that does not fit.
- **Small fixes** to typos, broken links or wording can go straight to a pull request.
- **Security issues:** follow [SECURITY.md](SECURITY.md). Do not open a public issue.

[RESEARCH.md](RESEARCH.md) contains dated estimates and claims marked `[S]` (search summary only) or `[I]` (inference). Verify a claim before building on it, and keep its mark if you quote it.

## Good first issues

Issues labelled `good first issue` are scoped so that someone new to the project can finish them without knowing the whole design. Comment on the issue to claim it and the maintainer will assign you. If there is no update for 14 days, the issue may be unassigned so someone else can pick it up. Ask questions in the issue rather than guessing.

## Pull requests

1. Fork the repository and branch from `main`. See [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) for setup, branch names and the local checks that CI runs.
2. Keep one problem per pull request. Link the issue.
3. Add a regression test for any behaviour change. [docs/TESTING.md](docs/TESTING.md) says what needs one.
4. Update documentation and add a line under `Unreleased` in [CHANGELOG.md](CHANGELOG.md) when users will notice the change.
5. Fill in the pull request template, including the exact commands you ran.

### Commit messages and pull request titles

Use [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/). Pull requests are squash-merged, so the pull request title becomes the commit on `main` and must follow the format too.

```text
<type>(<optional scope>): <summary in the imperative>
```

Types: `feat`, `fix`, `docs`, `test`, `refactor`, `perf`, `build`, `ci`, `chore`. Scopes match the area labels: `tasks`, `agents`, `servers`, `scoring`, `results`, `report`. Mark a breaking change with `!` after the type and a `BREAKING CHANGE:` footer. Examples:

```text
feat(agents): add headless OpenCode adapter
fix(scoring): count a prose-only answer as a failed edit
docs(results): explain how a row is retracted
```

## Results claims

Do not claim that an agent, model, quant or server passes or fails a task without a recorded real run. Results enter the public table only through the process in [docs/RESULTS.md](docs/RESULTS.md).

## What not to submit

- Credentials, API keys, tokens or private endpoints, including inside logs and recorded transcripts.
- Private datasets or code you cannot share.
- Model weights, or files derived from them, without the right to redistribute them.
- Material belonging to an employer.

## Review

The project has one maintainer, so these are targets, not guarantees:

| Item | First response target |
|---|---|
| New issue | 7 days |
| Pull request | 7 days |
| Result submission | 14 days |
| Security report | See [SECURITY.md](SECURITY.md) |

Review checks scope against the roadmap, correctness, tests, effect on stored results and the public table, security of task execution, and documentation. Approval of an idea is not a promise to merge a particular implementation. If a pull request is waiting on you for 30 days, it may be closed; you are welcome to reopen it.

## Licence and credit

Contributions are accepted under the repository's [MIT licence](LICENSE). There is no contributor licence agreement and no sign-off requirement. Only submit work you have the right to share. Contributors are credited in Git history and release notes; see [CONTRIBUTORS.md](CONTRIBUTORS.md).

Everyone taking part follows the [Code of Conduct](CODE_OF_CONDUCT.md).
