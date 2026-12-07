# tests
> Free unit tests — pure-logic fixtures/parsers/formatting, no network or cost.
> spec: none

Root holds `conftest.py` and shared kits (`chatkit`, `panelkit`, `streamkit`); subdirs group by behavior (`boundary/`, `store/` for backend; 1:1 mirror of `code/aiwbot/frontend/` surfaces). **Import helpers from kits, never from sibling test files.**

<!-- routing:start -->
## Routing

| Subdirectory | Description |
|--------------|-------------|
| `boundary/` | The AgentBackend boundary: a CLI's output becomes AgentEvents, and a turn's options reach its argv. |
| `interview/` | The agent asking Lucas a question mid-turn: the broker, the transport, and the bubble it draws. |
| `select/` | The picker keyboards: which grid a tap opens, and what one tap costs. |
| `session/` | Which session a message belongs to, and everything the bot remembers about it. |
| `store/` | What a provider already wrote: its session store, its transcript, its model catalogue. |
| `stream/` | The answer arriving live: deltas, repaint rate, and bubbles sealed as they are born. |
| `text/` | Agent markdown becomes Telegram HTML: blocks, inline spans, tables, chunking, button labels. |
| `turn/` | One message in, one answer out: triggers, directives, delivery, and INBOX capture. |
| `voice/` | The audio-in-out pipeline: transcribe in, speak out, and what the chat says while it listens. |

| File | API | Description |
|------|-----|-------------|
| `__init__.py` | — | **facade** — marks tests as a package. |
| `chatkit.py` | `Bubble`, `Chat`, `FakeReplyAnchor`, `FakeMsg`, `Origin` | shared Telegram fakes: a chat recording every write, its bubbles, and origin messages. |
| `conftest.py` | `store` | fixtures shared by the panel tests: an in-memory config and a fake backend. |
| `fixtures/claude_pong.json` | — | One recorded `claude -p --output-format json` answer — the fixture the boundary's parser tests read. |
| `panelkit.py` | `Fake`, `labels`, `texts`, `data`, `capabilities` | shared panel-test kit: a fake backend plus keyboard readers. |
| `streamkit.py` | `deltas`, `result`, `FakeStream`, `Clock`, `send` | shared streaming-test kit: an async-generator fake backend and a clock. |
<!-- routing:end -->
