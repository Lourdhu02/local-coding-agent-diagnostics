# results

Where the published results table and its raw data will live. There are no results yet. Policy: [docs/RESULTS.md](../docs/RESULTS.md). Format: [docs/specs/results-format.md](../docs/specs/results-format.md).

| Folder | Holds |
|---|---|
| [runs/](runs/README.md) | Result files of accepted runs, one archive per run |
| [tables/](tables/README.md) | Generated table data and page, one set per task suite version |
| [submitted/](submitted/README.md) | Community submissions not yet reproduced |
| [retracted/](retracted/README.md) | Retracted rows with date and reason |

## Format rules

- Everything here is written by the tool (`export` and `table` commands), never edited by hand. Corrections go through the process in RESULTS.md and leave a dated note.
- Result file names: `<date>_<model>_<quant>_<server>_<run_id>`, lower case, hyphens only, date as YYYY-MM-DD.
- Rows from different task suite versions never share a table.
- No file here may contain keys, hostnames or personal paths. Review checks this before merge.
- Result data is published under the repository licence.
