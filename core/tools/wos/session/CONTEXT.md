# session
> What a session costs and what fills it, read from the local transcripts. No network, no model.

These tools replay local transcripts through [`session_log.py`](session_log.py). Claude logs are the default; `usage` and `context` accept `--provider codex --session <id>` for native logs. Recorded input includes cache; cumulative usage is not current context. Native prices are Standard API-equivalent, not subscription bills.

Quote neither report from memory — re-run the command. The cost work's lesson was four false claims from a stale read.

## Three rules that make the attribution honest

1. **Per-turn context is exact; what *entered* is only known in characters.** The chars-per-token ratio is measured per turn, not assumed as a global `/4`. `context` prints the measured ratio and what it implies: well under ~3.5 means tokens enter that the transcript doesn't log, spread across the reported rows in proportion — read the shares as shares of logged material.
2. **A blocking gate is a failed `tool_result`, not an attachment** — scanning only attachments undercounts by two orders of magnitude. Guarded by `test_a_blocking_gate_is_counted_from_the_failed_tool_result`.
3. **A worker's own transcript marks EVERY record `isSidechain: true`**, so the skip that is right for a parent empties the worker. Both `session_log.walk` and `session_turns.responses` take it as a parameter for that reason; it cost the subagent report its whole population once.

For Claude, `context` separates instruction files measured on disk from the residual. Both readers use `session_turns.events`.

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `context` | — | what fills the context window: what is already in it at turn 1, what the CONTEXT.md chain costs, what grows it turn over turn, and what a subagent starts with. Reads the local transcripts; no network, no model. |
| `reads` | — | which files a session reads, how often, and how much each re-read cost. Reads the local transcripts; no network. `--span` reads the matrix instead, which is recorded at the read and therefore answers for every harness and across sessions. |
| `session_commands.py` | `shape`, `commands` | what the agent actually RAN in bash, by shape rather than by tool. |
| `session_cost.py` | `rate_key`, `priced`, `turn_components`, `turn_cost` | the price of a turn. The one place rates live. |
| `session_log.py` | `project_name`, `label`, `att_chars`, `blocks`, `output_chars` | replay local transcripts and attribute each turn's context growth. |
| `session_reads.py` | `kind_of`, `file_reads`, `weights` | which files a session read, how often, and what each read served. |
| `session_trace.py` | `spawns`, `clock`, `loudest`, `main_cost` | what a session DID: who it spawned, where its clock went, what came back loudest. |
| `session_turns.py` | `trusted_model`, `paths_for`, `events`, `responses`, `turns` | what counts as ONE assistant turn, and how much of it lands in the thread. |
| `trace` | — | what a session did rather than what it cost: every subagent it spawned and what that one spent, the clock split into working and waiting, and which tools returned the most bytes. Reads the local transcripts; no network, no model. |
| `usage` | — | where session spend goes: by model, by context size, by billed component, and what one more turn costs. Reads the local transcripts; no network, no model. |
<!-- routing:end -->
