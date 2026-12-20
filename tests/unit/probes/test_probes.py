from typing import Any

import httpx
from fake_server_support import json_response, request_json, routed_transport

from local_agent_doctor.diagnosis.categories import Category
from local_agent_doctor.diagnosis.fixes import likely_fix
from local_agent_doctor.probes import finding as probe
from local_agent_doctor.probes.finding import FindingStatus
from local_agent_doctor.probes.limits import probe_context_limit, probe_slots, required_context
from local_agent_doctor.probes.suite import ProbePlan, run_probes
from local_agent_doctor.servers.base import ServerInfo
from local_agent_doctor.servers.client import ServerClient
from local_agent_doctor.servers.surfaces import ApiSurface

CHAT_TOOL_CALL = {
    "choices": [
        {
            "message": {
                "content": None,
                "tool_calls": [
                    {"function": {"name": "read_file", "arguments": '{"path": "notes/today.txt"}'}}
                ],
            }
        }
    ]
}
TEXT_CALL = '<tool_call>{"name": "read_file", "arguments": {"path": "x"}}</tool_call>'
CHAT_TEXT_CALL = {"choices": [{"message": {"content": TEXT_CALL}}]}
CHAT_PLAIN = {"choices": [{"message": {"content": "ready"}}]}
CHAT_EMPTY_WITH_REASONING = {"choices": [{"message": {"content": "", "reasoning_content": "hmm"}}]}


def chat_route(*, single: Any, many: Any, plain: Any) -> Any:
    def answer(request: httpx.Request) -> Any:
        body = request_json(request)
        tools = body.get("tools") or []
        if not tools:
            return plain
        return single if len(tools) == 1 else many

    return answer


def plan(needed: dict[ApiSurface, list[str]], parallel: int = 1) -> ProbePlan:
    return ProbePlan(
        model="m", needed_by=needed, required_context=30000, parallel_requests=parallel
    )


def statuses_of(findings: list[Any], probe_id: str) -> list[FindingStatus]:
    return [finding.status for finding in findings if finding.probe == probe_id]


def test_healthy_chat_server_gives_no_problems() -> None:
    transport = routed_transport(
        {
            ("POST", "/v1/chat/completions"): chat_route(
                single=CHAT_TOOL_CALL, many=CHAT_TOOL_CALL, plain=CHAT_PLAIN
            )
        }
    )
    info = ServerInfo(kind="vllm", context_length=65536, slots=4)
    with ServerClient("http://127.0.0.1:8000", transport=transport) as client:
        report = run_probes(client, info, plan({ApiSurface.OPENAI_CHAT: ["opencode"]}, 2))
    assert report.problems == []
    assert report.served(ApiSurface.OPENAI_CHAT)
    assert not report.served(ApiSurface.OPENAI_RESPONSES)
    findings = list(report.findings)
    assert statuses_of(findings, probe.API_SURFACES).count(FindingStatus.SKIPPED) == 2
    assert statuses_of(findings, probe.MANY_TOOLS) == [FindingStatus.OK]


def test_text_tool_calls_and_missing_surface_are_problems_with_fixes() -> None:
    transport = routed_transport(
        {
            ("POST", "/v1/chat/completions"): chat_route(
                single=CHAT_TEXT_CALL, many=CHAT_TEXT_CALL, plain=CHAT_EMPTY_WITH_REASONING
            )
        }
    )
    info = ServerInfo(kind="llama-cpp", context_length=8192, slots=1)
    needed = {ApiSurface.OPENAI_CHAT: ["opencode"], ApiSurface.OPENAI_RESPONSES: ["responses tool"]}
    with ServerClient("http://127.0.0.1:8080", transport=transport) as client:
        report = run_probes(client, info, plan(needed, 2))
    problems = {finding.probe for finding in report.problems}
    assert problems == {
        probe.API_SURFACES,
        probe.STRUCTURED_TOOL_CALLS,
        probe.CONTEXT_LIMIT,
        probe.SLOTS,
        probe.REASONING_OUTPUT,
    }
    assert statuses_of(list(report.findings), probe.MANY_TOOLS) == [FindingStatus.SKIPPED]
    fix = likely_fix(Category.TOOL_CALL_AS_TEXT, report.findings)
    assert fix is not None and "tool-call parser" in fix
    empty_fix = likely_fix(Category.EMPTY_RESPONSE, report.findings)
    assert empty_fix is not None and "reasoning parser" in empty_fix


def test_many_tools_problem_only_when_one_tool_works() -> None:
    transport = routed_transport(
        {
            ("POST", "/v1/chat/completions"): chat_route(
                single=CHAT_TOOL_CALL, many=CHAT_TEXT_CALL, plain=CHAT_PLAIN
            )
        }
    )
    info = ServerInfo(kind="vllm", context_length=65536, slots=4)
    with ServerClient("http://127.0.0.1:8000", transport=transport) as client:
        report = run_probes(client, info, plan({ApiSurface.OPENAI_CHAT: ["opencode"]}))
    [many] = [finding for finding in report.findings if finding.probe == probe.MANY_TOOLS]
    assert many.is_problem
    assert "speculative decoding" in many.likely_fix


def test_failed_tool_request_is_an_error_finding() -> None:
    def failing(request: httpx.Request) -> httpx.Response:
        if request_json(request).get("tools"):
            return json_response(500, {"error": "boom"})
        return json_response(200, CHAT_PLAIN)

    transport = routed_transport({("POST", "/v1/chat/completions"): failing})
    with ServerClient("http://127.0.0.1:8000", transport=transport) as client:
        report = run_probes(client, ServerInfo(kind="other"), plan({ApiSurface.OPENAI_CHAT: ["x"]}))
    assert statuses_of(list(report.findings), probe.STRUCTURED_TOOL_CALLS) == [FindingStatus.ERROR]


def test_limits_without_server_data_are_skipped() -> None:
    assert probe_context_limit(None, 1000).status is FindingStatus.SKIPPED
    assert probe_slots(None, 2).status is FindingStatus.SKIPPED
    assert probe_slots(2, 2).status is FindingStatus.OK
    assert required_context(80000) == 20000 + 24000
