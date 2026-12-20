from local_agent_doctor.probes.finding import (
    MANY_TOOLS,
    STRUCTURED_TOOL_CALLS,
    Finding,
    FindingStatus,
)
from local_agent_doctor.servers.client import ServerClient
from local_agent_doctor.servers.surfaces import (
    SURFACE_PATHS,
    TOOL_TEXT_PATTERN,
    ApiSurface,
    SurfaceReply,
    ToolSpec,
    build_request,
    parse_reply,
    request_headers,
)

TOOL_PROMPT = (
    "Call the read_file tool with the path notes/today.txt. Do not answer in text; "
    "only call the tool."
)
MANY_TOOL_COUNT = 60

READ_FILE_TOOL = ToolSpec(
    "read_file",
    "Read a text file from the workspace and return its content.",
    {
        "type": "object",
        "properties": {"path": {"type": "string", "description": "Path relative to the workspace"}},
        "required": ["path"],
    },
)

PARSER_FIX = (
    "enable the tool-call parser that matches this model family in the server's launch flags."
)
TEMPLATE_FIX = (
    "check that tool calling is enabled for this model and that its chat template supports tools."
)
MANY_TOOLS_FIX = (
    "compare with fewer tools; check the speculative decoding and prefix caching settings "
    "and the server version."
)


def filler_tools(count: int) -> list[ToolSpec]:
    return [
        ToolSpec(
            f"lookup_record_{index:02d}",
            f"Look up record set {index:02d} by identifier.",
            {
                "type": "object",
                "properties": {"record_id": {"type": "string"}},
                "required": ["record_id"],
            },
        )
        for index in range(1, count + 1)
    ]


def many_tools() -> list[ToolSpec]:
    tools = filler_tools(MANY_TOOL_COUNT - 1)
    tools.insert(MANY_TOOL_COUNT // 2, READ_FILE_TOOL)
    return tools


def _judge_reply(probe: str, surface: ApiSurface, reply: SurfaceReply, fix: str) -> Finding:
    calls = [call for call in reply.tool_calls if call.name == READ_FILE_TOOL.name]
    if calls and all(call.arguments_parse for call in calls):
        return Finding(
            probe, FindingStatus.OK, "a structured tool call came back", surface=surface.value
        )
    if reply.tool_calls:
        names = ", ".join(sorted({call.name for call in reply.tool_calls}))
        reason = (
            "the tool call arguments were not valid JSON"
            if calls
            else f"the model called {names} instead of read_file"
        )
        return Finding(probe, FindingStatus.PROBLEM, reason, likely_fix=fix, surface=surface.value)
    if TOOL_TEXT_PATTERN.search(reply.text):
        return Finding(
            probe,
            FindingStatus.PROBLEM,
            "the tool call came back as text in the message content",
            likely_fix=fix,
            surface=surface.value,
        )
    return Finding(
        probe,
        FindingStatus.PROBLEM,
        "the reply held no tool call",
        likely_fix=fix if probe == MANY_TOOLS else TEMPLATE_FIX,
        surface=surface.value,
    )


def _send(
    client: ServerClient, surface: ApiSurface, model: str, tools: list[ToolSpec]
) -> SurfaceReply | Finding:
    reply = client.post(
        SURFACE_PATHS[surface],
        build_request(surface, model, TOOL_PROMPT, tools, max_tokens=512),
        request_headers(surface),
    )
    if not reply.ok:
        return Finding(
            STRUCTURED_TOOL_CALLS if len(tools) == 1 else MANY_TOOLS,
            FindingStatus.ERROR,
            f"the request failed with HTTP {reply.status}: {reply.text.strip()[:200]}",
            surface=surface.value,
        )
    return parse_reply(surface, reply.body)


def probe_tool_calls(client: ServerClient, surface: ApiSurface, model: str) -> Finding:
    reply = _send(client, surface, model, [READ_FILE_TOOL])
    if isinstance(reply, Finding):
        return reply
    return _judge_reply(STRUCTURED_TOOL_CALLS, surface, reply, PARSER_FIX)


def probe_many_tools(
    client: ServerClient, surface: ApiSurface, model: str, single: Finding
) -> Finding:
    if single.status is not FindingStatus.OK:
        return Finding(
            MANY_TOOLS,
            FindingStatus.SKIPPED,
            "the single-tool check did not pass, so the larger tool set was not tried",
            surface=surface.value,
        )
    reply = _send(client, surface, model, many_tools())
    if isinstance(reply, Finding):
        return reply
    finding = _judge_reply(MANY_TOOLS, surface, reply, MANY_TOOLS_FIX)
    if finding.is_problem:
        return Finding(
            MANY_TOOLS,
            FindingStatus.PROBLEM,
            f"with {MANY_TOOL_COUNT} tools {finding.evidence}, while one tool worked",
            likely_fix=MANY_TOOLS_FIX,
            surface=surface.value,
        )
    return finding
