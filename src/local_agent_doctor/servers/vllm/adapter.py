from local_agent_doctor.servers.base import ServerAdapter, json_object
from local_agent_doctor.servers.client import ServerClient


class VllmServer(ServerAdapter):
    kind = "vllm"
    tested = True

    def detect(self, client: ServerClient) -> bool:
        return isinstance(json_object(client.get("/version")).get("version"), str)

    def version(self, client: ServerClient) -> str:
        return str(json_object(client.get("/version")).get("version", ""))
