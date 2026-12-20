import re
from collections.abc import Callable
from dataclasses import dataclass

from local_agent_doctor.agents.events import EndReason, Event, EventLog, ToolStatus
from local_agent_doctor.diagnosis.categories import Category
from local_agent_doctor.process import ProcessResult
from local_agent_doctor.scoring.checker import CheckReport

CONTEXT_PATTERN = re.compile(
    r"context length|context window|maximum context|context size|too many tokens|"
    r"prompt is too long|exceeds? the (?:available )?context|n_ctx|truncat",
    re.IGNORECASE,
)

TOOL_TEXT_PATTERN = re.compile(
    r"<tool_call>|<\|tool_call|\[TOOL_CALLS\]|<function=|<invoke\b|<\|python_tag\|>|"
    r"\"name\"\s*:\s*\"[^\"]+\"\s*,\s*\"(?:arguments|parameters|input)\"\s*:",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Signals:
    events: EventLog
    process: ProcessResult
    check: CheckReport


@dataclass(frozen=True)
class Diagnosis:
    category: Category
    evidence: str


Rule = Callable[[Signals], str | None]


def _finished(signals: Signals) -> bool:
    end = signals.events.end_event
    return end is not None and end.reason == EndReason.FINISHED.value


def _api_error_text(event: Event) -> str:
    status = f"HTTP {event.http_status}" if event.http_status is not None else "an error"
    return f"the server returned {status}: {event.message}".strip()


def _api_incompatible(signals: Signals) -> str | None:
    for event in signals.events.api_errors:
        if event.http_status in (400, 422) and not CONTEXT_PATTERN.search(event.message):
            return _api_error_text(event)
    return None


def _context_exceeded(signals: Signals) -> str | None:
    for event in signals.events.api_errors:
        if event.http_status == 413 or CONTEXT_PATTERN.search(event.message):
            return _api_error_text(event)
    if signals.process.exit_code not in (0, None) and CONTEXT_PATTERN.search(
        signals.process.stderr
    ):
        return "the tool reported a context limit error on stderr"
    return None


def _empty_response(signals: Signals) -> str | None:
    if not _finished(signals) or signals.events.tool_calls:
        return None
    texts = [event.text for event in signals.events.assistant_texts]
    end = signals.events.end_event
    if end is not None:
        texts.append(end.text)
    if any(text.strip() for text in texts):
        return None
    return "the model returned no content and no tool call"


def _call_name(signals: Signals, call_id: str) -> str:
    for event in signals.events.tool_calls:
        if event.call_id == call_id:
            return event.tool
    return "a tool"


def _unknown_tool(signals: Signals) -> str | None:
    for event in signals.events.tool_results_with_status(ToolStatus.UNKNOWN_TOOL):
        return f"the model called {_call_name(signals, event.call_id)}, which does not exist"
    return None


def _malformed_tool_call(signals: Signals) -> str | None:
    for event in signals.events.tool_results_with_status(ToolStatus.INVALID_ARGUMENTS):
        name = _call_name(signals, event.call_id)
        return f"a call to {name} could not be parsed or validated: {event.output}".strip()
    return None


def _tool_call_as_text(signals: Signals) -> str | None:
    texts = [event.text for event in signals.events.assistant_texts]
    end = signals.events.end_event
    if end is not None:
        texts.append(end.text)
    for text in texts:
        match = TOOL_TEXT_PATTERN.search(text)
        if match:
            return f"tool-call syntax appeared as plain text: {match.group(0)}"
    return None


def _bad_arguments(signals: Signals) -> str | None:
    for failure in signals.check.failures:
        if failure.hint is Category.BAD_ARGUMENTS:
            return failure.detail
    return None


def _prose_no_edit(signals: Signals) -> str | None:
    if _finished(signals) and not signals.events.has_state_change:
        return "the reply was text only, with no tool call that changes state"
    return None


def _wrong_result(signals: Signals) -> str | None:
    if _finished(signals):
        return signals.check.summary or "the final state fails the checker"
    return None


def _timeout(signals: Signals) -> str | None:
    if signals.process.timed_out:
        return "the time limit was reached"
    end = signals.events.end_event
    if end is not None and end.reason == EndReason.LIMIT.value:
        return "the turn limit was reached"
    return None


def _server_error(signals: Signals) -> str | None:
    for event in signals.events.api_errors:
        if event.http_status is not None and event.http_status >= 500:
            return _api_error_text(event)
    return None


def _agent_crash(signals: Signals) -> str | None:
    end = signals.events.end_event
    if end is not None and end.reason == EndReason.CRASH.value:
        return f"the tool stopped abnormally: {end.text}".strip()
    if end is None and signals.process.exit_code not in (0, None):
        return f"the tool exited with code {signals.process.exit_code} before finishing"
    return None


RULES: tuple[tuple[Category, Rule], ...] = (
    (Category.API_INCOMPATIBLE, _api_incompatible),
    (Category.CONTEXT_EXCEEDED, _context_exceeded),
    (Category.EMPTY_RESPONSE, _empty_response),
    (Category.UNKNOWN_TOOL, _unknown_tool),
    (Category.MALFORMED_TOOL_CALL, _malformed_tool_call),
    (Category.TOOL_CALL_AS_TEXT, _tool_call_as_text),
    (Category.BAD_ARGUMENTS, _bad_arguments),
    (Category.PROSE_NO_EDIT, _prose_no_edit),
    (Category.WRONG_RESULT, _wrong_result),
    (Category.TIMEOUT, _timeout),
    (Category.SERVER_ERROR, _server_error),
    (Category.AGENT_CRASH, _agent_crash),
)


def classify(signals: Signals) -> Diagnosis:
    for category, rule in RULES:
        evidence = rule(signals)
        if evidence:
            return Diagnosis(category, evidence)
    return Diagnosis(Category.WRONG_RESULT, signals.check.summary or "the checker failed")
