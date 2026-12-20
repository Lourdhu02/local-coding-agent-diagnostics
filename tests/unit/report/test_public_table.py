import json
from pathlib import Path

from record_support import COMPLETE_SETUP, outcome, run_record, standard_outcomes

from local_agent_doctor.report.table import RunBundle, build_table, rejection_reasons, write_table
from local_agent_doctor.store.records import RunStatus, SandboxMode, SetupRecord
from local_agent_doctor.tasks.loader import load_suite
from local_agent_doctor.tasks.locate import default_tasks_root

SUITE = load_suite(default_tasks_root())


def bundle(
    run_id: str,
    day: str,
    status: RunStatus = RunStatus.COMPLETE,
    sandbox: SandboxMode = SandboxMode.CONTAINER,
    suite_version: str = SUITE.version,
) -> RunBundle:
    run = run_record(run_id, day, status, sandbox, suite_version)
    return RunBundle(run, COMPLETE_SETUP, standard_outcomes(run_id))


def test_runs_that_break_the_rules_are_rejected() -> None:
    assert rejection_reasons(bundle("a", "2026-12-19")) == []
    assert "run unsandboxed" in rejection_reasons(
        bundle("b", "2026-12-19", sandbox=SandboxMode.NONE)
    )
    assert "run incomplete" in rejection_reasons(
        bundle("c", "2026-12-19", status=RunStatus.INCOMPLETE)
    )
    partial = RunBundle(
        run_record("d"), SetupRecord("s", {}, False, ("quant_bits",)), standard_outcomes("d")
    )
    assert "setup metadata incomplete" in rejection_reasons(partial)
    errored = RunBundle(
        run_record("e"), COMPLETE_SETUP, [outcome("e", "t01-edit-constant", "error")]
    )
    assert "task runs ended in error" in rejection_reasons(errored)


def test_a_row_needs_two_runs_on_different_days() -> None:
    one = build_table(SUITE, [bundle("a", "2026-12-19")])
    assert one["rows"] == [] and len(one["not_reproduced"]) == 1
    same_day = build_table(SUITE, [bundle("a", "2026-12-19"), bundle("b", "2026-12-19")])
    assert same_day["rows"] == []
    table = build_table(
        SUITE,
        [
            bundle("a", "2026-12-19"),
            bundle("b", "2026-12-20"),
            bundle("c", "2026-12-20", sandbox=SandboxMode.NONE),
            bundle("old", "2026-12-20", suite_version="0.0.9"),
        ],
    )
    [row] = table["rows"]
    assert row["groups"]["edit-file"]["text"] == "2 of 2"
    assert row["groups"]["call-mcp-tool"]["text"] == "n/s"
    assert row["main_failure"] == "bad-arguments"
    assert row["likely_fix"] == "Enable the parser."
    assert row["run_date"] == "2026-12-20"
    assert row["run_ids"] == ["a", "b"]
    assert table["rejected_runs"] == [{"run_id": "c", "reasons": ["run unsandboxed"]}]
    assert table["other_suite_versions"] == ["0.0.9"]


def test_table_files_are_written_per_suite_version(tmp_path: Path) -> None:
    table = build_table(SUITE, [bundle("a", "2026-12-19"), bundle("b", "2026-12-20")])
    folder = write_table(table, tmp_path)
    assert folder == tmp_path / "tables" / SUITE.version
    assert (
        json.loads((folder / "table.json").read_text(encoding="utf-8"))["suite_version"]
        == SUITE.version
    )
    page = (folder / "index.html").read_text(encoding="utf-8")
    assert "https://huggingface.co/Qwen/Qwen3-Coder-30B-A3B-Instruct/tree/abc123" in page
    assert "hsl(120, 60%, 80%)" in page and "n/s" in page
