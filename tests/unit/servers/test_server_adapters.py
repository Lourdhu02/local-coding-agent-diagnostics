import httpx
import pytest
from fake_server_support import json_response, routed_transport

from local_agent_doctor.servers.client import (
    InvalidServerAddressError,
    ServerClient,
    ServerUnreachableError,
    normalise_base_url,
)
from local_agent_doctor.servers.identify import (
    ModelChoiceError,
    adapter_for_kind,
    choose_model,
    identify,
)

MODELS = {"object": "list", "data": [{"id": "qwen-coder", "max_model_len": 65536}]}


def test_base_url_is_normalised_and_validated() -> None:
    assert normalise_base_url("http://127.0.0.1:8000/v1/") == "http://127.0.0.1:8000"
    assert normalise_base_url("https://box:9000/prefix") == "https://box:9000/prefix"
    with pytest.raises(InvalidServerAddressError):
        normalise_base_url("127.0.0.1:8000")


def test_vllm_is_detected_with_version_and_context() -> None:
    transport = routed_transport(
        {("GET", "/version"): {"version": "0.14.1"}, ("GET", "/v1/models"): MODELS}
    )
    with ServerClient("http://127.0.0.1:8000", transport=transport) as client:
        info = identify(client)
    assert (info.kind, info.version, info.models, info.context_length) == (
        "vllm",
        "0.14.1",
        ("qwen-coder",),
        65536,
    )
    assert info.slots is None


def test_llama_cpp_reads_props() -> None:
    props = {
        "default_generation_settings": {"n_ctx": 32768},
        "total_slots": 4,
        "chat_template": "{{ messages }}",
        "chat_template_caps": {"supports_tools": True},
        "build_info": "b7001-abc123",
    }
    transport = routed_transport({("GET", "/props"): props, ("GET", "/v1/models"): MODELS})
    with ServerClient("http://127.0.0.1:8080", transport=transport) as client:
        info = identify(client)
    assert (info.kind, info.version, info.context_length, info.slots) == (
        "llama-cpp",
        "b7001-abc123",
        32768,
        4,
    )
    assert info.template_caps == {"supports_tools": True}


def test_ollama_reads_allocated_context_from_ps() -> None:
    transport = routed_transport(
        {
            ("GET", "/api/version"): {"version": "0.13.0"},
            ("GET", "/v1/models"): {"data": [{"id": "qwen3:8b"}]},
            ("GET", "/api/ps"): {"models": [{"name": "qwen3:8b", "context_length": 8192}]},
        }
    )
    with ServerClient("http://127.0.0.1:11434", transport=transport) as client:
        info = identify(client)
    assert (info.kind, info.context_length) == ("ollama", 8192)


def test_ollama_falls_back_to_show() -> None:
    transport = routed_transport(
        {
            ("GET", "/api/version"): {"version": "0.13.0"},
            ("GET", "/v1/models"): {"data": [{"id": "a"}, {"id": "b"}]},
            ("GET", "/api/ps"): {"models": []},
            ("POST", "/api/show"): {"model_info": {"qwen3.context_length": 40960}},
        }
    )
    with ServerClient("http://127.0.0.1:11434", transport=transport) as client:
        info = identify(client, model="b")
    assert info.context_length == 40960


def test_unknown_server_is_other_and_untested() -> None:
    transport = routed_transport({("GET", "/v1/models"): MODELS})
    with ServerClient("http://127.0.0.1:1234", transport=transport) as client:
        info = identify(client)
        named = identify(client, kind="sglang")
    assert (info.kind, info.tested) == ("other", False)
    assert named.kind == "sglang"
    with pytest.raises(ValueError):
        adapter_for_kind("mystery")


def test_model_choice_rules() -> None:
    transport = routed_transport({("GET", "/v1/models"): {"data": [{"id": "a"}, {"id": "b"}]}})
    with ServerClient("http://127.0.0.1:1234", transport=transport) as client:
        info = identify(client)
    assert choose_model(info, "b") == "b"
    with pytest.raises(ModelChoiceError):
        choose_model(info, None)


def test_connection_failure_raises_unreachable() -> None:
    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    client = ServerClient("http://127.0.0.1:9", transport=httpx.MockTransport(refuse))
    with client, pytest.raises(ServerUnreachableError):
        client.get("/v1/models")


def test_timeouts_and_non_json_bodies_become_replies() -> None:
    def slow(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow", request=request)

    with ServerClient("http://127.0.0.1:9", transport=httpx.MockTransport(slow)) as client:
        assert client.get("/v1/models").status == 0
    plain = httpx.MockTransport(lambda request: httpx.Response(200, text="Ollama is running"))
    with ServerClient("http://127.0.0.1:9", transport=plain) as client:
        reply = client.get("/")
    assert (reply.ok, reply.body, reply.text) == (True, None, "Ollama is running")
    assert json_response(201, {}).status_code == 201
