# session
> What a session costs and what fills it, read from the local transcripts. No network, no model.

Default: Claude logs (`usage`/`context` accept `--provider codex --session <id>`). Recorded input includes cache; cumulative usage ≠ current context; native prices are API-equivalent.

**Attribution invariants:**
1. **Per-turn chars/token ratio is measured, not `/4`**: well under ~3.5 means unlogged tokens entered.
2. **Blocking gates are failed `tool_result`s**, not attachments.
3. **Worker transcripts mark every record `isSidechain: true`**: `session_log.walk` and `session_turns.responses` parameterize this so workers aren't emptied.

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
