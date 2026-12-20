# Development

The package is `local-agent-doctor`, in `src/local_agent_doctor/`, built with hatchling and locked in `uv.lock`. Tooling is recorded in [ADR 0006](adr/0006-python-tooling-and-release-pipeline.md).

## Prerequisites

- Python 3.11, 3.12 or 3.13.
- [uv](https://docs.astral.sh/uv/) for environments, the lock file and builds.
- Git.
- For integration runs only: at least one supported agent installed (Claude Code, OpenCode, Codex) and a local model server you can reach. Unit and fixture tests need neither.

## Setup

```sh
uv sync            # create .venv and install the locked dependencies
uv run pytest      # confirm the test suite passes before you change anything
```

Add a dependency with `uv add <package>` (or `uv add --dev <package>` for tooling) and commit the updated `uv.lock` in the same pull request. Do not edit `uv.lock` by hand.

## Local checks

These are the same commands CI runs in [.github/workflows/ci.yml](../.github/workflows/ci.yml). Run them before you push:

```sh
uv sync --locked
uv run ruff format --check .
uv run ruff check .
uv run mypy .
uv run pytest
```

To fix formatting and safe lint issues: `uv run ruff format .` then `uv run ruff check --fix .`. To check the package builds: `uv build`. The wheel includes the `tasks/` folder as `local_agent_doctor/suite`.

## Running from a checkout

```sh
uv run local-agent-doctor --help
uv run local-agent-doctor tasks
uv run local-agent-doctor probe --server http://127.0.0.1:8000 --store scratch.sqlite
```

Use `--store` with a throwaway file while developing so the store in your user data folder stays clean. Tests never start a tool, a container, a model server or a network request: they use the fake process runner in `tests/fixtures/fake_process_support.py`, the fake tool in `tests/fixtures/fake_tool_support.py` and `httpx.MockTransport` routes from `tests/fixtures/fake_server_support.py`.

Integration runs against real agents and a real model server are not part of CI, because CI has no model server. Describe any integration run you did in the pull request, with the metadata listed in [METHODOLOGY.md](METHODOLOGY.md). Never point a test at a cloud endpoint with a real API key.

## Branches and parallel work

- `main` is the integration branch and should stay releasable once software exists.
- Use short-lived `feat/<topic>`, `fix/<topic>`, `docs/<topic>`, `test/<topic>` or `chore/<topic>` branches, each with one purpose.
- Use a separate Git worktree for parallel tasks. Do not share a working tree between active branches.
- Create `release/vX.Y` only when a supported release line needs backports. Do not keep an idle release branch.
- Tag published versions as `vX.Y.Z`. Never move or delete a published tag.

Example from the repository root:

```sh
git fetch origin
git switch main
git pull --ff-only
git worktree add .worktrees/issue-123 -b fix/issue-123 main
git worktree list
```

Run checks and commit inside `.worktrees/issue-123`. After the pull request is merged and the worktree has no uncommitted changes:

```sh
git worktree remove .worktrees/issue-123
git branch -d fix/issue-123
git worktree prune
```

The `.worktrees/` directory is ignored. Keep worktrees inside this repository so that branches and virtual environments do not cross into the sibling projects. Run `git status` before switching or removing a worktree.

## Commits

Commit messages and pull request titles follow Conventional Commits; the types, scopes and examples are in [CONTRIBUTING.md](../CONTRIBUTING.md#commit-messages-and-pull-request-titles). Pull requests are squash-merged into `main`, so the pull request title is what ends up in history.

### Commit identity (maintainer)

Commits to this repository must use the `Lourdhu02` identity. Before committing, check both:

```sh
git var GIT_AUTHOR_IDENT
git var GIT_COMMITTER_IDENT
```

If either shows another name or email, set the identity for this repository only with `git config user.name` and `git config user.email` (without `--global`). Never rely on the machine's global Git author, and never change global Git configuration for this project.

Contributors should commit under their own identity.

## Pull requests

A change should have a clear problem, a focused diff, relevant tests and updated documentation. Prefer a small follow-up pull request to unrelated cleanup in the same diff. Resolve review comments before merging. Do not merge while a required check fails.

### Branch protection

When the repository is on GitHub, add a ruleset for `main`: pull requests required, squash merge only, no force pushes, no deletion, linear history, and the `CI` and `Docs` workflows as required checks once they run real jobs. A solo maintainer cannot get a second review, so the maintainer opens a pull request for every change and leaves a short self-review comment before merging. Restrict who can create `v*` tags.

## Backports and conflicts

Fix `main` first. If a supported release line also needs the fix, cherry-pick the merged commit onto a branch from `release/vX.Y`, run that line's checks, and open a separate backport pull request. Resolve conflicts in the backport branch and record any behaviour differences. Do not merge one release branch into another.
