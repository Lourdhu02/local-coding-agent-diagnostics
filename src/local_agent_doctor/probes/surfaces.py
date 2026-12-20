from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from local_agent_doctor.probes.finding import API_SURFACES, Finding, FindingStatus
from local_agent_doctor.servers.client import ServerClient
from local_agent_doctor.servers.surfaces import (
    SURFACE_PATHS,
    SURFACE_TITLES,
    ApiSurface,
    build_request,
    request_headers,
)

MINIMAL_PROMPT = "Reply with the word OK."


@dataclass(frozen=True)
class SurfaceStatus:
    surface: ApiSurface
    served: bool
    http_status: int
    detail: str = ""


def check_surfaces(client: ServerClient, model: str) -> dict[ApiSurface, SurfaceStatus]:
    statuses: dict[ApiSurface, SurfaceStatus] = {}
    for surface in ApiSurface:
        reply = client.post(
            SURFACE_PATHS[surface],
            build_request(surface, model, MINIMAL_PROMPT, max_tokens=16),
            request_headers(surface),
        )
        detail = "" if reply.ok else reply.text.strip()[:200]
        statuses[surface] = SurfaceStatus(surface, reply.ok, reply.status, detail)
    return statuses


def surface_findings(
    statuses: Mapping[ApiSurface, SurfaceStatus],
    needed_by: Mapping[ApiSurface, Sequence[str]],
) -> list[Finding]:
    findings: list[Finding] = []
    for surface, status in statuses.items():
        path = SURFACE_PATHS[surface]
        users = list(needed_by.get(surface, ()))
        details = {"http_status": status.http_status, "needed_by": users}
        if status.served:
            findings.append(
                Finding(
                    API_SURFACES,
                    FindingStatus.OK,
                    f"{SURFACE_TITLES[surface]} ({path}) answered",
                    surface=surface.value,
                    details=details,
                )
            )
        elif users:
            findings.append(
                Finding(
                    API_SURFACES,
                    FindingStatus.PROBLEM,
                    f"{SURFACE_TITLES[surface]} ({path}) did not answer "
                    f"(HTTP {status.http_status}), and {', '.join(users)} needs it",
                    likely_fix=f"use a server version that serves {path}, or another server.",
                    surface=surface.value,
                    details=details,
                )
            )
        else:
            findings.append(
                Finding(
                    API_SURFACES,
                    FindingStatus.SKIPPED,
                    f"{SURFACE_TITLES[surface]} ({path}) did not answer; no selected tool needs it",
                    surface=surface.value,
                    details=details,
                )
            )
    return findings
