# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html). Release steps are in [docs/RELEASES.md](docs/RELEASES.md).

## [Unreleased]

### Added

- Project plan, research notes and roadmap.
- Contribution, governance, security and support policies.
- Proposed architecture, test methodology and results table policy.
- Architecture decision records.
- Issue forms, discussion forms, labels and GitHub Actions workflows that skip Python jobs until a package exists.
- Research checked on 18 December 2026, with sources and evidence marks, in `docs/research/`.
- Draft v0.1 specs in `docs/specs/`: functional spec, task suite, CLI, results format and adapter contracts.
- Proposed decision records 0007 to 0010: agents for v0.1, container per task run, package name, and Harbor as a possible runner.
- Folder skeleton with a README in each folder: `src/local_agent_doctor/`, `tasks/` (20 tasks), `tests/`, `results/`, `examples/`, `scripts/` and `skill/`.

### Changed

- Plan, roadmap, README, methodology, results policy and architecture updated after the research: narrower gap, API surface as a table column, seven task groups, new failure categories, and probes reduced to what diagnosis needs.

[Unreleased]: https://github.com/Lourdhu02/local-coding-agent-diagnostics/commits/main
