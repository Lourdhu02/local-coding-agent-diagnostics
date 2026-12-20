from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

API_SURFACES = "api-surfaces"
STRUCTURED_TOOL_CALLS = "structured-tool-calls"
MANY_TOOLS = "many-tools"
CONTEXT_LIMIT = "context-limit"
SLOTS = "slots"
REASONING_OUTPUT = "reasoning-output"

PROBE_TITLES: Mapping[str, str] = {
    API_SURFACES: "API surfaces",
    STRUCTURED_TOOL_CALLS: "structured tool calls",
    MANY_TOOLS: "many tools",
    CONTEXT_LIMIT: "context limit",
    SLOTS: "parallel slots",
    REASONING_OUTPUT: "reasoning output",
}


class FindingStatus(StrEnum):
    OK = "ok"
    PROBLEM = "problem"
    SKIPPED = "skipped"
    ERROR = "error"


@dataclass(frozen=True)
class Finding:
    probe: str
    status: FindingStatus
    evidence: str
    likely_fix: str = ""
    surface: str = ""
    details: Mapping[str, Any] = field(default_factory=dict)

    @property
    def is_problem(self) -> bool:
        return self.status is FindingStatus.PROBLEM

    @property
    def title(self) -> str:
        return PROBE_TITLES.get(self.probe, self.probe)
