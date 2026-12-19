# Governance

Local Coding Agent Diagnostics is an independent project maintained through the personal GitHub account [@Lourdhu02](https://github.com/Lourdhu02). No employer, agent vendor, model-server project or hardware vendor controls its roadmap, its releases or what appears in its results table.

## Model

The project has one maintainer, listed in [MAINTAINERS.md](MAINTAINERS.md). The maintainer sets scope, accepts or declines issues, merges pull requests, accepts rows into the public results table and publishes releases. Anyone can propose changes through issues, discussions and pull requests.

## How decisions are made

- **Day-to-day changes** are decided in the issue or pull request, with the reason written there.
- **Design and scope decisions** (a new component, a change to the task suite's scoring, a change to the stored result schema, dropping an agent, anything in the out-of-scope list in [ROADMAP.md](ROADMAP.md)) are recorded as Architecture Decision Records in [docs/adr/](docs/adr/README.md). An ADR is opened as a pull request so others can comment before it is accepted.
- **Results table decisions** (accepting, correcting or retracting a row) follow [docs/RESULTS.md](docs/RESULTS.md) and are made in public on the related issue.

[PLAN.md](PLAN.md) is a starting point, not a promise. Evidence from users, from runs and from maintenance cost can change priorities. Before 1.0.0, breaking changes are allowed in a minor release with a migration note; see [docs/RELEASES.md](docs/RELEASES.md).

## Becoming a maintainer

The project would benefit from a second maintainer, especially someone with access to hardware other than DGX Spark. The path is:

1. **Contributor:** pull requests, result submissions, task proposals or reviews.
2. **Triager:** after several useful contributions over about three months, the maintainer may offer GitHub's triage role, which allows labelling, closing and assigning issues.
3. **Maintainer:** after a further period of reliable triage or review, the maintainer may offer write access for agreed areas (for example `area/servers` or `area/results`). The scope is recorded in [MAINTAINERS.md](MAINTAINERS.md) before access is granted, and a second maintainer is added as a code owner for those paths.

Access can be withdrawn after long inactivity or a Code of Conduct breach. Inactive maintainers are moved to an emeritus list with thanks.

## Continuity

If the maintainer has to step away:

- The maintainer will post a pinned issue saying how long, and which areas are paused. Results submissions and releases are paused during that time; issues stay open.
- If the maintainer expects not to return, they will first offer maintenance to an active triager or maintainer. If someone accepts, the repository is transferred or access is granted, and the change is announced in a pinned issue and in the README.
- If nobody takes it on, the project is archived as described below.
- The maintainer keeps two-factor authentication and recovery codes for the account, and the PyPI project will have a second owner once a second maintainer exists.

## Archiving

Before archiving, the maintainer will publish a final status notice in the README, a final release if there are unreleased fixes, the last date the results table was updated, known risks, and links to any active forks. An archived repository will not be described as maintained.

## Changing this document

Changes to governance are made by pull request, open for at least 14 days for comment, and noted in [CHANGELOG.md](CHANGELOG.md).
