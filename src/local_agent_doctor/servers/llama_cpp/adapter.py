from collections.abc import Mapping
from typing import Any

from local_agent_doctor.servers.base import ServerAdapter, json_object, positive_int
from local_agent_doctor.servers.client import ServerClient


class LlamaCppServer(ServerAdapter):
    kind = "llama-cpp"
    tested = True

    def _props(self, client: ServerClient) -> dict[str, Any]:
        return json_object(client.get("/props"))

    def detect(self, client: ServerClient) -> bool:
        props = self._props(client)
        return "default_generation_settings" in props or "total_slots" in props

    def version(self, client: ServerClient) -> str:
        return str(self._props(client).get("build_info", ""))

    def context_length(self, client: ServerClient, model: str | None) -> int | None:
        settings = self._props(client).get("default_generation_settings") or {}
        found = positive_int(settings.get("n_ctx")) if isinstance(settings, dict) else None
        return found or super().context_length(client, model)

    def slots(self, client: ServerClient) -> int | None:
        return positive_int(self._props(client).get("total_slots"))

    def template(self, client: ServerClient) -> tuple[str | None, Mapping[str, Any]]:
        props = self._props(client)
        template = props.get("chat_template")
        caps = props.get("chat_template_caps")
        return (
            template if isinstance(template, str) else None,
            caps if isinstance(caps, dict) else {},
        )
