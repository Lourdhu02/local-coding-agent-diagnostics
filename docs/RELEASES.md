# Releases and support

This is the release policy for future software. No version has been published yet, and the release workflow skips every job until `pyproject.toml` exists.

## Versioning

The package follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html). Before `1.0.0`, incompatible changes may occur in a new minor version and are called out in the changelog and release notes. After `1.0.0`, an incompatible change to the public contract requires a major version unless a documented deprecation path applies.

The public contract is:

- CLI commands, flags and exit codes,
- JSON output and the result file format used for submissions,
- the SQLite result store schema,
- documented configuration,
- the list of supported agents and model servers.

### Task suite version

The task suite has its own version, recorded with every run. Changing a task's prompt, fixture, checker or limits, or adding or removing a task, bumps the suite version. Results from different suite versions are never shown in the same table column; see [RESULTS.md](RESULTS.md). A suite version change is noted in the changelog under its own heading.

## Release candidates

Publish a release candidate (`vX.Y.Z-rc.N`, built as `X.Y.ZrcN` on PyPI) when the result store schema, the result file format or the task suite version changes, and before `1.0.0`. Leave a candidate out for at least 7 days and run it on at least one setup other than the maintainer's DGX Spark machines if a contributor can.

## Release checklist

1. Open a release issue titled `release: vX.Y.Z` and link the milestone.
2. Confirm no open issue labelled `priority/high` or `security` targets this release.
3. Review dependency updates and licences of new dependencies.
4. Confirm CI passes on `main` for the commit to be released.
5. Do an integration run of the full suite with each supported agent against at least one supported server, from a clean install of the built wheel.
6. Move `Unreleased` entries in [CHANGELOG.md](../CHANGELOG.md) under the new version and date, and update compare links.
7. Update the supported agents, servers and Python versions in the README if they changed.
8. Merge the release pull request (`chore(release): vX.Y.Z`).
9. Tag the merge commit `vX.Y.Z` and push the tag. The [release workflow](../.github/workflows/release.yml) builds with `uv build`, attests build provenance and publishes to PyPI.
10. Create the GitHub release from the tag. Use the generated notes (categories come from [.github/release.yml](../.github/release.yml)), then add the changelog section, known issues and contributor credits.
11. Install the published version in a fresh environment and run one task end to end.
12. Close the release issue and milestone.

If a release is broken, do not delete or move the tag, and do not reuse the version. Yank it on PyPI if needed and publish a new patch version.

## Publishing and provenance

- PyPI publishing uses [trusted publishing](https://docs.pypi.org/trusted-publishers/): PyPI trusts the `release.yml` workflow in this repository running in the `pypi` environment. No PyPI API token is stored in GitHub.
- The `pypi` GitHub environment is limited to `v*` tags and requires the maintainer's approval before the publish job runs.
- Each build is attested with GitHub build provenance. Anyone can verify a downloaded file with `gh attestation verify <file> --repo Lourdhu02/local-coding-agent-diagnostics`.
- Before the first release, the PyPI trusted publisher must be configured as a pending publisher for the chosen package name. The name is not decided.

## Support window

| Line | Support |
|---|---|
| Latest 0.x minor | Bug and security fixes |
| Older 0.x | None, upgrade |
| After 1.0.0, latest major | Bug and security fixes |
| After 1.0.0, previous major | Security fixes for 6 months after the next major, if the maintainer has capacity; the end date is stated in the release notes |

No version is long-term support by default. An LTS line would need a written support window, supported platforms and a backport policy before release.

Security fixes are handled privately first, then disclosed with a fixed release or advisory; see [SECURITY.md](../SECURITY.md). A patch for an older supported line gets its own checks and tag.

## Archiving

Before archiving, publish a final status notice, known risks, the date of the last results table update and a path for community forks. See [GOVERNANCE.md](../GOVERNANCE.md#archiving).
