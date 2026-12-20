from local_agent_doctor.probes.finding import REASONING_OUTPUT, Finding, FindingStatus
from local_agent_doctor.servers.client import ServerClient
from local_agent_doctor.servers.surfaces import (
    SURFACE_PATHS,
    ApiSurface,
    build_request,
    parse_reply,
    request_headers,
)

REASONING_PROMPT = "Reply with the single word ready."
REASONING_FIX = "check the reasoning parser setting in the server's launch flags."


def probe_reasoning_output(client: ServerClient, surface: ApiSurface, model: str) -> Finding:
    reply = client.post(
        SURFACE_PATHS[surface],
        build_request(surface, model, REASONING_PROMPT, max_tokens=1024),
        request_headers(surface),
    )
    if not reply.ok:
        return Finding(
            REASONING_OUTPUT,
            FindingStatus.ERROR,
            f"the request failed with HTTP {reply.status}",
            surface=surface.value,
        )
    parsed = parse_reply(surface, reply.body)
    if parsed.text.strip() or parsed.tool_calls:
        return Finding(
            REASONING_OUTPUT, FindingStatus.OK, "the reply held content", surface=surface.value
        )
    evidence = (
        "the reply held reasoning but no content and no tool call"
        if parsed.reasoning.strip()
        else "the reply held no content and no tool call"
    )
    return Finding(
        REASONING_OUTPUT,
        FindingStatus.PROBLEM,
        evidence,
        likely_fix=REASONING_FIX,
        surface=surface.value,
    )
