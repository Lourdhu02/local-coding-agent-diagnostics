# golden

Golden-file tests ([TESTING.md](../../docs/TESTING.md#golden-file-tests)): recorded agent event streams and server replies, each with the expected failure category and likely fix stored next to it; and a small fixed store that must produce the same table page.

Naming: `<agent>/<category>/<short-description>/` with the recording and the expected result inside.

Rules:

- Every failure category in [METHODOLOGY.md](../../docs/METHODOLOGY.md#failure-categories) has at least one recording.
- Recordings are cleaned of keys, tokens, hostnames and personal paths before commit.
- When behaviour changes on purpose, regenerate in the same pull request and explain the difference.
