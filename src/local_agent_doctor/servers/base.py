from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from local_agent_doctor.servers.client import HttpReply, ServerClient

CONTEXT_FIELDS = (
    "max_model_len",
    "context_length",
    "context_window",
    "n_ctx",
    "max_context_length",
)


@dataclass(frozen=True)
class ServerInfo:
    kind: str
    version: str = ""
    models: tuple[str, ...] = ()
    context_length: int | None = None
    slots: int | None = None
    chat_template: str | None = None
    template_caps: Mapping[str, Any] = field(default_factory=dict)
    tested: bool = True


def json_object(reply: HttpReply) -> dict[str, Any]:
    if reply.ok and isinstance(reply.body, dict):
        return reply.body
    return {}


def positive_int(value: Any) -> int | None:
    if isinstance(value, int) and not isinstance(value, bool) and value > 0:
        return value
    return None


class ServerAdapter:
    kind = "other"
    tested = False

    def detect(self, client: ServerClient) -> bool:
        return False

    def version(self, client: ServerClient) -> str:
        return ""

    def model_entries(self, client: ServerClient) -> list[dict[str, Any]]:
        data = json_object(client.get("/v1/models")).get("data")
        return [entry for entry in data or [] if isinstance(entry, dict)]

    def context_length(self, client: ServerClient, model: str | None) -> int | None:
        for entry in self.model_entries(client):
            if model is None or entry.get("id") == model:
                for name in CONTEXT_FIELDS:
                    found = positive_int(entry.get(name))
                    if found:
                        return found
        return None

    def slots(self, client: ServerClient) -> int | None:
        return None

    def template(self, client: ServerClient) -> tuple[str | None, Mapping[str, Any]]:
        return None, {}

    def describe(self, client: ServerClient, model: str | None = None) -> ServerInfo:
        models = tuple(
            str(entry.get("id")) for entry in self.model_entries(client) if entry.get("id")
        )
        chosen = model or (models[0] if len(models) == 1 else None)
        template, caps = self.template(client)
        return ServerInfo(
            kind=self.kind,
            version=self.version(client),
            models=models,
            context_length=self.context_length(client, chosen),
            slots=self.slots(client),
            chat_template=template,
            template_caps=caps,
            tested=self.tested,
        )


class NamedServer(ServerAdapter):
    def __init__(self, kind: str) -> None:
        self.kind = kind
