import json
from dataclasses import dataclass
from types import TracebackType
from typing import Any
from urllib.parse import urlsplit

import httpx


class ServerUnreachableError(RuntimeError):
    pass


class InvalidServerAddressError(ValueError):
    pass


@dataclass(frozen=True)
class HttpReply:
    status: int
    body: Any
    text: str

    @property
    def ok(self) -> bool:
        return 200 <= self.status < 300


def normalise_base_url(address: str) -> str:
    parts = urlsplit(address.strip())
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise InvalidServerAddressError(f"not an http or https address: {address}")
    path = parts.path.rstrip("/")
    if path.endswith("/v1"):
        path = path[: -len("/v1")]
    return f"{parts.scheme}://{parts.netloc}{path}"


class ServerClient:
    def __init__(
        self,
        address: str,
        *,
        transport: httpx.BaseTransport | None = None,
        timeout_s: float = 120.0,
    ) -> None:
        self.base_url = normalise_base_url(address)
        self._http = httpx.Client(
            base_url=self.base_url, transport=transport, timeout=timeout_s, trust_env=False
        )

    def __enter__(self) -> "ServerClient":
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.close()

    def close(self) -> None:
        self._http.close()

    def _send(self, request: httpx.Request) -> HttpReply:
        try:
            response = self._http.send(request)
        except httpx.TimeoutException as error:
            return HttpReply(status=0, body=None, text=f"timed out: {error}")
        except httpx.TransportError as error:
            raise ServerUnreachableError(f"{self.base_url}: {error}") from error
        try:
            body = response.json()
        except (json.JSONDecodeError, UnicodeDecodeError):
            body = None
        return HttpReply(status=response.status_code, body=body, text=response.text[:2000])

    def get(self, path: str) -> HttpReply:
        return self._send(self._http.build_request("GET", path))

    def post(self, path: str, body: Any, headers: dict[str, str] | None = None) -> HttpReply:
        return self._send(self._http.build_request("POST", path, json=body, headers=headers))
