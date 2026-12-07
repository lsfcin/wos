# turn
> One message in, one answer out: read the intent, run the backend, put the answer on screen.
> spec: ../SPECS.md

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `__init__.py` | — | **facade** — facade: one message in, one answer out: read the intent, run the backend, put the answer on screen. |
| `directives.py` | `resolve` | read leading harness/model words off a bot-prefixed message, no inference. |
| `dispatch.py` | `TurnResult`, `DispatchError`, `join_texts`, `events_to_result`, `turn` | one call site that drains any AgentBackend.send() into a single reply. |
| `helpers.py` | `friendly_error`, `transient`, `parse_new_arg`, `apply_directives`, `turn_options` | turn plumbing: friendly errors, /new arg parsing, sticky options, persistence. Extracted out of bot.py (size gate) — pure helpers with no test-visible monkeypatch boundary. |
| `runner.py` | `guarded`, `run_and_deliver`, `start_new`, `handle_reply_continue` | run one turn and put its answer on screen: dispatch, deliver, anchor, speak. |
| `startword.py` | `normalize`, `strip_prefix` | does a message open with the "bot" session-start word, and what follows it. |
<!-- routing:end -->
