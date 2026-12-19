# report

Implements the local report and the public table in [results-format.md](../../../docs/specs/results-format.md#public-table-schema) and the policy in [RESULTS.md](../../../docs/RESULTS.md).

Will hold: the static HTML report, the heatmap table page, and the table data files written under [results/](../../../results/README.md).

Rules: all model output and transcripts are escaped before they reach HTML ([SECURITY.md](../../../SECURITY.md)).
