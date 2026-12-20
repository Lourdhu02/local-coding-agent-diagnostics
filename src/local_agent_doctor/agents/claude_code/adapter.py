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

AGENT_ID = "claude-code"
DISPLAY_NAME = "Claude Code"
EXECUTABLE = "claude"
HEADLESS_ARGS = ("-p", "--bare", "--output-format", "stream-json", "--verbose")
BASE_URL_ENV = "ANTHROPIC_BASE_URL"
API_KEY_ENV = "ANTHROPIC_API_KEY"
MODEL_ENV = "ANTHROPIC_MODEL"
CONFIG_DIR_ENV = "CLAUDE_CONFIG_DIR"
DISABLE_BETAS_ENV = "CLAUDE_CODE_DISABLE_EXPERIMENTAL_BETAS"
PROJECT_CONFIG_NAMES = frozenset({".claude", ".mcp.json", "CLAUDE.md", "CLAUDE.local.md"})
PERMISSION_MODE = "acceptEdits"
ALLOWED_TOOLS = ("Bash", "Edit", "MultiEdit", "Write", "Read", "Glob", "Grep", "LS", "Task")
SUBAGENT_TOOLS = frozenset({"Task", "Agent"})
SHELL_TOOLS = frozenset({"Bash"})
EDIT_TOOLS = {"Edit": FileChangeKind.MODIFY, "MultiEdit": FileChangeKind.MODIFY}
WRITE_TOOLS = frozenset({"Write", "NotebookEdit"})
MCP_CONFIG_FILE = "mcp.json"
UNKNOWN_TOOL_PATTERN = re.compile(r"no such tool|tool .* not (?:found|available)", re.IGNORECASE)
INVALID_PATTERN = re.compile(r"InputValidationError|invalid (?:input|parameters|arguments)", re.I)
DENIED_PATTERN = re.compile(r"requested permissions|haven't granted|permission denied", re.I)


def _result_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(str(part.get("text", "")) for part in content if isinstance(part, dict))
    return ""


def _result_status(is_error: bool, text: str) -> ToolStatus:
    if not is_error:
        return ToolStatus.OK
    if DENIED_PATTERN.search(text):
        return ToolStatus.DENIED
    if UNKNOWN_TOOL_PATTERN.search(text):
        return ToolStatus.UNKNOWN_TOOL
    if INVALID_PATTERN.search(text):
        return ToolStatus.INVALID_ARGUMENTS
    return ToolStatus.ERROR


class MessagesSurfaceAdapter(AgentAdapter):
    agent_id = AGENT_ID
    display_name = DISPLAY_NAME
    executable = EXECUTABLE
    capabilities = Capabilities(
        api_surface=ApiSurface.ANTHROPIC_MESSAGES, mcp=True, subagents=True, turn_limit=True
    )
    project_config_names = PROJECT_CONFIG_NAMES
    headless_command = " ".join((EXECUTABLE, *HEADLESS_ARGS))

    def __init__(self, disable_betas: bool = False) -> None:
        self.disable_betas = disable_betas

    def build_launch(self, request: LaunchRequest) -> Launch:
        allowed = list(ALLOWED_TOOLS)
        argv = [EXECUTABLE, *HEADLESS_ARGS, "--model", request.model]
        argv += ["--permission-mode", PERMISSION_MODE]
        files: dict[str, str] = {}
        if request.mcp is not None:
            allowed.append(f"mcp__{request.mcp.name}")
            config = {
                "mcpServers": {
                    request.mcp.name: {
                        "type": "stdio",
                        "command": request.mcp.command,
                        "args": list(request.mcp.args),
                    }
                }
            }
            files[MCP_CONFIG_FILE] = json.dumps(config, indent=2)
            argv += ["--mcp-config", join_path(request.config_dir, MCP_CONFIG_FILE)]
            argv += ["--strict-mcp-config"]
        argv += ["--allowedTools", ",".join(allowed)]
        if request.turn_limit:
            argv += ["--max-turns", str(request.turn_limit)]
        env = {
            BASE_URL_ENV: request.server_url,
            API_KEY_ENV: self.key_for(request),
            MODEL_ENV: request.model,
            CONFIG_DIR_ENV: request.config_dir,
        }
        if self.disable_betas:
            env[DISABLE_BETAS_ENV] = "1"
        return Launch(
            argv=tuple(argv),
            env=env,
            secret_env=self.secret_names(request, API_KEY_ENV),
            files=files,
            stdin_text=request.prompt,
            settings={
                "headless_command": self.headless_command,
                "permission_mode": PERMISSION_MODE,
                "allowed_tools": ",".join(allowed),
                "disable_experimental_betas": "1" if self.disable_betas else "0",
            },
        )

    def parse_events(self, stdout: str, context: ParseContext) -> EventLog:
        parsed: list[ev.Event] = []
        pending: dict[str, tuple[str, dict[str, Any]]] = {}
        for record in parse_json_lines(stdout.splitlines()):
            kind = record.get("type")
            parent = str(record.get("parent_tool_use_id") or "")
            message = mapping(record.get("message"))
            if kind == "assistant":
                parsed.extend(self._assistant(message, parent, pending))
            elif kind == "user":
                parsed.extend(self._results(message, pending, context))
            elif kind == "result":
                parsed.extend(self._final(record))
        return EventLog(parsed)

    def _assistant(
        self, message: dict[str, Any], parent: str, pending: dict[str, tuple[str, dict[str, Any]]]
    ) -> list[ev.Event]:
        found: list[ev.Event] = []
        for block in message.get("content") or []:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "text" and str(block.get("text", "")).strip():
                found.append(ev.assistant_text(str(block["text"]), parent))
            elif block.get("type") == "tool_use":
                call_id = str(block.get("id", ""))
                name = str(block.get("name", ""))
                arguments = mapping(block.get("input"))
                pending[call_id] = (name, arguments)
                found.append(ev.tool_call(name, arguments, call_id, parent))
                if name in SUBAGENT_TOOLS:
                    found.append(ev.Event(ev.EventKind.SUBAGENT_START, subagent_id=call_id))
        return found

    def _results(
        self,
        message: dict[str, Any],
        pending: dict[str, tuple[str, dict[str, Any]]],
        context: ParseContext,
    ) -> list[ev.Event]:
        found: list[ev.Event] = []
        for block in message.get("content") or []:
            if not isinstance(block, dict) or block.get("type") != "tool_result":
                continue
            call_id = str(block.get("tool_use_id", ""))
            text = _result_text(block.get("content"))
            status = _result_status(bool(block.get("is_error")), text)
            found.append(ev.tool_result(call_id, status, text))
            name, arguments = pending.get(call_id, ("", {}))
            found.extend(self._effects(name, arguments, status, call_id, context))
        return found

    def _effects(
        self,
        name: str,
        arguments: dict[str, Any],
        status: ToolStatus,
        call_id: str,
        context: ParseContext,
    ) -> list[ev.Event]:
        if name in SUBAGENT_TOOLS:
            return [ev.Event(ev.EventKind.SUBAGENT_END, subagent_id=call_id)]
        if name in SHELL_TOOLS and status in (ToolStatus.OK, ToolStatus.ERROR):
            return [
                ev.command(str(arguments.get("command", "")), 0 if status is ToolStatus.OK else 1)
            ]
        if status is not ToolStatus.OK:
            return []
        path = str(arguments.get("file_path") or arguments.get("notebook_path") or "")
        if not path:
            return []
        relative = relative_to_workspace(path, context.workspace)
        if name in EDIT_TOOLS:
            return [ev.file_change(relative, EDIT_TOOLS[name])]
        if name in WRITE_TOOLS:
            return [ev.file_change(relative, FileChangeKind.CREATE)]
        return []

    def _final(self, record: dict[str, Any]) -> list[ev.Event]:
        found: list[ev.Event] = []
        for denial in record.get("permission_denials") or []:
            if isinstance(denial, dict):
                found.append(
                    ev.tool_result(
                        str(denial.get("tool_use_id", "")), ToolStatus.DENIED, "permission denied"
                    )
                )
        text = str(record.get("result") or "")
        subtype = str(record.get("subtype", ""))
        if record.get("is_error") and text:
            found.append(
                ev.api_error(status_from_message(text), error_type_for(text, "api_error"), text)
            )
        if subtype == "success" and not record.get("is_error"):
            found.append(ev.end(ev.EndReason.FINISHED, text))
        elif subtype == "error_max_turns":
            found.append(ev.end(ev.EndReason.LIMIT, text))
        elif subtype == "success":
            found.append(ev.end(ev.EndReason.FINISHED, ""))
        else:
            found.append(ev.end(ev.EndReason.CRASH, text or subtype))
        return found
