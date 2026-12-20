from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from local_agent_doctor.probes.finding import Finding
from local_agent_doctor.probes.limits import probe_context_limit, probe_slots
from local_agent_doctor.probes.reasoning import probe_reasoning_output
from local_agent_doctor.probes.surfaces import SurfaceStatus, check_surfaces, surface_findings
from local_agent_doctor.probes.tool_calls import probe_many_tools, probe_tool_calls
from local_agent_doctor.servers.base import ServerInfo
from local_agent_doctor.servers.client import ServerClient
from local_agent_doctor.servers.surfaces import ApiSurface


@dataclass(frozen=True)
class ProbePlan:
    model: str
    needed_by: Mapping[ApiSurface, Sequence[str]]
    required_context: int
    parallel_requests: int = 1


@dataclass(frozen=True)
class ProbeReport:
    findings: tuple[Finding, ...]
    statuses: Mapping[ApiSurface, SurfaceStatus] = field(default_factory=dict)

    def served(self, surface: ApiSurface) -> bool:
        status = self.statuses.get(surface)
        return status is not None and status.served

    @property
    def problems(self) -> list[Finding]:
        return [finding for finding in self.findings if finding.is_problem]


def _reasoning_surface(plan: ProbePlan, served: list[ApiSurface]) -> ApiSurface | None:
    if ApiSurface.OPENAI_CHAT in served:
        return ApiSurface.OPENAI_CHAT
    needed = [surface for surface in served if surface in plan.needed_by]
    candidates = needed or served
    return candidates[0] if candidates else None


def run_probes(client: ServerClient, info: ServerInfo, plan: ProbePlan) -> ProbeReport:
    statuses = check_surfaces(client, plan.model)
    findings = surface_findings(statuses, plan.needed_by)
    served = [surface for surface, status in statuses.items() if status.served]
    for surface in served:
        if surface not in plan.needed_by:
            continue
        single = probe_tool_calls(client, surface, plan.model)
        findings.append(single)
        findings.append(probe_many_tools(client, surface, plan.model, single))
    findings.append(probe_context_limit(info.context_length, plan.required_context))
    findings.append(probe_slots(info.slots, plan.parallel_requests))
    reasoning_surface = _reasoning_surface(plan, served)
    if reasoning_surface is not None:
        findings.append(probe_reasoning_output(client, reasoning_surface, plan.model))
    return ProbeReport(findings=tuple(findings), statuses=statuses)
