# config

Implements the setup file and defaults described in [cli.md](../../../docs/specs/cli.md#common-options) and the metadata fields in [results-format.md](../../../docs/specs/results-format.md#setup-fields).

Will hold: the setup file reader (YAML), defaults for limits, repeats and sampling, and the completeness check that marks a setup `incomplete` when required metadata is missing.

Rules:

- The setup file never holds API keys; keys come from the environment only ([SECURITY.md](../../../SECURITY.md)).
- Field names match results-format.md exactly.
