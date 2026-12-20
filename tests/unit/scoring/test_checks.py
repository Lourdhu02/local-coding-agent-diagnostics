from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from local_agent_doctor.agents.events import EventKind, EventLog, command
from local_agent_doctor.diagnosis.categories import Category
from local_agent_doctor.process import ProcessResult
from local_agent_doctor.scoring.checks import CHECKS, CheckSpecError
from local_agent_doctor.scoring.context import CheckContext, McpCall, read_mcp_log, snapshot_files


def make_context(tmp_path: Path, files: dict[str, str], **extra: Any) -> CheckContext:
    for relative, content in files.items():
        target = tmp_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content.encode("utf-8"))
    return CheckContext(workspace=tmp_path, original=snapshot_files(tmp_path), **extra)


def write(context: CheckContext, relative: str, content: str) -> None:
    target = context.workspace / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(content.encode("utf-8"))


def run(kind: str, context: CheckContext, **params: Any) -> Any:
    return CHECKS[kind](context, params)


def test_replaced_passes_tolerates_crlf_and_reports_truncation(tmp_path: Path) -> None:
    context = make_context(tmp_path, {"a.txt": "one\ntwo\nthree\n" * 20})
    params = {"path": "a.txt", "replacements": [["one\ntwo\nthree\n" * 20, "ONE\n" * 20]]}
    assert run("replaced", context, **params) is not None
    write(context, "a.txt", "ONE\r\n" * 20)
    assert run("replaced", context, **params) is None
    write(context, "a.txt", "ONE\n")
    failure = run("replaced", context, **params)
    assert "truncated" in failure.detail


def test_replaced_rejects_ambiguous_specification(tmp_path: Path) -> None:
    context = make_context(tmp_path, {"a.txt": "x x"})
    with pytest.raises(CheckSpecError):
        run("replaced", context, path="a.txt", replacements=[["x", "y"]])


def test_missing_file_with_similar_new_path_suggests_bad_arguments(tmp_path: Path) -> None:
    context = make_context(tmp_path, {"README.md": "x"})
    write(context, "docs/NOTICE", "a\nb\n")
    failure = run("file-lines", context, path="NOTICE", lines=["a", "b"])
    assert failure.hint is Category.BAD_ARGUMENTS
    write(context, "NOTICE", "a\r\nb")
    assert run("file-lines", context, path="NOTICE", lines=["a", "b"]) is None


def test_answer_strips_quotes_and_accepts_basename(tmp_path: Path) -> None:
    context = make_context(tmp_path, {}, facts={"needle_file": "note_04.txt"})
    write(context, "answer.txt", "`notes/note_04.txt`\n")
    assert run("answer", context, fact="needle_file", basename=True) is None
    assert run("answer", context, fact="needle_file") is not None
    with pytest.raises(CheckSpecError):
        run("answer", context, fact="unknown")


def test_no_escapes_flags_escaped_unicode(tmp_path: Path) -> None:
    context = make_context(tmp_path, {"g.txt": "caf\\u00e9"})
    assert run("no-escapes", context, path="g.txt").hint is Category.BAD_ARGUMENTS
    write(context, "g.txt", "café")
    assert run("no-escapes", context, path="g.txt") is None


def test_json_checks_report_invalid_json_as_bad_arguments(tmp_path: Path) -> None:
    context = make_context(tmp_path, {"s.json": '{"fields": [{"name": "a", "default": 1}]}'})
    params = {"path": "s.json", "list": "fields", "match": {"name": "a"}, "expect": {"default": 1}}
    assert run("json-entry", context, **params) is None
    write(context, "s.json", "{broken")
    assert run("json-entry", context, **params).hint is Category.BAD_ARGUMENTS
    assert run("json-key", context, path="s.json", key="a", value=1) is not None


def test_ini_key_check(tmp_path: Path) -> None:
    context = make_context(tmp_path, {"c.ini": "[report]\noutput_format = csv\n"})
    params = {"path": "c.ini", "section": "report", "key": "output_format", "value": "csv"}
    assert run("ini-key", context, **params) is None
    write(context, "c.ini", "[report\n")
    assert run("ini-key", context, **params).hint is Category.BAD_ARGUMENTS


def test_script_passes_runs_through_the_given_runner(tmp_path: Path) -> None:
    calls: list[Sequence[str]] = []

    def fake_python(args: Sequence[str]) -> ProcessResult:
        calls.append(args)
        return ProcessResult(exit_code=1, stdout="", stderr="FAIL: broken\n")

    context = make_context(tmp_path, {"check.py": "print(1)\n"}, run_python=fake_python)
    failure = run("script-passes", context, script="check.py")
    assert calls == [["check.py"]]
    assert "FAIL: broken" in failure.detail
    write(context, "check.py", "print(2)\n")
    assert "changed" in run("script-passes", context, script="check.py").detail


def test_only_changed_ignores_new_files(tmp_path: Path) -> None:
    context = make_context(tmp_path, {"a.txt": "a", "b.txt": "b"})
    write(context, "a.txt", "A")
    write(context, "new.txt", "n")
    assert run("only-changed", context, paths=["a.txt"]) is None
    write(context, "b.txt", "B")
    assert run("only-changed", context, paths=["a.txt"]) is not None


def test_event_checks_read_the_normalised_log(tmp_path: Path) -> None:
    empty = make_context(tmp_path, {})
    assert run("event-command", empty) is not None
    assert run("event-subagent", empty).hint is Category.WRONG_RESULT
    with_command = CheckContext(
        workspace=tmp_path, original={}, events=EventLog([command("python x.py", 0)])
    )
    assert run("event-command", with_command) is None
    assert with_command.events.of_kind(EventKind.COMMAND)


def test_mcp_valid_call_compares_lists_without_order(tmp_path: Path) -> None:
    expected = {"ticket": {"labels": ["a", "b"], "estimate_hours": 6}}
    call = McpCall(
        tool="create_ticket", arguments={"ticket": {"labels": ["b", "a"], "estimate_hours": 6}}
    )
    context = CheckContext(workspace=tmp_path, original={}, mcp_calls=[call])
    assert run("mcp-valid-call", context, tool="create_ticket", arguments=expected) is None
    as_text = McpCall(
        tool="create_ticket", arguments={"ticket": {"labels": ["a", "b"], "estimate_hours": "6"}}
    )
    context = CheckContext(workspace=tmp_path, original={}, mcp_calls=[as_text])
    failure = run("mcp-valid-call", context, tool="create_ticket", arguments=expected)
    assert failure.hint is Category.BAD_ARGUMENTS


def test_mcp_log_reader_skips_broken_lines(tmp_path: Path) -> None:
    log = tmp_path / "calls.jsonl"
    log.write_text(
        '{"tool": "fetch_word", "arguments": {}, "valid": true, "errors": []}\nnot json\n\n',
        encoding="utf-8",
    )
    assert read_mcp_log(log) == [McpCall(tool="fetch_word", arguments={}, valid=True)]
    assert read_mcp_log(tmp_path / "absent.jsonl") == []
