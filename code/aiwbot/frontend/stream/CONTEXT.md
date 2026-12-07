# stream
> The answer arriving live: which bubbles are open, when they may move, and how they land.
> spec: ../SPECS.md

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `__init__.py` | — | **facade** — facade: the answer arriving live: which bubbles are open, when they may move, and how they land. |
| `answer.py` | `quote`, `decorate`, `room`, `bare_frames`, `frames` | the shape of one answer message: the agent's text, then the footer that names it. |
| `bubbles.py` | `Bubbles`, `write`, `open`, `cut`, `discard` | the messages one answer writes into: which are live, which are sealed, and what each holds. |
| `cadence.py` | `Cadence`, `due`, `spaced`, `typing_due`, `mark_paint` | when a streamed answer is allowed to move: repaint rate, typing, bubble spacing. |
| `landing.py` | `land`, `stamp` | turn the live bubbles into the finished answer: the footer, the keyboard, and the |
| `painter.py` | `Painter`, `sent`, `answers`, `note_session`, `frames` | keep the chat showing the answer as it arrives, throttled. One object per turn. |
<!-- routing:end -->
