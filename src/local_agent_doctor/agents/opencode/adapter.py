import json
import re
from typing import Any

from local_agent_doctor.agents import events as ev
from local_agent_doctor.agents.base import (
    AgentAdapter,
    Capabilities,
    Launch,
    LaunchRequest,
    ParseContext,
    error_type_for,
    join_path,
    mapping,
    parse_json_lines,
    relative_to_workspace,
    status_from_message,
)
from local_agent_doctor.agents.events import EventLog, FileChangeKind, ToolStatus
from local_agent_doctor.servers.surfaces import ApiSurface

AGENT_ID = "opencode"
DISPLAY_NAME = "OpenCode"
EXECUTABLE = "opencode"
HEADLESS_ARGS = ("run", "--standalone", "--format", "json", "--auto")
CONFIG_FILE = "opencode.json"
CONFIG_ENV = "OPENCODE_CONFIG"
XDG_FOLDERS = {
    "XDG_CONFIG_HOME": "xdg-config",
    "XDG_DATA_HOME": "xdg-data",
    "XDG_STATE_HOME": "xdg-state",
    "XDG_CACHE_HOME": "xdg-cache",
}
PROVIDER_ID = "local"
PROJECT_CONFIG_NAMES = frozenset({"opencode.json", "opencode.jsonc", ".opencode", "AGENTS.md"})
DEFAULT_OUTPUT_LIMIT = 8192
SUBAGENT_TOOLS = frozenset({"task"})
SHELL_TOOLS = frozenset({"bash"})
CHANGE_TOOLS = {
    "edit": FileChangeKind.MODIFY,
    "patch": FileChangeKind.MODIFY,
    "write": FileChangeKind.CREATE,
}
UNKNOWN_TOOL_PATTERN = re.compile(
    r"unavailable tool|unknown tool|no such tool|tool .* not found", re.I
)
INVALID_PATTERN = re.compile(r"invalid (?:arguments|input|parameters)|schema|could not parse", re.I)
DENIED_PATTERN = re.compile(r"permission|rejected|not allowed", re.I)
UNFINISHED_REASONS = frozenset({"tool-calls", "tool_calls"})


def _error_status(text: str) -> ToolStatus:
    if UNKNOWN_TOOL_PATTERN.search(text):
        return ToolStatus.UNKNOWN_TOOL
    if INVALID_PATTERN.search(text):
        return ToolStatus.INVALID_ARGUMENTS
    if DENIED_PATTERN.search(text):
        return ToolStatus.DENIED
    return ToolStatus.ERROR


class ChatSurfaceAdapter(AgentAdapter):
    agent_id = AGENT_ID
    display_name = DISPLAY_NAME
    executable = EXECUTABLE
    capabilities = Capabilities(
        api_surface=ApiSurface.OPENAI_CHAT, mcp=True, subagents=True, turn_limit=False
    )
    project_config_names = PROJECT_CONFIG_NAMES
    headless_command = " ".join((EXECUTABLE, *HEADLESS_ARGS))

    def config(self, request: LaunchRequest) -> dict[str, Any]:
        limit: dict[str, int] = {"output": DEFAULT_OUTPUT_LIMIT}
        if request.context_length:
            limit["context"] = request.context_length
        document: dict[str, Any] = {
            "provider": {
                PROVIDER_ID: {
                    "name": "Local model server",
                    "settings": {
                        "baseURL": request.server_url.rstrip("/") + "/v1",
                        "apiKey": "{env:LOCAL_AGENT_DOCTOR_SERVER_KEY}",
                    },
                    "models": {
                        request.model: {
                            "name": request.model,
                            "capabilities": {"tools": True},
                            "limit": limit,
                        }
                    },
                }
            },
            "model": f"{PROVIDER_ID}/{request.model}",
            "autoupdate": False,
            "share": "disabled",
        }
        if request.mcp is not None:
            document["mcp"] = {
                request.mcp.name: {
                    "type": "local",
                    "command": [request.mcp.command, *request.mcp.args],
                    "enabled": True,
                }
            }
        return document

    def build_launch(self, request: LaunchRequest) -> Launch:
        argv = [EXECUTABLE, *HEADLESS_ARGS, "--model", f"{PROVIDER_ID}/{request.model}"]
        argv.append(request.prompt)
        env = {
            CONFIG_ENV: join_path(request.config_dir, CONFIG_FILE),
            "LOCAL_AGENT_DOCTOR_SERVER_KEY": self.key_for(request),
        }
        env.update(
            {name: join_path(request.config_dir, folder) for name, folder in XDG_FOLDERS.items()}
        )
        return Launch(
            argv=tuple(argv),
            env=env,
            secret_env=self.secret_names(request, "LOCAL_AGENT_DOCTOR_SERVER_KEY"),
            files={CONFIG_FILE: json.dumps(self.config(request), indent=2)},
            settings={
                "headless_command": self.headless_command,
                "permission_mode": "--auto",
                "tool_capability": "on",
            },
        )

    def parse_events(self, stdout: str, context: ParseContext) -> EventLog:
        parsed: list[ev.Event] = []
        last_text = ""
        last_reason: str | None = None
        failed = False
        for record in parse_json_lines(stdout.splitlines()):
            kind = record.get("type")
            part = mapping(record.get("part"))
            if kind == "text":
                text = str(part.get("text", ""))
                if text.strip():
                    last_text = text
                    parsed.append(ev.assistant_text(text))
            elif kind == "tool_use":
                parsed.extend(self._tool(part, context))
            elif kind == "step_finish":
                last_reason = str(part.get("reason", ""))
                failed = False
            elif kind == "error":
                parsed.append(self._error(record))
                failed = True
        if failed:
            parsed.append(ev.end(ev.EndReason.CRASH, last_text))
        elif last_reason is not None and last_reason not in UNFINISHED_REASONS:
            parsed.append(ev.end(ev.EndReason.FINISHED, last_text))
        return EventLog(parsed)

    def _tool(self, part: dict[str, Any], context: ParseContext) -> list[ev.Event]:
        name = str(part.get("tool", ""))
        call_id = str(part.get("callID") or part.get("id") or "")
        state = mapping(part.get("state"))
        arguments = mapping(state.get("input"))
        found = [ev.tool_call(name, arguments, call_id)]
        if name in SUBAGENT_TOOLS:
            found.append(ev.Event(ev.EventKind.SUBAGENT_START, subagent_id=call_id))
        if state.get("status") == "error":
            text = str(state.get("error") or state.get("output") or "")
            status = _error_status(text)
        else:
            text = str(state.get("output") or "")
            status = ToolStatus.OK
        found.append(ev.tool_result(call_id, status, text))
        if name in SUBAGENT_TOOLS:
            found.append(ev.Event(ev.EventKind.SUBAGENT_END, subagent_id=call_id))
        metadata = mapping(state.get("metadata"))
        if name in SHELL_TOOLS and status in (ToolStatus.OK, ToolStatus.ERROR):
            exit_code = metadata.get("exit")
            found.append(
                ev.command(
                    str(arguments.get("command", "")),
                    exit_code
                    if isinstance(exit_code, int)
                    else (0 if status is ToolStatus.OK else 1),
                )
            )
        path = str(arguments.get("filePath") or arguments.get("path") or "")
        if name in CHANGE_TOOLS and status is ToolStatus.OK and path:
            found.append(
                ev.file_change(relative_to_workspace(path, context.workspace), CHANGE_TOOLS[name])
            )
        return found

    def _error(self, record: dict[str, Any]) -> ev.Event:
        error = mapping(record.get("error"))
        data = mapping(error.get("data"))
        message = str(data.get("message") or error.get("message") or error.get("name") or "")
        status = data.get("statusCode")
        http_status = status if isinstance(status, int) else status_from_message(message)
        name = str(error.get("name", "error"))
        return ev.api_error(http_status, error_type_for(f"{name} {message}", name), message)
