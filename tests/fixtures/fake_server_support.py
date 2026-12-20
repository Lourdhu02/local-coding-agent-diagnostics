import json
from collections.abc import Callable, Mapping
from typing import Any

import httpx

Handler = Callable[[httpx.Request], httpx.Response]
Route = Any


def json_response(status: int, body: Any) -> httpx.Response:
    return httpx.Response(
        status, content=json.dumps(body).encode(), headers={"content-type": "application/json"}
    )


def routed_transport(routes: Mapping[tuple[str, str], Route]) -> httpx.MockTransport:
    def handle(request: httpx.Request) -> httpx.Response:
        route = routes.get((request.method, request.url.path))
        if route is None:
            return json_response(404, {"error": "not found"})
        if callable(route):
            result = route(request)
            if isinstance(result, httpx.Response):
                return result
            return json_response(200, result)
        return json_response(200, route)

    return httpx.MockTransport(handle)


def request_json(request: httpx.Request) -> Any:
    return json.loads(request.content.decode())
