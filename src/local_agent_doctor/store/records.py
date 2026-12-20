from collections.abc import Mapping
from dataclasses import asdict, dataclass, field, fields
from enum import StrEnum
from typing import Any

SCHEMA_VERSION = "0.1"


class RunStatus(StrEnum):
    COMPLETE = "complete"
    INCOMPLETE = "incomplete"


class SandboxMode(StrEnum):
    CONTAINER = "container"
    NONE = "none"


@dataclass(frozen=True)
class SetupRecord:
    setup_id: str
    data: Mapping[str, Any]
    complete: bool
    missing: tuple[str, ...] = ()


@dataclass(frozen=True)
class RunRecord:
    run_id: str
    tool_version: str
    suite_version: str
    started_at: str
    finished_at: str
    status: RunStatus
    sandbox: SandboxMode
    repeats: int
    time_limit_s: int
    seed: int
    setup_id: str
    agents: tuple[str, ...] = ()
    agent_image: str = ""
    turn_limit: int | None = None
    sampling: Mapping[str, Any] = field(default_factory=dict)
    submitter: str = ""
    schema_version: str = SCHEMA_VERSION

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["status"] = self.status.value
        data["sandbox"] = self.sandbox.value
        data["agents"] = list(self.agents)
        data["sampling"] = dict(self.sampling)
        return data

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "RunRecord":
        known = {item.name for item in fields(cls)}
        values = {key: value for key, value in data.items() if key in known}
        values["status"] = RunStatus(values["status"])
        values["sandbox"] = SandboxMode(values["sandbox"])
        values["agents"] = tuple(values.get("agents") or ())
        values["sampling"] = dict(values.get("sampling") or {})
        return cls(**values)


@dataclass(frozen=True)
class TaskOutcomeRecord:
    run_id: str
    task_id: str
    agent: str
    agent_version: str
    api_surface: str
    repeat: int
    outcome: str
    category: str | None = None
    category_evidence: str = ""
    likely_fix: str = ""
    duration_s: float = 0.0
    turns: int | None = None
    tool_calls: int = 0
    exit_code: int | None = None
    event_log_ref: str = ""
    agent_settings: Mapping[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["agent_settings"] = dict(self.agent_settings)
        return data

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "TaskOutcomeRecord":
        known = {item.name for item in fields(cls)}
        values = {key: value for key, value in data.items() if key in known}
        values["agent_settings"] = dict(values.get("agent_settings") or {})
        return cls(**values)


@dataclass(frozen=True)
class ProbeFindingRecord:
    run_id: str
    probe: str
    status: str
    evidence: str
    likely_fix: str = ""
    surface: str = ""
    details: Mapping[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["details"] = dict(self.details)
        return data

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ProbeFindingRecord":
        known = {item.name for item in fields(cls)}
        values = {key: value for key, value in data.items() if key in known}
        values["details"] = dict(values.get("details") or {})
        return cls(**values)
