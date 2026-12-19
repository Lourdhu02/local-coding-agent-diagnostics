# store

Implements [results-format.md](../../../docs/specs/results-format.md): the SQLite store, result file export with secrets and personal paths removed, and import.

Shared with vlm-object-detection-benchmark ([ADR 0004](../../../docs/adr/0004-share-components-with-vlm-benchmark.md)); how the code is shared is still open.

Rules: a schema change bumps the schema version and ships a migration and a test that reads data from the previous version.
