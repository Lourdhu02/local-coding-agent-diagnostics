from local_agent_doctor.agents.events import (
    EndReason,
    EventLog,
    ToolStatus,
    api_error,
    end,
    tool_result,
)
from local_agent_doctor.diagnosis.categories import Category
from local_agent_doctor.process import ProcessResult
from local_agent_doctor.scoring.checker import CheckReport
from local_agent_doctor.scoring.checks import CheckFailure
from local_agent_doctor.scoring.outcomes import Outcome
from local_agent_doctor.scoring.verdict import CONNECTION_ERROR, judge, not_supported

PASSED = CheckReport()
FAILED = CheckReport((CheckFailure("answer", "answer.txt is missing"),))
CLEAN = ProcessResult(exit_code=0, stdout="", stderr="")


def test_pass_needs_a_passing_check_within_the_limit() -> None:
    assert judge(CLEAN, EventLog([end(EndReason.FINISHED)]), PASSED).outcome is Outcome.PASS
    timed_out = ProcessResult(exit_code=None, stdout="", stderr="", timed_out=True)
    verdict = judge(timed_out, EventLog(), PASSED)
    assert (verdict.outcome, verdict.category) == (Outcome.FAIL, Category.TIMEOUT)


def test_start_failure_is_an_error_with_agent_crash() -> None:
    missing = ProcessResult(exit_code=None, stdout="", stderr="No such file\n", started=False)
    verdict = judge(missing, EventLog(), FAILED)
    assert (verdict.outcome, verdict.category) == (Outcome.ERROR, Category.AGENT_CRASH)
    assert verdict.evidence == "did not start: No such file"


def test_unreachable_server_and_denied_permission_are_errors_without_category() -> None:
    unreachable = EventLog([api_error(None, CONNECTION_ERROR, "connection refused")])
    denied = EventLog([tool_result("c1", ToolStatus.DENIED, "permission denied")])
    for events in (unreachable, denied):
        verdict = judge(CLEAN, events, FAILED)
        assert (verdict.outcome, verdict.category) == (Outcome.ERROR, None)


def test_not_supported_keeps_the_reason() -> None:
    verdict = not_supported("no sub-agent feature")
    assert verdict.outcome is Outcome.NOT_SUPPORTED
    assert verdict.evidence == "no sub-agent feature"
