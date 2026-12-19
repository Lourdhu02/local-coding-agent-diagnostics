# Sandboxing agents during task runs

Checked on 18 December 2026. The threat model is in [SECURITY.md](../../SECURITY.md).

## What the agents provide themselves

| Agent | Own isolation | Limits | Mark |
|---|---|---|---|
| Claude Code | Optional Bash sandbox on macOS, Linux and WSL2; limits writes to the working folder and asks before network access | Off by default. "Bash sandboxing isn't a security boundary." Built-in Read, Edit and Write tools, hooks and local MCP servers run outside it. The docs point to containers or virtual machines | [V] https://code.claude.com/docs/en/sandboxing |
| Claude Code | `-p` without `--bare` runs project hooks and `.mcp.json` servers with no trust prompt | Task fixtures must not carry agent config, or the adapter must use `--bare` | [V] https://code.claude.com/docs/en/headless |
| Codex | `--sandbox read-only` (default), `workspace-write`, `danger-full-access` | Project-defined MCP servers can run commands outside the sandbox when trusted | [V] https://learn.chatgpt.com/docs/non-interactive-mode |
| OpenCode | Permission rules; `--auto` approves anything not denied | No OS-level sandbox found in the docs read | [V] https://github.com/anomalyco/opencode/blob/HEAD/services/site/src/docs/content/cli/commands.mdx, [I] for the absence |

None of the three gives the same isolation, so relying on each agent's own sandbox would make runs unequal and unsafe. [I]

## Options for this tool

| Option | Isolation | Cost | Fit |
|---|---|---|---|
| Throwaway directory on the host | Files only by convention; the agent can still reach the home folder, credentials and the network | None | Unsafe for untrusted fixtures and models [I] |
| Git worktree | Same as a directory; worktrees share the repository object store | None | A workflow tool, not isolation [I] |
| Container per task run | Separate filesystem; only the workspace is mounted; network can be limited | Needs Docker or Podman; agent images must be built and pinned | Proposed default ([ADR 0008](../adr/0008-container-sandbox-per-task-run.md)) |
| Devcontainer | A container described by a standard file | Aimed at interactive editors | Useful for contributors, not for runs [I] |
| Virtual machine | Strongest | Slow to start, heavy for 20 tasks x repeats | Documented option for users who need it [I] |

## Network for a container run

- The `none` driver leaves only a loopback device, so the agent could not reach the model server [V] https://docs.docker.com/engine/network/drivers/none/.
- `docker network create --internal` restricts external access; containers on it can reach each other, and the gateway and host can still talk to them [V] https://docs.docker.com/reference/cli/docker/network/create/. A model server on the host or in a container on the same internal network is therefore reachable, while the internet is not. [I]
- Agents may try to reach their vendor for updates, telemetry or model lists. Those calls must fail closed and be logged, not counted as task failures. Claude Code documents `GET /v1/models` at startup against the base URL [V] https://code.claude.com/docs/en/llm-gateway-protocol.

## Prior art

- Harbor runs each trial in Docker by default and can use cloud sandboxes [V] https://github.com/harbor-framework/harbor.
- Agent-12 uses throwaway sandboxes judged by the files left behind [V] https://github.com/nicedreamzapp/agent12.
- spark-evals ran inside a Multipass virtual machine [V] https://github.com/DanTup/spark-evals.

## Proposed approach

1. One container per task run, from a pinned image holding the agent at a recorded version. [I]
2. Only the task workspace is mounted, read-write; nothing from the user's home folder. [I]
3. An internal network that reaches only the model server address. [I]
4. Agent configuration written fresh into the container for each run, so the user's global agent settings are never read or changed. [I]
5. A `--no-container` mode for platforms without Docker, with a clear warning and the result marked as unsandboxed. [I]

Recorded in [ADR 0008](../adr/0008-container-sandbox-per-task-run.md) as Proposed, because it adds a Docker dependency that [ADR 0003](../adr/0003-talk-only-to-model-server-address.md) did not expect.
