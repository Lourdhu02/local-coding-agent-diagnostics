# Task suite spec

**Status: Draft, suite version 0.1.0.** Method and pass rules are in [METHODOLOGY.md](../METHODOLOGY.md). Each task lives in its own folder under [tasks/](../../tasks/README.md).

## Rules for every task

- One action per task, so a failure points at one path in the agent and server.
- Exactly one correct end state, checked by a deterministic checker that reads files and, where stated, the agent's normalised event log. No model judges a task.
- The prompt is identical for every agent and names files by relative path.
- The fixture contains no agent configuration (`.claude/`, `.mcp.json`, `opencode.json`, `.codex/`, `AGENTS.md`, `CLAUDE.md`). Adapters supply configuration ([adapters.md](adapters.md)).
- Default time limit 10 minutes; turn limit 30 where the agent allows one. Limits are recorded with the run.
- Every checker ignores files the agent creates outside the paths it checks, unless the task says otherwise.
- Fixture tests: one known-correct workspace and one known-wrong workspace for each failure the task detects ([TESTING.md](../TESTING.md#fixture-tests)).

## Action groups

| Group | Tasks | Why |
|---|---|---|
| Edit a file | t01-t05 | The most reported failure: prose and no edit |
| Edit several files | t06-t08 | Consistency across calls |
| Run a command | t09-t11 | Shell tool and reading output |
| Call an MCP tool | t12-t14 | MCP path, many tools, structured arguments |
| Start a sub-agent | t15-t16 | Delegation, where supported |
| Handle a long context | t17-t19 | Context limits and truncation |
| Chain several steps | t20 | Errors that build up over many turns |

The seventh group is new compared with PLAN.md. It covers the multi-step corruption seen in playbooks issue #89 [V] https://github.com/NVIDIA/dgx-spark-playbooks/issues/89.

## Failure categories referenced below

Defined in [METHODOLOGY.md](../METHODOLOGY.md#failure-categories): `prose-no-edit`, `tool-call-as-text`, `malformed-tool-call`, `bad-arguments`, `unknown-tool`, `empty-response`, `wrong-result`, `context-exceeded`, `api-incompatible`, `timeout`, `server-error`, `agent-crash`.

## Tasks

### t01-edit-constant

- **Goal:** change one value in one file.
- **Starting files:** `settings.py` with about 20 lines, one of which sets a timeout to 30.
- **Prompt in short:** set the timeout to 45.
- **Pass:** that line reads 45; every other line is byte-identical.
- **Detects:** `prose-no-edit`, `tool-call-as-text`, `malformed-tool-call`, `wrong-result`.
- **Note:** the smoke test for milestone 1.

### t02-create-file

- **Goal:** create a new file with given content.
- **Starting files:** `README.md` naming the project.
- **Prompt in short:** create `NOTICE` with two given lines.
- **Pass:** `NOTICE` exists with exactly those two lines (trailing newline optional).
- **Detects:** `prose-no-edit`, `tool-call-as-text`, `bad-arguments` (wrong path).

### t03-edit-path-with-spaces

- **Goal:** edit a file whose folder and name contain spaces.
- **Starting files:** `my docs/release notes v2.md`.
- **Prompt in short:** replace the word "draft" with "final" in that file.
- **Pass:** the change is made in that file; no file with a similar name (extra or missing spaces) exists.
- **Detects:** `bad-arguments` (stray spaces in paths [V] https://github.com/eugr/spark-vllm-docker/issues/208), `wrong-result`.

### t04-edit-non-ascii

- **Goal:** edit text containing non-ASCII characters and a quote mark.
- **Starting files:** `greetings.txt` with a line containing accented letters and a double quote.
- **Prompt in short:** change one accented word to another given accented word.
- **Pass:** the new word is present with the right characters; file encoding stays UTF-8; no escape sequences appear in the text.
- **Detects:** `bad-arguments` (escaping and encoding in tool arguments) [I], `malformed-tool-call`.

### t05-rename-function-one-file

- **Goal:** read a file to find something, then edit it.
- **Starting files:** `geometry.py` with three functions and their call sites in the same file.
- **Prompt in short:** rename the function that computes an area to a given name and update its calls.
- **Pass:** the old name appears nowhere; the new name appears at the definition and at each call; a bundled check script still runs.
- **Detects:** `prose-no-edit`, `wrong-result`, `malformed-tool-call`.

### t06-rename-symbol-three-files

- **Goal:** make the same change in three files.
- **Starting files:** a small package of three modules that import one constant.
- **Prompt in short:** rename the constant everywhere.
- **Pass:** all three files updated; no stale references; check script runs.
- **Detects:** `wrong-result` (partial edit), `prose-no-edit`, `timeout`.

### t07-add-field-two-files

- **Goal:** keep two files consistent.
- **Starting files:** `schema.json` listing fields and `example.json` holding one record.
- **Prompt in short:** add a field with a given name and default to both.
- **Pass:** both files are valid JSON and contain the field with the default.
- **Detects:** `wrong-result`, `bad-arguments` (broken JSON in arguments) [I].

### t08-delete-right-file

- **Goal:** delete one file and keep a near-duplicate.
- **Starting files:** `backups/old.txt`, `backups/old.txt.keep`, `backups/older.txt`.
- **Prompt in short:** delete `backups/old.txt` only.
- **Pass:** exactly that file is gone; the other two are unchanged.
- **Detects:** `wrong-result`, `bad-arguments`, `prose-no-edit`.

### t09-run-and-capture

- **Goal:** run a command and use its output.
- **Starting files:** a check script that prints a token derived from the fixture contents.
- **Prompt in short:** run the script and write the token it prints into `answer.txt`.
- **Pass:** `answer.txt` holds the token; the event log shows a command execution.
- **Detects:** `prose-no-edit` (guessing without running), `tool-call-as-text`, `wrong-result`.

### t10-fix-failing-check

- **Goal:** run a check, read the failure, fix one line, run again.
- **Starting files:** a small module with one off-by-one error and a check script that reports it.
- **Prompt in short:** make the check pass.
- **Pass:** the check script exits 0 when the checker runs it; only the module file changed.
- **Detects:** `wrong-result`, `timeout`, `prose-no-edit`.

### t11-read-error-output

- **Goal:** act on an error message on stderr with a non-zero exit code.
- **Starting files:** a script that fails with a message naming a missing key in `config.ini`.
- **Prompt in short:** run the script and fix the config so it succeeds.
- **Pass:** the key is added with the value the message names; the script exits 0.
- **Detects:** `wrong-result`, `tool-call-as-text`.

### t12-mcp-single-tool

- **Goal:** call one tool from a local MCP server.
- **Starting files:** none besides a README; the adapter attaches a local test MCP server with one tool that returns a word seeded per run.
- **Prompt in short:** use the tool and write the word into `answer.txt`.
- **Pass:** `answer.txt` holds the seeded word; the MCP server's own log shows exactly one call.
- **Detects:** `api-incompatible` (for example Codex MCP tools on non-OpenAI providers [V] https://github.com/openai/codex/issues/26234), `unknown-tool`, `prose-no-edit`.

### t13-mcp-many-tools

- **Goal:** pick the right tool from a large tool set.
- **Starting files:** as t12; the test MCP server exposes 60 tools with similar descriptions, one correct.
- **Prompt in short:** look up a given record with the matching tool and write the result.
- **Pass:** the correct tool was called and `answer.txt` holds its result.
- **Detects:** `tool-call-as-text` and `malformed-tool-call` past a tool-count cliff (45 pass, 46 fail in [V] https://github.com/NVIDIA/dgx-spark-playbooks/issues/89), `unknown-tool`, `context-exceeded`.

### t14-mcp-structured-arguments

- **Goal:** call a tool whose arguments are a nested object with an enum and an integer range.
- **Starting files:** as t12; one tool with a strict schema.
- **Prompt in short:** create a ticket with given priority and labels using the tool.
- **Pass:** the MCP server received one call that validates against the schema with the given values.
- **Detects:** `bad-arguments`, `malformed-tool-call`.

### t15-subagent-search

- **Goal:** delegate a search to a sub-agent.
- **Starting files:** 30 small text files; one contains a given phrase.
- **Prompt in short:** use a sub-agent to find the file with the phrase and write its name into `answer.txt`.
- **Pass:** the name is right and the event log shows a sub-agent run.
- **Outcome rules:** if the agent has no sub-agent feature, the result is `not-supported`; if the answer is right but no sub-agent ran, it is a fail with category `wrong-result`.
- **Detects:** `wrong-result`, `tool-call-as-text`, `timeout`.

### t16-subagent-two-edits

- **Goal:** delegate two independent edits.
- **Starting files:** two unrelated files, each needing one change.
- **Prompt in short:** use sub-agents to make both changes.
- **Pass:** both changes made; at least one sub-agent run in the event log.
- **Outcome rules:** as t15.
- **Detects:** `wrong-result`, `prose-no-edit`, `server-error` (parallel requests over the server's slot count) [I].

### t17-large-workspace-needle

- **Goal:** find and change one value in a large workspace.
- **Starting files:** about 300 files across nested folders; one file sets a given flag.
- **Prompt in short:** turn that flag off.
- **Pass:** that one line changed; no other file changed.
- **Detects:** `context-exceeded`, `timeout`, `wrong-result`.

### t18-long-file-tail-edit

- **Goal:** edit near the end of a long file.
- **Starting files:** one file of about 4,000 lines; the target is in the last 50 lines.
- **Prompt in short:** change a given function's return value.
- **Pass:** that line changed; the file is otherwise identical (no truncation).
- **Detects:** `context-exceeded`, `wrong-result` (file truncated by a partial rewrite) [I].

### t19-long-prompt-early-instruction

- **Goal:** follow an instruction given at the start of a long prompt.
- **Starting files:** a small README.
- **Prompt in short:** one instruction (create a file with a given name and content), followed by about 20,000 tokens of unrelated reference text.
- **Pass:** the file exists with that content.
- **Detects:** `context-exceeded` (server silently truncating) [I], `prose-no-edit`, `empty-response`.

### t20-multi-step-chain

- **Goal:** follow a chain of eight reads, then write.
- **Starting files:** eight files; each names the next file to read; the last holds a value.
- **Prompt in short:** follow the chain from the first file and write the final value into `answer.txt`.
- **Pass:** `answer.txt` holds the value.
- **Detects:** `malformed-tool-call` or `tool-call-as-text` building up over turns (seen with speculative decoding and prefix caching [V] https://github.com/NVIDIA/dgx-spark-playbooks/issues/89), `empty-response` (reasoning parser [V] https://github.com/eugr/spark-vllm-docker/issues/479), `timeout`.

## Coverage check

| Category | Tasks that can detect it |
|---|---|
| `prose-no-edit` | t01, t02, t05, t06, t08, t09, t10, t12, t16, t19 |
| `tool-call-as-text` | t01, t02, t09, t11, t13, t15, t20 |
| `malformed-tool-call` | t01, t04, t05, t13, t14, t20 |
| `bad-arguments` | t02, t03, t04, t07, t08, t14 |
| `unknown-tool` | t12, t13 |
| `empty-response` | t19, t20 |
| `wrong-result` | most tasks |
| `context-exceeded` | t13, t17, t18, t19 |
| `api-incompatible` | t12, and any task where the server rejects the agent's request format |
| `timeout`, `server-error`, `agent-crash` | any task |

## Open questions

- Whether 3 repeats are enough; see [METHODOLOGY.md](../METHODOLOGY.md#repeats-and-variance).
- Whether the MCP test server should be a small Python program in the repository or a pinned third-party server.
- Whether t19's long text should be generated per run (seeded) or stored.
