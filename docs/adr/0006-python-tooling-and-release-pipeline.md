# 0006. Python tooling and release pipeline

- Status: Accepted
- Date: 2026-12-18
- Related: [DEVELOPMENT.md](../DEVELOPMENT.md), [RELEASES.md](../RELEASES.md)

## Context

The tool must be pure Python ([ADR 0003](0003-talk-only-to-model-server-address.md)) and installable in one command. Contributors on Linux, macOS and Windows need the same checks locally as in CI. The maintainer runs several projects and wants the same tooling in each.

## Decision

- **uv** for virtual environments, the lock file (`uv.lock`) and building distributions.
- **ruff** for linting and formatting.
- **mypy** for type checks.
- **pytest** for tests.
- Supported Python versions: 3.11, 3.12 and 3.13, tested on Linux, Windows and macOS.
- **Releases** to PyPI from a GitHub Actions run triggered by a `v*` tag, using trusted publishing (no stored token) and GitHub build provenance attestations.
- **Versioning:** Semantic Versioning. **Changelog:** Keep a Changelog. **Commits and pull request titles:** Conventional Commits, squash-merged into `main`.

## Consequences

- One set of commands in [DEVELOPMENT.md](../DEVELOPMENT.md) and CI.
- Contributors must install uv.
- Until `pyproject.toml` exists, the CI and release workflows detect its absence and skip Python jobs.
- Releases can be verified against the workflow that built them.

## Alternatives considered

- pip and venv with requirements files: no lock file across platforms by default.
- Separate formatter and linter (black, flake8, isort): more configuration for the same result.
- Publishing with a stored PyPI token: a long-lived secret that trusted publishing avoids.
