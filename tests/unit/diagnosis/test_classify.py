from local_agent_doctor.agents.events import (
    EndReason,
    Event,
    EventLog,
    FileChangeKind,
    ToolStatus,
    api_error,
    assistant_text,
    end,
    file_change,
    tool_call,
    tool_result,
)
from local_agent_doctor.diagnosis.categories import PRECEDENCE, Category
from local_agent_doctor.diagnosis.classify import Signals, classify
from local_agent_doctor.process import ProcessResult
from local_agent_doctor.scoring.checker import CheckReport
from local_agent_doctor.scoring.checks import CheckFailure

FAILED = CheckReport((CheckFailure("replaced", "settings.py is unchanged"),))
CLEAN_EXIT = ProcessResult(exit_code=0, stdout="", stderr="")
EDIT = [tool_call("edit", {"path": "a.txt"}, "c1"), tool_result("c1", ToolStatus.OK)]


def diagnose(
    events: list[Event], process: ProcessResult = CLEAN_EXIT, check: CheckReport = FAILED
) -> Category:
    return classify(Signals(events=EventLog(events), process=process, check=check)).category


def test_precedence_follows_the_methodology_table() -> None:
    assert PRECEDENCE[0] is Category.API_INCOMPATIBLE
    assert PRECEDENCE[-1] is Category.AGENT_CRASH
    assert len(PRECEDENCE) == 12


def test_http_400_naming_a_field_is_api_incompatible() -> None:
    events = [
        api_error(400, "invalid_request_error", "unknown field: betas"),
        end(EndReason.FINISHED),
    ]
    assert diagnose(events) is Category.API_INCOMPATIBLE


def test_http_400_about_context_is_context_exceeded() -> None:
    message = "This model's maximum context length is 8192 tokens"
    assert diagnose([api_error(400, "invalid_request_error", message)]) is Category.CONTEXT_EXCEEDED


def test_context_error_on_stderr_is_context_exceeded() -> None:
    process = ProcessResult(exit_code=1, stdout="", stderr="error: prompt is too long")
    assert diagnose([], process) is Category.CONTEXT_EXCEEDED


def test_empty_reply_is_empty_response() -> None:
    assert diagnose([end(EndReason.FINISHED, "")]) is Category.EMPTY_RESPONSE


def test_tool_status_categories() -> None:
    unknown = [
        tool_call("nope", {}, "c1"),
        tool_result("c1", ToolStatus.UNKNOWN_TOOL),
        end(EndReason.FINISHED),
    ]
    invalid = [
        tool_call("edit", "{", "c1"),
        tool_result("c1", ToolStatus.INVALID_ARGUMENTS),
        end(EndReason.FINISHED),
    ]
    assert diagnose(unknown) is Category.UNKNOWN_TOOL
    assert diagnose(invalid) is Category.MALFORMED_TOOL_CALL


def test_tool_call_markup_in_text_is_tool_call_as_text() -> None:
    text = '<tool_call>{"name": "edit", "arguments": {}}</tool_call>'
    assert (
        diagnose([assistant_text(text), end(EndReason.FINISHED, text)])
        is Category.TOOL_CALL_AS_TEXT
    )
    bare = '{"name": "write", "arguments": {"path": "a"}}'
    assert diagnose([assistant_text(bare), end(EndReason.FINISHED)]) is Category.TOOL_CALL_AS_TEXT


def test_check_hint_gives_bad_arguments() -> None:
    check = CheckReport((CheckFailure("no-similar-path", "x  y exists", Category.BAD_ARGUMENTS),))
    assert diagnose([*EDIT, end(EndReason.FINISHED)], check=check) is Category.BAD_ARGUMENTS


def test_prose_and_wrong_result_need_a_finished_run() -> None:
    assert diagnose([assistant_text("Change 30 to 45."), end(EndReason.FINISHED, "Done")]) is (
        Category.PROSE_NO_EDIT
    )
    changed = [*EDIT, file_change("a.txt", FileChangeKind.MODIFY), end(EndReason.FINISHED)]
    assert diagnose(changed) is Category.WRONG_RESULT


def test_limits_errors_and_crashes() -> None:
    timed_out = ProcessResult(exit_code=None, stdout="", stderr="", timed_out=True)
    assert diagnose(EDIT, timed_out) is Category.TIMEOUT
    assert diagnose([*EDIT, end(EndReason.LIMIT)]) is Category.TIMEOUT
    crashed = ProcessResult(exit_code=1, stdout="", stderr="")
    assert diagnose([*EDIT, api_error(502, "server_error", "Bad Gateway")], crashed) is (
        Category.SERVER_ERROR
    )
    assert diagnose(EDIT, crashed) is Category.AGENT_CRASH
    assert diagnose([*EDIT, end(EndReason.CRASH, "panic")]) is Category.AGENT_CRASH


def test_unfinished_clean_exit_falls_back_to_wrong_result() -> None:
    assert diagnose(EDIT) is Category.WRONG_RESULT
