# interview
> The agent asking Lucas a question mid-turn: the broker, its transport, and the bubble it draws.
> spec: ../SPECS.md

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `__init__.py` | — | **facade** — facade: the agent asking Lucas a question mid-turn: the broker, its transport, and the bubble it draws. |
| `ask.py` | `new_token`, `register`, `unregister`, `question_of`, `answer` | the bot side of ask_user: hold a running turn open on a question until Lucas answers. |
| `askserver.py` | `url`, `port`, `handle_rpc`, `start` | the daemon's own MCP server: one HTTP endpoint per live turn, JSON-RPC by hand. |
| `askshape.py` | `markup`, `bubble_text`, `answer_note`, `close` | what a question LOOKS like in the chat: its bubble, its keys, and how it closes. |
<!-- routing:end -->
