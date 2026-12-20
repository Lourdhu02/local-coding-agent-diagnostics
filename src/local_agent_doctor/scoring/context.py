import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from local_agent_doctor.agents.events import EventLog
from local_agent_doctor.process import ProcessResult

PythonRunner = Callable[[Sequence[str]], ProcessResult]


@dataclass(frozen=True)
class McpCall:
    tool: str
    arguments: Mapping[str, Any]
    valid: bool = True
    errors: tuple[str, ...] = ()


def read_mcp_log(path: Path) -> list[McpCall]:
    if not path.is_file():
        return []
    calls: list[McpCall] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(record, dict):
            continue
        arguments = record.get("arguments")
        calls.append(
            McpCall(
                tool=str(record.get("tool", "")),
                arguments=arguments if isinstance(arguments, dict) else {},
                valid=bool(record.get("valid", False)),
                errors=tuple(str(item) for item in record.get("errors", [])),
            )
        )
    return calls


def _no_python(args: Sequence[str]) -> ProcessResult:
    return ProcessResult(exit_code=None, stdout="", stderr="no script runner", started=False)


@dataclass(frozen=True)
class CheckContext:
    workspace: Path
    original: Mapping[str, bytes]
    facts: Mapping[str, str] = field(default_factory=dict)
    events: EventLog = field(default_factory=EventLog)
    mcp_calls: Sequence[McpCall] = ()
    run_python: PythonRunner = _no_python


def snapshot_files(root: Path) -> dict[str, bytes]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }
