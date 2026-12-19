# Launch and community

Checked on 18 December 2026.

## Where users gather

| Place | What happens there | Rules found | Mark |
|---|---|---|---|
| NVIDIA Developer Forums, DGX Spark / GB10 User Forum | Main hub for owners; has a **DGX Spark / GB10 Projects** subcategory where tool authors post | The pinned welcome post asks people to read the FAQ, search first, give reproduction steps and mark answers; nothing on self-promotion | [V] https://forums.developer.nvidia.com/t/welcome-please-read-before-posting/349335.md |
| Same forum, Projects subcategory | tool-eval-bench launched there on 17 April 2026 and the thread runs to many pages; llama-benchy and Toolery also launched there | Not stated beyond the general rules | [V] https://forums.developer.nvidia.com/t/introducing-tool-eval-bench-cli/366903; [S] https://forums.developer.nvidia.com/t/new-tool-llama-benchy-llama-bench-style-benchmarking-for-any-llm-backend-vllm-sglang-llama-cpp-etc/356698.md |
| r/LocalLLaMA | Largest local-model community | The wiki mirror describes a guideline that self-promotion stay under 10% of a user's content, affiliation must be disclosed, and posting needs a minimum karma; the live rules page could not be fetched | [S] https://r.datuan.dev/r/LocalLLaMA/wiki/index |
| Hacker News, Show HN | General developer audience | The project must be something people can try, made by the poster; no asking friends for upvotes; title starts with "Show HN" | [V] https://news.ycombinator.com/showhn.html |
| spark-arena Discord | Linked from sparkrun's description for live support | Not read | [V] https://github.com/spark-arena/sparkrun |
| Harbor Discord | Linked from Harbor's README | Not read | [V] https://github.com/harbor-framework/harbor |
| Agent issue trackers | Users report local-model failures in OpenCode, Codex and Claude Code issues; for example, titles mentioning "ollama" since 1 May 2026: OpenCode 72, Codex 15, Claude Code 4 | Issue trackers are for bugs; linking the tool there is only fitting when it reproduces the reported bug | [V] GitHub search API |

## How comparable tools launched

- **tool-eval-bench:** announced in the DGX Spark Projects forum, then released on PyPI; reached 448 stars and version 3.3.0. Forum users posted their own scores in the thread, which kept it active. [V] https://forums.developer.nvidia.com/t/introducing-tool-eval-bench-cli/366903, https://pypi.org/project/tool-eval-bench/
- **llama-benchy:** announced in the same forum; 797 stars [S] for the post, [V] https://github.com/eugr/llama-benchy for the stars.
- **sparkrun:** Discord for support, PyPI package, recipe registry that others contribute to; 573 stars [V] https://github.com/spark-arena/sparkrun.
- **Recipe repositories:** stars arrive within days of a model release (range 171 to 1,527) [V], see [claims-check.md](claims-check.md#per-model-recipe-repositories).
- **llmfit (41,504 stars):** no original launch post was found [S] https://pypi.org/project/llmfit/.

Pattern [I]: in this niche, tools that let users post their own result into a shared thread or table get repeat traffic. The result submission issue form already supports that ([.github/ISSUE_TEMPLATE/result_submission.yml](../../.github/ISSUE_TEMPLATE/result_submission.yml)).

## Proposed launch sequence

1. Post in the DGX Spark / GB10 Projects forum first, with the table, the install line and an invitation to post results. [I]
2. Show HN once the tool runs end to end for someone who is not the maintainer, because Show HN requires something people can try. [V] rule; [I] timing
3. r/LocalLLaMA after reading the live rules from a logged-in browser, disclosing that the poster maintains the project. [S] rules
4. Reply in agent issues only where a run reproduces the reported failure, with the run's result file. [I]
5. Tie launches to recipe weeks, when attention on a new model is highest. [I]

## Package and command name

Method: PyPI JSON API returns 404 for an unused name ([README.md](README.md#method)). PyPI also blocks names that differ only by separators from an existing project, so the version without hyphens was checked too. GitHub was searched for repositories with the exact name. [V] for each result below.

| Name | PyPI | Without hyphens | GitHub repositories with that name | Verdict |
|---|---|---|---|---|
| `local-agent-doctor` | Not found | `localagentdoctor`: not found | 0 | **Proposed** |
| `coding-agent-doctor` | Not found | `codingagentdoctor`: not found | 1 repository, 0 stars | Fallback |
| `toolcall-doctor` | Not found | not checked | aldi949/toolcall-doctor, 3 stars, related purpose | Rejected, too close to an existing tool |
| `agent-doctor` | Taken (an agent instrumentation SDK) | `agentdoctor` would collide | several | Rejected |
| `agentprobe`, `agentcheck`, `agentfit`, `agent-triage` | Taken | | | Rejected |
| `local-coding-agent-diagnostics` | Not found | | this repository | Too long for a command |

`local-agent-doctor` also returned 404 on the npm registry. Decision recorded in [ADR 0009](../adr/0009-package-name-local-agent-doctor.md) as Proposed, because the name should be registered on PyPI as a pending trusted publisher before anything is announced. "Doctor" is also used by tool-eval-bench and claude-code-local for their own checks [V]; the README must say how this tool differs. [I]
