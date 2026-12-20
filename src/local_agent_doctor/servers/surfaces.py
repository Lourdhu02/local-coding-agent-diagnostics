import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

MESSAGES_API_VERSION = "2023-06-01"
PLACEHOLDER_KEY = "local-agent-doctor"

TOOL_TEXT_PATTERN = re.compile(
    r"<tool_call>|<\|tool_call|\[TOOL_CALLS\]|<function=|<invoke\b|<\|python_tag\|>|"
    r"\"name\"\s*:\s*\"[^\"]+\"\s*,\s*\"(?:arguments|parameters|input)\"\s*:",
    re.IGNORECASE,
)


class ApiSurface(StrEnum):
    ANTHROPIC_MESSAGES = "anthropic-messages"
    OPENAI_RESPONSES = "openai-responses"
    OPENAI_CHAT = "openai-chat"


SURFACE_PATHS: Mapping[ApiSurface, str] = {
    ApiSurface.OPENAI_CHAT: "/v1/chat/completions",
    ApiSurface.OPENAI_RESPONSES: "/v1/responses",
    ApiSurface.ANTHROPIC_MESSAGES: "/v1/messages",
}

SURFACE_TITLES: Mapping[ApiSurface, str] = {
    ApiSurface.OPENAI_CHAT: "OpenAI Chat Completions",
    ApiSurface.OPENAI_RESPONSES: "OpenAI Responses",
    ApiSurface.ANTHROPIC_MESSAGES: "Anthropic Messages",
}


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    parameters: Mapping[str, Any] = field(
        default_factory=lambda: {"type": "object", "properties": {}}
    )


@dataclass(frozen=True)
class SeenToolCall:
    name: str
    arguments: str

    @property
    def arguments_parse(self) -> bool:
        try:
            return isinstance(json.loads(self.arguments or "{}"), dict)
        except json.JSONDecodeError:
            return False


@dataclass(frozen=True)
class SurfaceReply:
    text: str = ""
    reasoning: str = ""
    tool_calls: tuple[SeenToolCall, ...] = ()


def request_headers(surface: ApiSurface) -> dict[str, str]:
    if surface is ApiSurface.ANTHROPIC_MESSAGES:
        return {"anthropic-version": MESSAGES_API_VERSION, "x-api-key": PLACEHOLDER_KEY}
    return {"authorization": f"Bearer {PLACEHOLDER_KEY}"}


def _chat_tool(tool: ToolSpec) -> dict[str, Any]:
    return {
        "type": "function",
        "function": {
            "name": tool.name,
            "description": tool.description,
            "parameters": dict(tool.parameters),
        },
    }


def _responses_tool(tool: ToolSpec) -> dict[str, Any]:
    return {
        "type": "function",
        "name": tool.name,
        "description": tool.description,
        "parameters": dict(tool.parameters),
    }


def _messages_tool(tool: ToolSpec) -> dict[str, Any]:
    return {
        "name": tool.name,
        "description": tool.description,
        "input_schema": dict(tool.parameters),
    }


def build_request(
    surface: ApiSurface,
    model: str,
    prompt: str,
    tools: Sequence[ToolSpec] = (),
    max_tokens: int = 256,
) -> dict[str, Any]:
    if surface is ApiSurface.OPENAI_CHAT:
        body: dict[str, Any] = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": max_tokens,
            "stream": False,
        }
        if tools:
            body["tools"] = [_chat_tool(tool) for tool in tools]
        return body
    if surface is ApiSurface.OPENAI_RESPONSES:
        body = {"model": model, "input": prompt, "max_output_tokens": max_tokens, "stream": False}
        if tools:
            body["tools"] = [_responses_tool(tool) for tool in tools]
        return body
    body = {
        "model": model,
        "max_tokens": max_tokens,
        "messages": [{"role": "user", "content": prompt}],
    }
    if tools:
        body["tools"] = [_messages_tool(tool) for tool in tools]
    return body


def _as_arguments(value: Any) -> str:
    if isinstance(value, str):
        return value
    return json.dumps(value if value is not None else {})


def _text_of(value: Any) -> str:
    return value if isinstance(value, str) else ""


def _parse_chat(body: Mapping[str, Any]) -> SurfaceReply:
    choices = body.get("choices") or [{}]
    message = choices[0].get("message") or {} if isinstance(choices[0], dict) else {}
    calls = tuple(
        SeenToolCall(
            name=str((call.get("function") or {}).get("name", "")),
            arguments=_as_arguments((call.get("function") or {}).get("arguments")),
        )
        for call in message.get("tool_calls") or []
        if isinstance(call, dict)
    )
    reasoning = _text_of(message.get("reasoning_content")) or _text_of(message.get("reasoning"))
    return SurfaceReply(
        text=_text_of(message.get("content")), reasoning=reasoning, tool_calls=calls
    )


def _parse_responses(body: Mapping[str, Any]) -> SurfaceReply:
    texts: list[str] = []
    reasoning: list[str] = []
    calls: list[SeenToolCall] = []
    for item in body.get("output") or []:
        if not isinstance(item, dict):
            continue
        kind = item.get("type")
        if kind == "function_call":
            calls.append(
                SeenToolCall(str(item.get("name", "")), _as_arguments(item.get("arguments")))
            )
        elif kind == "message":
            texts.extend(
                _text_of(part.get("text"))
                for part in item.get("content") or []
                if isinstance(part, dict)
            )
        elif kind == "reasoning":
            reasoning.extend(
                _text_of(part.get("text"))
                for part in (item.get("content") or item.get("summary") or [])
                if isinstance(part, dict)
            )
    return SurfaceReply(text="".join(texts), reasoning="".join(reasoning), tool_calls=tuple(calls))


def _parse_messages(body: Mapping[str, Any]) -> SurfaceReply:
    texts: list[str] = []
    reasoning: list[str] = []
    calls: list[SeenToolCall] = []
    for block in body.get("content") or []:
        if not isinstance(block, dict):
            continue
        kind = block.get("type")
        if kind == "text":
            texts.append(_text_of(block.get("text")))
        elif kind == "thinking":
            reasoning.append(_text_of(block.get("thinking")))
        elif kind == "tool_use":
            calls.append(
                SeenToolCall(str(block.get("name", "")), _as_arguments(block.get("input")))
            )
    return SurfaceReply(text="".join(texts), reasoning="".join(reasoning), tool_calls=tuple(calls))


def parse_reply(surface: ApiSurface, body: Any) -> SurfaceReply:
    if not isinstance(body, dict):
        return SurfaceReply()
    if surface is ApiSurface.OPENAI_CHAT:
        return _parse_chat(body)
    if surface is ApiSurface.OPENAI_RESPONSES:
        return _parse_responses(body)
    return _parse_messages(body)
