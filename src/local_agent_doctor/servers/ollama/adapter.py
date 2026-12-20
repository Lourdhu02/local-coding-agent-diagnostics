from collections.abc import Mapping
from typing import Any

from local_agent_doctor.servers.base import ServerAdapter, json_object, positive_int
from local_agent_doctor.servers.client import ServerClient


class OllamaServer(ServerAdapter):
    kind = "ollama"
    tested = True

    def detect(self, client: ServerClient) -> bool:
        return isinstance(json_object(client.get("/api/version")).get("version"), str)

    def version(self, client: ServerClient) -> str:
        return str(json_object(client.get("/api/version")).get("version", ""))

    def context_length(self, client: ServerClient, model: str | None) -> int | None:
        for entry in json_object(client.get("/api/ps")).get("models") or []:
            if not isinstance(entry, dict):
                continue
            if model is None or model in (entry.get("name"), entry.get("model")):
                found = positive_int(entry.get("context_length"))
                if found:
                    return found
        if model is None:
            return None
        info = json_object(client.post("/api/show", {"model": model})).get("model_info") or {}
        for key, value in info.items() if isinstance(info, dict) else []:
            if str(key).endswith(".context_length"):
                return positive_int(value)
        return None

    def template(self, client: ServerClient) -> tuple[str | None, Mapping[str, Any]]:
        return None, {}
