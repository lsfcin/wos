# frontend
> Telegram frontend on the AgentBackend boundary — /new + reply-to-continue + INBOX capture.
> spec: SPECS.md

Root holds shared primitives (`bot`, `config`, `reply`, `phrases`, `inbox`); each subdir is one surface (`stream/` = live bubbles, `text/` = markdown→HTML, `turn/` = sole backend caller). Every subdir carries its own `CONTEXT.md` and `> spec: ../SPECS.md` (don't use `spec: none`). Tests mirror 1:1 in `code/aiwbot/tests/`.

<!-- routing:start -->
## Routing

| Subdirectory | Description |
|--------------|-------------|
| `interview/` | The agent asking Lucas a question mid-turn: the broker, its transport, and the bubble it draws. |
| `select/` | The picker keyboards: what a scope may be offered, drawn as rows of buttons. |
| `session/` | Which session a message belongs to, and everything the bot remembers about it. |
| `stream/` | The answer arriving live: which bubbles are open, when they may move, and how they land. |
| `text/` | Agent markdown becomes Telegram HTML: blocks, inline spans, tables, and chunks that never break a tag. |
| `turn/` | One message in, one answer out: read the intent, run the backend, put the answer on screen. |
| `voice/` | The audio-in-out pipeline: what the bot hears, and what it says back. |

| File | API | Description |
|------|-----|-------------|
| `__init__.py` | — | **facade** — facade: Telegram frontend on the AgentBackend boundary. Import frontend only through here. |
| `SPECS.md` | — | SPEC: frontend — audio-in-out voice pipeline |
| `bot.py` | `main` | PTB wiring: allowlist, /new + reply-to-continue dispatch, plain text/media -> INBOX. |
| `config.py` | `config_dir`, `load_config`, `save_config`, `bot_token`, `allowed_chat_id` | aiwbot's own Telegram config dir (separate token/storage from the old workspace bot). |
| `inbox.py` | `CaptureLost`, `append_entry`, `build_entry`, `save_media` | capture plain text/media into brain/INBOX.md ($0, no backend call). |
| `phrases.py` | `pick`, `pin` | phrase banks (natural-language variants, picked at random per message) + help text. |
| `reply.py` | `safe_reply`, `send_typing`, `edit_text`, `send_voice`, `drop` | Telegram send primitives: safe reply, chunking, edit-in-place delivery. |
<!-- routing:end -->
