from collections.abc import Mapping, Sequence

from local_agent_doctor.servers.base import NamedServer, ServerAdapter, ServerInfo
from local_agent_doctor.servers.client import ServerClient
from local_agent_doctor.servers.llama_cpp import LlamaCppServer
from local_agent_doctor.servers.ollama import OllamaServer
from local_agent_doctor.servers.vllm import VllmServer

SERVER_KINDS: Sequence[str] = ("vllm", "llama-cpp", "ollama", "lm-studio", "sglang", "other")

_KNOWN: Mapping[str, ServerAdapter] = {
    adapter.kind: adapter for adapter in (LlamaCppServer(), OllamaServer(), VllmServer())
}


class ModelChoiceError(ValueError):
    pass


def adapter_for_kind(kind: str) -> ServerAdapter:
    if kind not in SERVER_KINDS:
        raise ValueError(f"unknown server kind {kind}")
    return _KNOWN.get(kind) or NamedServer(kind)


def detect_adapter(client: ServerClient) -> ServerAdapter:
    for adapter in _KNOWN.values():
        if adapter.detect(client):
            return adapter
    return NamedServer("other")


def identify(client: ServerClient, kind: str | None = None, model: str | None = None) -> ServerInfo:
    adapter = adapter_for_kind(kind) if kind else detect_adapter(client)
    return adapter.describe(client, model)


def choose_model(info: ServerInfo, requested: str | None) -> str:
    if requested:
        return requested
    if len(info.models) == 1:
        return info.models[0]
    if not info.models:
        raise ModelChoiceError("the server lists no model; pass --model")
    raise ModelChoiceError(
        "the server lists several models; pass --model: " + ", ".join(info.models)
    )
