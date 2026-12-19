# Maintaining

How issues, pull requests and result submissions are handled. Written for the maintainer and for future triagers.

## Labels

[.github/labels.yml](../.github/labels.yml) is the single source of truth for label names, colours and descriptions. Change labels there first, in a pull request, then apply them. With the GitHub CLI, for each entry:

```sh
gh label create "<name>" --color "<colour>" --description "<description>" --force
```

`--force` updates an existing label. Delete GitHub's default labels that are not in the file (`bug`, `enhancement`, `documentation`, `question`, `invalid`) after moving any issues to the new labels.

| Label | Meaning |
|---|---|
| `type/bug` | Something does not work as documented |
| `type/feature` | New capability, task, agent or server |
| `type/docs` | Documentation only |
| `type/chore` | Maintenance, dependencies, CI |
| `status/needs-triage` | Not yet reviewed by a maintainer. Added by issue forms |
| `status/needs-info` | Waiting on the reporter |
| `status/accepted` | In scope; a pull request is welcome |
| `status/blocked` | Waiting on something outside this repository, such as an agent or server release |
| `good first issue` | Small, well described, no deep design knowledge needed |
| `help wanted` | The maintainer will not get to this soon; outside help welcome |
| `priority/high` | Blocks a release or makes results wrong |
| `breaking-change` | Changes the public contract in [RELEASES.md](RELEASES.md) |
| `security` | Security hardening. Vulnerabilities go through private reporting, not issues |
| `duplicate` | Same as another issue, linked in a comment |
| `wontfix` | Out of scope or declined, with the reason in a comment |
| `area/tasks` | Task suite, fixtures and checkers |
| `area/agents` | Agent adapters |
| `area/servers` | Model-server adapters and server checks |
| `area/scoring` | Pass and fail rules, failure categories, likely fixes |
| `area/results` | Result store, submissions and the public table data |
| `area/report` | Generated report and table page |

Every open issue should have one `type/` label, one `status/` label and at least one `area/` label once triaged. Pull request labels drive the release notes categories in [.github/release.yml](../.github/release.yml).

## Triage

Work through issues labelled `status/needs-triage`, oldest first:

1. Is it a security report? Hide or delete sensitive details, ask the reporter to use private reporting, and lock if needed.
2. Is it a question? Convert it to a discussion.
3. Is it a duplicate? Label `duplicate`, link the original, close.
4. Is it out of scope? Check the out-of-scope list in [ROADMAP.md](../ROADMAP.md). Label `wontfix`, explain, close.
5. Does it lack the versions or steps needed? Label `status/needs-info` and say exactly what is missing.
6. Otherwise set `type/` and `area/` labels, replace `status/needs-triage` with `status/accepted` or `status/blocked`, and add `good first issue` or `help wanted` if they fit.

Result submissions follow [RESULTS.md](RESULTS.md). Requests for new agents or servers are checked against [ADR 0003](adr/0003-talk-only-to-model-server-address.md): a server that cannot be reached through an address is out of scope.

## Response targets

Targets, not guarantees, matching [CONTRIBUTING.md](../CONTRIBUTING.md#review):

| Item | First response | Decision |
|---|---|---|
| Issue | 7 days | 30 days |
| Pull request | 7 days | 30 days after review is answered |
| Result submission | 14 days | Depends on reproduction |
| Security report | 7 days | See [SECURITY.md](../SECURITY.md) |

## Closing and stale policy

There is no stale bot. Once a month, the maintainer reviews:

- issues with `status/needs-info` and no reply for 30 days: close with a note that they can be reopened with the missing information,
- pull requests waiting on the author for 30 days: close with thanks, keeping the branch reference,
- assigned `good first issue` items with no update for 14 days: unassign.

Issues that are accepted but not yet done stay open, however old. Every close has a comment saying why.

## Duplicates

Search before labelling. Close the newer issue unless it has the better reproducer; then close the older one and link both ways. Copy any new details from the duplicate into the issue that stays open.

## Merging

Squash merge only. Check that the pull request title follows Conventional Commits, because it becomes the commit message. Check that the change has the tests [TESTING.md](TESTING.md) requires and a changelog entry if users will notice it.

## Workflow actions

Actions are referenced by major version tag. OpenSSF Scorecard will flag this; pinning to full commit SHAs, updated by Dependabot, is a planned hardening step before the first release.
