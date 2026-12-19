# Security policy

## Supported versions

No version has been released yet. Once releases start, the policy will be:

| Version | Security fixes |
|---|---|
| Latest 0.x minor release | Yes |
| Older 0.x releases | No, upgrade to the latest |
| Unreleased `main` | Fixed on `main`, not backported |

After 1.0.0 the support window is set in [docs/RELEASES.md](docs/RELEASES.md).

## Reporting a vulnerability

Report privately. Do not open a public issue, discussion or pull request for a vulnerability.

- Preferred: [GitHub private vulnerability reporting](https://github.com/Lourdhu02/local-coding-agent-diagnostics/security/advisories/new).
- Alternative: email [b.lourdhuraju1234@gmail.com](mailto:b.lourdhuraju1234@gmail.com).

Include the affected version or commit, the agent and model server involved, steps to reproduce and the impact you expect. Do not send real API keys, tokens or private data; use placeholders.

## What to expect

These are targets for a project with one maintainer, not guarantees:

| Step | Target |
|---|---|
| Acknowledge the report | 7 days |
| Initial assessment and severity | 14 days |
| Fix or mitigation released | 90 days, sooner for high severity |
| Public advisory | When the fix is released, or at 90 days by agreement with the reporter |

Reporters are credited in the advisory unless they ask not to be.

## Threats specific to this project

This tool will run coding agents that execute shell commands and edit files, driven by a model whose output nobody controls. Please report anything that weakens these protections.

### Agents act on the filesystem and shell

- Each task is planned to run in a fresh throwaway workspace created from a fixture, never in the user's own repository or home directory.
- The tool must not pass the user's working directory, shell history, SSH keys or cloud credentials into the workspace.
- A file or command that escapes the task workspace (for example via `..` paths, symlinks, absolute paths or a sub-agent) is a vulnerability in this tool if the tool's own isolation should have stopped it.
- Each task run is planned to run in its own container with only the task workspace mounted and a network that reaches only the model server ([ADR 0008](docs/adr/0008-container-sandbox-per-task-run.md), Proposed). Agents' own sandboxes are not relied on; Claude Code's documentation says its Bash sandbox is not a security boundary.
- An unsandboxed mode is planned for platforms without containers. In that mode, run the tool in a virtual machine or a separate user account, and never as root or administrator.
- Without `--bare`, `claude -p` runs a project's hooks and MCP servers with no trust prompt. Task fixtures must not contain agent configuration, and adapters must not load it from the workspace.

### Model server endpoints and API keys

- The tool sends prompts only to the model server address you configure. It should not contact any other host.
- Some agents require an API key setting even for a local server. Keys are read from the environment and must never be written to the SQLite store, logs, recorded transcripts, reports or result submissions. A key that leaks into any of these is a vulnerability.
- Bind local model servers to `127.0.0.1` or a private network. Do not expose an unauthenticated server to the internet to run this tool.

### Untrusted task fixtures and result files

- Task fixtures and result files submitted by the community are untrusted until reviewed. A fixture can contain scripts or MCP servers that run during a task.
- Result files are data. The tool must never execute content from a result file.
- The report page shows model output and agent transcripts. The report generator must escape that content, so a crafted model reply cannot inject script into the published table.

## Out of scope

- Vulnerabilities in Claude Code, Codex, OpenCode or other agents: report them to that agent's vendor.
- Vulnerabilities in model servers, model weights or container images: report them to that project.
- A model writing wrong or harmful code inside the task workspace. Measuring that behaviour is the purpose of the tool, unless it escapes the workspace as described above.
