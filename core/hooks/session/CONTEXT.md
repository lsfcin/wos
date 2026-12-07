# session
> Session lifecycle: start, prune, precompact wipe, and the SessionStart reminders.

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `close-report.py` | `main` | Stop — hand Lucas the close report that roundup armed, on the one channel the model never reads. |
| `context-meter.py` | `state_file`, `announced`, `mark`, `compacted_state_file`, `announced_compaction` | UserPromptSubmit — say what the next turn costs, once per threshold crossed. |
| `downloads.py` | `folders`, `recent`, `report`, `main` | UserPromptSubmit — when the prompt says "baixei", name the files that just landed. |
| `mirror-heal.py` | `heal_skills`, `report_permissions`, `main` | SessionStart — regenerate the generated content that a `git pull` cannot bring with it, and report the generated content that must NOT regenerate itself. |
| `notify.py` | `last_sent`, `mark`, `muted`, `line`, `tell` | Notification, PreCompact — tell Lucas out of band when the session stopped needing a keyboard and started needing him. |
| `precompact-wipe.py` | `main` | PreCompact — wipe this session's CONTEXT.md and interface markers so both chains re-read after compaction. |
| `reminders.py` | `read_body`, `count_entries`, `inbox`, `compass`, `roadmap` | SessionStart — emit soft reminders in one voice (inbox, compass, publish, memory, outbox). |
| `session-prune.py` | `stale`, `leftovers`, `sweep`, `main` | SessionStart — delete session marker stores older than 2 days, and temp folders a dead run left behind. See code/ROADMAP-verify.md W1. |
| `start-session.sh` | — | Neutral session-start entrypoint |
| `statusline.py` | `remembered`, `remember`, `bar`, `line`, `main` | the context window as a line that is always on screen, and the trend across it. |
| `transcript.py` | `find`, `last_context`, `context_limit`, `is_compacted` | The session's own transcript, read cheaply: where it is, and what the last turn carried. |
| `turn.py` | `main` | UserPromptSubmit: stamp each of Lucas's prompts, so a write plan knows whether he answered it |
<!-- routing:end -->
