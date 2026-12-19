# tests

Implements the test plan in [docs/TESTING.md](../docs/TESTING.md). Commands are in [docs/DEVELOPMENT.md](../docs/DEVELOPMENT.md).

| Folder | Kind | Runs in CI |
|---|---|---|
| [unit/](unit/README.md) | Small tests with no network, agent or server | Yes, Linux, Windows and macOS |
| [fixtures/](fixtures/README.md) | Checker tests against known-correct and known-wrong workspaces | Yes |
| [golden/](golden/README.md) | Recorded transcripts and server replies replayed through diagnosis and report | Yes |
| [integration/](integration/README.md) | Real agent, real server; run by hand | No |

## Naming rules

- Test files mirror the module they test: a test for `diagnosis` lives under `unit/diagnosis/`.
- One test file per module file, prefixed `test_`.
- Recorded data never contains keys, tokens, hostnames or personal paths ([SECURITY.md](../SECURITY.md)).
