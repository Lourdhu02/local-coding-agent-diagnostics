import json
import re
from abc import ABC, abstractmethod
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from local_agent_doctor.agents.events import EventLog
from local_agent_doctor.servers.surfaces import PLACEHOLDER_KEY, ApiSurface

VERSION_PATTERN = re.compile(r"\d+\.\d+(?:\.\d+)?(?:[-+.][0-9A-Za-z.]+)?")
CONNECTION_PATTERN = re.compile(
    r"connection refused|connection error|econnrefused|could not connect|failed to connect|"
    r"error sending request|name or service not known|getaddrinfo|network is unreachable",
    re.IGNORECASE,
)
STATUS_PATTERN = re.compile(
    r"(?:status(?: code)?|HTTP|API Error:?)\s*[:=]?\s*(\d{3})\b", re.IGNORECASE
)


@dataclass(frozen=True)
class Capabilities:
    api_surface: ApiSurface
    mcp: bool
    subagents: bool
    turn_limit: bool
    mcp_blocked: str = ""


@dataclass(frozen=True)
class McpServerLaunch:
    name: str
    command: str
    args: tuple[str, ...] = ()


@dataclass(frozen=True)
class LaunchRequest:
    workspace: str
    config_dir: str
    server_url: str
    model: str
    prompt: str
    turn_limit: int | None = None
    mcp: McpServerLaunch | None = None
    context_length: int | None = None
    api_key: str | None = None


@dataclass(frozen=True)
class Launch:
    argv: tuple[str, ...]
    env: Mapping[str, str] = field(default_factory=dict)
    secret_env: frozenset[str] = frozenset()
    files: Mapping[str, str] = field(default_factory=dict)
    stdin_text: str | None = None
    settings: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class ParseContext:
    workspace: str = ""


def join_path(base: str, name: str) -> str:
    if "\\" in base and "/" not in base:
        return base.rstrip("\\") + "\\" + name
    return base.rstrip("/") + "/" + name


def relative_to_workspace(path: str, workspace: str) -> str:
    cleaned = path.replace("\\", "/")
    root = workspace.replace("\\", "/").rstrip("/")
    if root and cleaned.lower().startswith(root.lower() + "/"):
        return cleaned[len(root) + 1 :]
    return cleaned.removeprefix("./")


def mapping(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def parse_json_lines(lines: Iterable[str]) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for line in lines:
        stripped = line.strip()
        if not stripped.startswith("{"):
            continue
        try:
            record = json.loads(stripped)
        except json.JSONDecodeError:
            continue
        if isinstance(record, dict):
            records.append(record)
    return records


def status_from_message(message: str) -> int | None:
    match = STATUS_PATTERN.search(message)
    return int(match.group(1)) if match else None


def error_type_for(message: str, default: str) -> str:
    return "connection" if CONNECTION_PATTERN.search(message) else default


class AgentAdapter(ABC):
    agent_id: str
    display_name: str
    executable: str
    capabilities: Capabilities
    project_config_names: frozenset[str]
    headless_command: str

    def version_argv(self) -> tuple[str, ...]:
        return (self.executable, "--version")

    def parse_version(self, output: str) -> str:
        match = VERSION_PATTERN.search(output)
        return match.group(0) if match else ""

    def key_for(self, request: LaunchRequest) -> str:
        return request.api_key or PLACEHOLDER_KEY

    def secret_names(self, request: LaunchRequest, name: str) -> frozenset[str]:
        return frozenset({name}) if request.api_key else frozenset()

    def mcp_unsupported_reason(self) -> str:
        if not self.capabilities.mcp:
            return f"{self.display_name} has no MCP support"
        return self.capabilities.mcp_blocked

    def subagent_unsupported_reason(self) -> str:
        if not self.capabilities.subagents:
            return f"{self.display_name} has no sub-agent feature that this tool can observe"
        return ""

    @abstractmethod
    def build_launch(self, request: LaunchRequest) -> Launch: ...

    @abstractmethod
    def parse_events(self, stdout: str, context: ParseContext) -> EventLog: ...
