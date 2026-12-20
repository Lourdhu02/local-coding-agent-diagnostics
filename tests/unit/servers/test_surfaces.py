import json

from local_agent_doctor.servers.surfaces import (
    ApiSurface,
    SeenToolCall,
    ToolSpec,
    build_request,
    parse_reply,
    request_headers,
)

TOOL = ToolSpec(
    "read_file", "Read a file", {"type": "object", "properties": {"path": {"type": "string"}}}
)


def test_requests_use_each_surface_tool_format() -> None:
    chat = build_request(ApiSurface.OPENAI_CHAT, "m", "hi", [TOOL], 16)
    responses = build_request(ApiSurface.OPENAI_RESPONSES, "m", "hi", [TOOL], 16)
    messages = build_request(ApiSurface.ANTHROPIC_MESSAGES, "m", "hi", [TOOL], 16)
    assert chat["tools"][0]["function"]["name"] == "read_file"
    assert chat["max_tokens"] == 16
    assert responses["tools"][0]["name"] == "read_file"
    assert responses["max_output_tokens"] == 16
    assert messages["tools"][0]["input_schema"]["properties"]["path"] == {"type": "string"}
    assert "tools" not in build_request(ApiSurface.OPENAI_CHAT, "m", "hi")
    assert "anthropic-version" in request_headers(ApiSurface.ANTHROPIC_MESSAGES)


def test_chat_reply_with_tool_call_and_reasoning() -> None:
    body = {
        "choices": [
            {
                "message": {
                    "content": None,
                    "reasoning_content": "thinking",
                    "tool_calls": [
                        {"function": {"name": "read_file", "arguments": '{"path": "a"}'}}
                    ],
                }
            }
        ]
    }
    reply = parse_reply(ApiSurface.OPENAI_CHAT, body)
    assert reply.tool_calls == (SeenToolCall("read_file", '{"path": "a"}'),)
    assert reply.reasoning == "thinking"
    assert reply.text == ""


def test_responses_reply_items() -> None:
    body = {
        "output": [
            {"type": "reasoning", "content": [{"type": "reasoning_text", "text": "hmm"}]},
            {"type": "function_call", "name": "read_file", "arguments": '{"path": "a"}'},
            {"type": "message", "content": [{"type": "output_text", "text": "done"}]},
        ]
    }
    reply = parse_reply(ApiSurface.OPENAI_RESPONSES, body)
    assert reply.text == "done"
    assert reply.reasoning == "hmm"
    assert reply.tool_calls[0].name == "read_file"


def test_messages_reply_blocks() -> None:
    body = {
        "content": [
            {"type": "thinking", "thinking": "plan"},
            {"type": "text", "text": "ok"},
            {"type": "tool_use", "name": "read_file", "input": {"path": "a"}},
        ]
    }
    reply = parse_reply(ApiSurface.ANTHROPIC_MESSAGES, body)
    assert json.loads(reply.tool_calls[0].arguments) == {"path": "a"}
    assert (reply.text, reply.reasoning) == ("ok", "plan")


def test_argument_parse_check_and_non_object_bodies() -> None:
    assert SeenToolCall("x", '{"a": 1}').arguments_parse
    assert not SeenToolCall("x", '{"a": ').arguments_parse
    assert not SeenToolCall("x", "[1]").arguments_parse
    assert parse_reply(ApiSurface.OPENAI_CHAT, "oops").tool_calls == ()
