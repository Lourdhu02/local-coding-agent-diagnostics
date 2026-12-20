import json
from dataclasses import replace

from record_support import COMPLETE_SETUP, outcome, run_record

from local_agent_doctor.report.html_report import RunReportData, render_report
from local_agent_doctor.report.summary import summary_data, summary_text, task_lines
from local_agent_doctor.store.records import ProbeFindingRecord

RUN = run_record("run-1")
OUTCOMES = [
    outcome("run-1", "t03-fix-bug", "pass", repeat=1),
    outcome("run-1", "t03-fix-bug", "fail", "bad-arguments", repeat=2, fix="Enable the parser."),
    outcome("run-1", "t03-fix-bug", "fail", "bad-arguments", repeat=3, fix="Enable the parser."),
    outcome("run-1", "t12-mcp-single-tool", "not-supported", evidence="MCP is not offered"),
    outcome("run-1", "t05-list-files", "error", evidence="server unreachable"),
]
FINDINGS = [
    ProbeFindingRecord(
        "run-1", "tool-call-format", "problem", "tool calls came back as text", "Enable the parser."
    ),
    ProbeFindingRecord("run-1", "slots", "ok", "4 slots"),
]


def test_task_lines_follow_the_cli_wording() -> None:
    lines = {line.short_task: line.text() for line in task_lines(OUTCOMES)}
    assert lines["t03"] == "t03 opencode 1 of 3 pass, 2 fail: bad-arguments"
    assert lines["t12"] == "t12 opencode not supported: MCP is not offered"
    assert lines["t05"] == "t05 opencode 0 of 1 pass, 1 error"


def test_summary_text_lists_problems_and_fixes_once() -> None:
    text = summary_text(RUN, COMPLETE_SETUP, FINDINGS, OUTCOMES)
    assert "tool-call-format: problem" in text
    assert "slots" not in text
    assert text.count("- Enable the parser.") == 1
    assert text.endswith("1 pass, 2 fail, 1 error, 1 not-supported")
    assert "slots: ok" in summary_text(RUN, COMPLETE_SETUP, FINDINGS, OUTCOMES, verbose=True)


def test_summary_data_is_json() -> None:
    data = json.loads(json.dumps(summary_data(RUN, COMPLETE_SETUP, FINDINGS, OUTCOMES)))
    assert data["run"]["run_id"] == "run-1"
    assert data["tasks"][0]["summary"].startswith("t03")
    assert len(data["outcomes"]) == 5


def test_report_escapes_model_output() -> None:
    hostile = outcome(
        "run-1", "t01-edit-constant", "fail", "wrong-result", evidence="<script>alert(1)</script>"
    )
    hostile = replace(hostile, event_log_ref="run-1/x.jsonl")
    page = render_report(
        [
            RunReportData(
                RUN,
                COMPLETE_SETUP,
                FINDINGS,
                [hostile],
                {"run-1/x.jsonl": '{"text": "<img src=x>"}'},
            )
        ]
    )
    assert "<script>" not in page and "<img" not in page
    assert "&lt;script&gt;" in page and "&lt;img src=x&gt;" in page
    assert "Content-Security-Policy" in page
