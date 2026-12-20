import json
from typing import Any

from local_agent_doctor.agents import events as ev
from local_agent_doctor.agents.base import (
    AgentAdapter,
    Capabilities,
    Launch,
    LaunchRequest,
    ParseContext,
    error_type_for,
    mapping,
    parse_json_lines,
    relative_to_workspace,
    status_from_message,
)
from local_agent_doctor.agents.events import EventLog, FileChangeKind, ToolStatus
from local_agent_doctor.servers.surfaces import ApiSurface

AGENT_ID = "codex"
DISPLAY_NAME = "Codex"
EXECUTABLE = "codex"
HEADLESS_ARGS = (
    "exec",
    "--json",
    "--sandbox",
    "workspace-write",
    "--skip-git-repo-check",
    "--ignore-user-config",
    "--ephemeral",
)
HOME_ENV = "CODEX_HOME"
KEY_ENV = "LOCAL_AGENT_DOCTOR_SERVER_KEY"
PROVIDER_ID = "local"
PROJECT_CONFIG_NAMES = frozenset({".codex", "AGENTS.md", "AGENTS.override.md"})
MCP_BLOCKED = (
    "MCP tools are not callable on non-OpenAI Responses providers "
    "(https://github.com/openai/codex/issues/26234)"
)
CHANGE_KINDS = {
    "add": FileChangeKind.CREATE,
    "update": FileChangeKind.MODIFY,
    "delete": FileChangeKind.DELETE,
}


def _toml(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


class ResponsesSurfaceAdapter(AgentAdapter):
    agent_id = AGENT_ID
    display_name = DISPLAY_NAME
    executable = EXECUTABLE
    capabilities = Capabilities(
        api_surface=ApiSurface.OPENAI_RESPONSES,
        mcp=True,
        subagents=False,
        turn_limit=False,
        mcp_blocked=MCP_BLOCKED,
    )
    project_config_names = PROJECT_CONFIG_NAMES
    headless_command = " ".join((EXECUTABLE, *HEADLESS_ARGS))

    def overrides(self, request: LaunchRequest) -> list[str]:
        provider = f"model_providers.{PROVIDER_ID}"
        values = [
            f"model_provider={_toml(PROVIDER_ID)}",
            f"{provider}.name={_toml('Local model server')}",
            f"{provider}.base_url={_toml(request.server_url.rstrip('/') + '/v1')}",
            f"{provider}.env_key={_toml(KEY_ENV)}",
            f"{provider}.wire_api={_toml('responses')}",
        ]
        if request.mcp is not None:
            server = f"mcp_servers.{request.mcp.name}"
            values.append(f"{server}.command={_toml(request.mcp.command)}")
            values.append(f"{server}.args={_toml(list(request.mcp.args))}")
        return values

    def build_launch(self, request: LaunchRequest) -> Launch:
        argv = [EXECUTABLE, *HEADLESS_ARGS, "-m", request.model]
        for value in self.overrides(request):
            argv += ["-c", value]
        argv += ["-C", request.workspace, "-"]
        return Launch(
            argv=tuple(argv),
            env={HOME_ENV: request.config_dir, KEY_ENV: self.key_for(request)},
            secret_env=self.secret_names(request, KEY_ENV),
            stdin_text=request.prompt,
            settings={
                "headless_command": self.headless_command,
                "permission_mode": "--sandbox workspace-write",
                "wire_api": "responses",
            },
        )

    def parse_events(self, stdout: str, context: ParseContext) -> EventLog:
        parsed: list[ev.Event] = []
        last_text = ""
        for record in parse_json_lines(stdout.splitlines()):
            kind = str(record.get("type", ""))
            if kind == "item.completed":
                item = mapping(record.get("item"))
                found, text = self._item(item, context)
                parsed.extend(found)
                last_text = text or last_text
            elif kind == "turn.completed":
                parsed.append(ev.end(ev.EndReason.FINISHED, last_text))
            elif kind == "turn.failed":
                error = mapping(record.get("error"))
                message = str(error.get("message", ""))
                parsed.append(self._api_error(message, "turn_failed"))
                parsed.append(ev.end(ev.EndReason.CRASH, message))
            elif kind == "error":
                parsed.append(self._api_error(str(record.get("message", "")), "error"))
        return EventLog(parsed)

    def _api_error(self, message: str, default_type: str) -> ev.Event:
        return ev.api_error(
            status_from_message(message), error_type_for(message, default_type), message
        )

    def _item(self, item: dict[str, Any], context: ParseContext) -> tuple[list[ev.Event], str]:
        item_type = item.get("type")
        call_id = str(item.get("id", ""))
        status = str(item.get("status", "completed"))
        if item_type == "agent_message":
            text = str(item.get("text", ""))
            return ([ev.assistant_text(text)] if text.strip() else []), text
        if item_type == "command_execution":
            command = str(item.get("command", ""))
            exit_code = item.get("exit_code")
            result = (
                ToolStatus.DENIED
                if status == "declined"
                else ToolStatus.OK
                if exit_code == 0
                else ToolStatus.ERROR
            )
            found = [
                ev.tool_call("shell", {"command": command}, call_id),
                ev.tool_result(call_id, result, str(item.get("aggregated_output", ""))),
            ]
            if result is not ToolStatus.DENIED:
                found.append(ev.command(command, exit_code if isinstance(exit_code, int) else None))
            return found, ""
        if item_type == "file_change":
            changes = [change for change in item.get("changes") or [] if isinstance(change, dict)]
            paths = [str(change.get("path", "")) for change in changes]
            result = ToolStatus.OK if status == "completed" else ToolStatus.ERROR
            found = [
                ev.tool_call("apply_patch", {"paths": paths}, call_id),
                ev.tool_result(call_id, result),
            ]
            if result is ToolStatus.OK:
                found.extend(
                    ev.file_change(
                        relative_to_workspace(str(change.get("path", "")), context.workspace),
                        CHANGE_KINDS.get(str(change.get("kind")), FileChangeKind.MODIFY),
                    )
                    for change in changes
                )
            return found, ""
        if item_type == "mcp_tool_call":
            name = f"{item.get('server', '')}.{item.get('tool', '')}"
            error = item.get("error")
            result = ToolStatus.ERROR if error or status == "failed" else ToolStatus.OK
            output = json.dumps(error if error else item.get("result"), default=str)
            return [
                ev.tool_call(name, item.get("arguments") or {}, call_id),
                ev.tool_result(call_id, result, output),
            ], ""
        if item_type == "error":
            return [self._api_error(str(item.get("message", "")), "error")], ""
        return [], ""
