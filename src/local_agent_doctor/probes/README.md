# probes

Implements the probes in [adapters.md](../../../docs/specs/adapters.md#probes).

Will hold: one module per probe (API surfaces, structured tool calls, many tools, context limit, slots, reasoning output), each returning a finding and, when it finds a problem, a likely fix worded as in [RESULTS.md](../../../docs/RESULTS.md#how-a-likely-fix-is-worded).

Rules:

- Probes send small requests only and never load or unload models.
- Deeper server testing is out of scope; the report links to tool-eval-bench ([competitors.md](../../../docs/research/competitors.md)).
