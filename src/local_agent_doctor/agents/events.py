import json
from collections.abc import Iterable, Iterator
from dataclasses import asdict, dataclass, fields
from enum import StrEnum
from typing import Any

from local_agent_doctor.privacy import remove_secrets

TEXT_LIMIT = 2000
OUTPUT_LIMIT = 500


class EventKind(StrEnum):
    START = "start"
    ASSISTANT_TEXT = "assistant_text"
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
    COMMAND = "command"
    FILE_CHANGE = "file_change"
    SUBAGENT_START = "subagent_start"
    SUBAGENT_END = "subagent_end"
    API_ERROR = "api_error"
    END = "end"


class ToolStatus(StrEnum):
    OK = "ok"
    ERROR = "error"
    INVALID_ARGUMENTS = "invalid-arguments"
    UNKNOWN_TOOL = "unknown-tool"
    DENIED = "denied"


class EndReason(StrEnum):
    FINISHED = "finished"
    LIMIT = "limit"
    CRASH = "crash"


class FileChangeKind(StrEnum):
    CREATE = "create"
    MODIFY = "modify"
    DELETE = "delete"


STATE_CHANGING_TOOLS = frozenset(
    {
        "bash",
        "shell",
        "edit",
        "multiedit",
        "write",
        "apply_patch",
        "patch",
        "notebookedit",
        "local_shell",
        "exec_command",
    }
)


def _truncate(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + "...[truncated]"


@dataclass(frozen=True)
class Event:
    kind: EventKind
    agent: str = ""
    version: str = ""
    model: str = ""
    api_surface: str = ""
    text: str = ""
    tool: str = ""
    arguments: str = ""
    call_id: str = ""
    subagent_id: str = ""
    status: str = ""
    output: str = ""
    command: str = ""
    exit_code: int | None = None
    path: str = ""
    change: str = ""
    http_status: int | None = None
    error_type: str = ""
    message: str = ""
    reason: str = ""

    def to_dict(self) -> dict[str, Any]:
        raw = asdict(self)
        return {
            key: (value.value if isinstance(value, StrEnum) else value)
            for key, value in raw.items()
            if value not in ("", None)
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Event":
        known = {item.name for item in fields(cls)}
        values = {key: value for key, value in data.items() if key in known}
        values["kind"] = EventKind(values["kind"])
        return cls(**values)


def assistant_text(text: str, subagent_id: str = "") -> Event:
    return Event(
        EventKind.ASSISTANT_TEXT, text=_truncate(text, TEXT_LIMIT), subagent_id=subagent_id
    )


def tool_call(tool: str, arguments: Any, call_id: str = "", subagent_id: str = "") -> Event:
    rendered = arguments if isinstance(arguments, str) else json.dumps(arguments, sort_keys=True)
    return Event(
        EventKind.TOOL_CALL,
        tool=tool,
        arguments=_truncate(remove_secrets(rendered), TEXT_LIMIT),
        call_id=call_id,
        subagent_id=subagent_id,
    )


def tool_result(call_id: str, status: ToolStatus, output: str = "") -> Event:
    return Event(
        EventKind.TOOL_RESULT,
        call_id=call_id,
        status=status.value,
        output=_truncate(remove_secrets(output), OUTPUT_LIMIT),
    )


def command(command_line: str, exit_code: int | None) -> Event:
    return Event(
        EventKind.COMMAND,
        command=_truncate(remove_secrets(command_line), TEXT_LIMIT),
        exit_code=exit_code,
    )


def file_change(path: str, change: FileChangeKind) -> Event:
    return Event(EventKind.FILE_CHANGE, path=path, change=change.value)


def api_error(http_status: int | None, error_type: str, message: str) -> Event:
    return Event(
        EventKind.API_ERROR,
        http_status=http_status,
        error_type=error_type,
        message=_truncate(remove_secrets(message), OUTPUT_LIMIT),
    )


def end(reason: EndReason, text: str = "") -> Event:
    return Event(EventKind.END, reason=reason.value, text=_truncate(text, TEXT_LIMIT))


class EventLog:
    def __init__(self, events: Iterable[Event] = ()) -> None:
        self._events = tuple(events)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, EventLog) and self._events == other._events

    def __hash__(self) -> int:
        return hash(self._events)

    @property
    def events(self) -> tuple[Event, ...]:
        return self._events

    def __len__(self) -> int:
        return len(self._events)

    def __iter__(self) -> Iterator[Event]:
        return iter(self._events)

    def of_kind(self, kind: EventKind) -> list[Event]:
        return [event for event in self._events if event.kind is kind]

    @property
    def tool_calls(self) -> list[Event]:
        return self.of_kind(EventKind.TOOL_CALL)

    @property
    def tool_results(self) -> list[Event]:
        return self.of_kind(EventKind.TOOL_RESULT)

    @property
    def commands(self) -> list[Event]:
        return self.of_kind(EventKind.COMMAND)

    @property
    def file_changes(self) -> list[Event]:
        return self.of_kind(EventKind.FILE_CHANGE)

    @property
    def api_errors(self) -> list[Event]:
        return self.of_kind(EventKind.API_ERROR)

    @property
    def subagent_starts(self) -> list[Event]:
        return self.of_kind(EventKind.SUBAGENT_START)

    @property
    def assistant_texts(self) -> list[Event]:
        return self.of_kind(EventKind.ASSISTANT_TEXT)

    @property
    def end_event(self) -> Event | None:
        ends = self.of_kind(EventKind.END)
        return ends[-1] if ends else None

    @property
    def has_state_change(self) -> bool:
        if self.file_changes or self.commands:
            return True
        return any(
            event.tool.lower().rsplit("__", 1)[-1] in STATE_CHANGING_TOOLS
            for event in self.tool_calls
        )

    def tool_results_with_status(self, status: ToolStatus) -> list[Event]:
        return [event for event in self.tool_results if event.status == status.value]

    def to_jsonl(self) -> str:
        return "".join(
            json.dumps(event.to_dict(), ensure_ascii=False, sort_keys=True) + "\n"
            for event in self._events
        )

    @classmethod
    def from_jsonl(cls, text: str) -> "EventLog":
        return cls(Event.from_dict(json.loads(line)) for line in text.splitlines() if line.strip())

    @classmethod
    def from_dicts(cls, items: Iterable[dict[str, Any]]) -> "EventLog":
        return cls(Event.from_dict(item) for item in items)
