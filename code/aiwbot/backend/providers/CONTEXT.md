# providers
> One class per coding-agent CLI, plus the records that CLI keeps: its parser, its store, its catalogue.
> spec: none

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `__init__.py` | — | **facade** — facade: the concrete backends. Registered in backend/__init__.py, not here. |
| `catalog.py` | `metadata`, `efforts`, `context_window`, `model_ids`, `groups` | opencode's model catalogue: configured ids + per-model effort/context metadata. |
| `claude.py` | `ClaudeBackend`, `build_args`, `capabilities`, `efforts`, `last_response` | ClaudeBackend: normalizes `claude -p --output-format json` (single result object). |
| `claudeparse.py` | `parse_events`, `StreamParser`, `feed`, `finish` | claude's output → AgentEvents, both shapes: one result object, and stream-json. |
| `ocstore.py` | `session_rows`, `recent_models`, `model_of`, `context_used`, `last_model` | read-only reads of opencode's sqlite store: session rows + last assistant answer. |
| `opencode.py` | `parse_events`, `LineStream`, `OpencodeBackend`, `feed`, `finish` | OpencodeBackend: normalizes `opencode run --format json` (JSONL stream). |
| `transcript.py` | `tail_lines`, `latest_ai_title`, `last_response_text`, `last_context_used`, `last_model` | read a claude .jsonl transcript from the tail for title/preview/context %. |
<!-- routing:end -->
