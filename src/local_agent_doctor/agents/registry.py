from collections.abc import Sequence

from local_agent_doctor.agents.base import AgentAdapter
from local_agent_doctor.agents.claude_code import MessagesSurfaceAdapter
from local_agent_doctor.agents.codex import ResponsesSurfaceAdapter
from local_agent_doctor.agents.opencode import ChatSurfaceAdapter
from local_agent_doctor.servers.surfaces import ApiSurface


class UnknownAgentError(ValueError):
    pass


def all_adapters(disable_betas: bool = False) -> list[AgentAdapter]:
    return [
        MessagesSurfaceAdapter(disable_betas=disable_betas),
        ChatSurfaceAdapter(),
        ResponsesSurfaceAdapter(),
    ]


def agent_ids() -> list[str]:
    return [adapter.agent_id for adapter in all_adapters()]


def get_adapter(agent_id: str, disable_betas: bool = False) -> AgentAdapter:
    for adapter in all_adapters(disable_betas):
        if adapter.agent_id == agent_id:
            return adapter
    raise UnknownAgentError(agent_id)


def adapter_for_surface(surface: ApiSurface) -> AgentAdapter:
    for adapter in all_adapters():
        if adapter.capabilities.api_surface is surface:
            return adapter
    raise UnknownAgentError(surface.value)


def forbidden_config_names(adapters: Sequence[AgentAdapter] | None = None) -> frozenset[str]:
    names: set[str] = set()
    for adapter in adapters or all_adapters():
        names |= adapter.project_config_names
    return frozenset(names)
