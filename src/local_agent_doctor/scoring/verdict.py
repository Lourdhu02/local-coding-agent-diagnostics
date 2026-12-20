from dataclasses import dataclass

from local_agent_doctor.agents.events import EventLog, ToolStatus
from local_agent_doctor.diagnosis.categories import Category
from local_agent_doctor.diagnosis.classify import Signals, classify
from local_agent_doctor.process import ProcessResult
from local_agent_doctor.scoring.checker import CheckReport
from local_agent_doctor.scoring.outcomes import Outcome

CONNECTION_ERROR = "connection"


@dataclass(frozen=True)
class Verdict:
    outcome: Outcome
    category: Category | None
    evidence: str


def not_supported(reason: str) -> Verdict:
    return Verdict(Outcome.NOT_SUPPORTED, None, reason)


def setup_error(evidence: str, category: Category | None = None) -> Verdict:
    return Verdict(Outcome.ERROR, category, evidence)


def judge(process: ProcessResult, events: EventLog, check: CheckReport) -> Verdict:
    if not process.started:
        detail = process.stderr.strip().splitlines()[:1]
        return setup_error(
            "did not start" + (f": {detail[0]}" if detail else ""), Category.AGENT_CRASH
        )
    for event in events.api_errors:
        if event.error_type == CONNECTION_ERROR:
            return setup_error(f"the model server could not be reached: {event.message}")
    denied = events.tool_results_with_status(ToolStatus.DENIED)
    if denied:
        return setup_error(
            "a tool call was denied by the tool's own permission settings, "
            "so the adapter is misconfigured"
        )
    if check.passed and not process.timed_out:
        return Verdict(Outcome.PASS, None, "the checker confirmed the end state")
    diagnosis = classify(Signals(events=events, process=process, check=check))
    return Verdict(Outcome.FAIL, diagnosis.category, diagnosis.evidence)
