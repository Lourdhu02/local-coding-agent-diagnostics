<!-- Title must follow Conventional Commits, for example: fix(scoring): count a prose-only answer as a failed edit -->

## Problem

Closes #

What problem does this solve? For features, link the accepted issue.

## Change

What changed. Call out any change to CLI output, the result file format, the result store schema, the task suite or the list of supported agents and servers.

## Verification

Exact commands you ran and their results. For changes to tasks, checkers or classification, name the fixture and golden-file tests added. If you did an integration run, give the agent, model, quant, server and versions.

## Compatibility

Does this change existing behaviour, stored results or the task suite version? If so, describe the migration and add the `breaking-change` label.

## Checklist

- [ ] The title follows Conventional Commits.
- [ ] The change is focused on one problem and linked to an issue where one exists.
- [ ] Tests are added or updated as docs/TESTING.md requires.
- [ ] Documentation and the `Unreleased` section of CHANGELOG.md are updated if users will notice.
- [ ] No API keys, tokens, hostnames, personal paths, private data, model weights or employer material are included, including in recorded transcripts.
- [ ] Any claim that a setup passes or fails is backed by a recorded run.
