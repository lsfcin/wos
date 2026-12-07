# session
> Which session a message belongs to, and everything the bot remembers about it.
> spec: ../SPECS.md

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `__init__.py` | — | **facade** — facade: which session a message belongs to. Import session only through here. |
| `anchor.py` | `Anchors`, `note_session`, `add` | map each answer bubble to its session, so any of them can be replied to (AD-23). |
| `msgmap.py` | `remember_reply`, `session_for_reply`, `remember_pending_new`, `pending_new`, `remember_ask` | bounded message_id -> value maps: which session, which scope, which panel state. |
| `registry.py` | `remember`, `adopt`, `defaults`, `setting_for`, `set_setting` | bot-owned per-session state in config.json: knobs, titles, message maps. Side-state only: the provider stores stay the source of truth for what sessions exist (AD-6). |
| `resume.py` | `cmd_resume`, `handle_callback` | /resume picker (Claude-Code-style): list recent sessions, tap to re-anchor + continue. |
| `sessions.py` | `recent`, `count`, `last_response` | cross-backend session listing: the /resume picker aggregates each backend's own store so it sees VSCode sessions too, not just ours. Bot-owned state lives in registry.py. |
<!-- routing:end -->
