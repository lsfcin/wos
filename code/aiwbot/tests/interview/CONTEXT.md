# interview
> The agent asking Lucas a question mid-turn: the broker, the transport, and the bubble it draws.
> spec: none

<!-- routing:start -->
## Routing

| File | Description |
|------|-------------|
| `__init__.py` | **facade** — marks tests/interview as a package. |
| `test_f4_ask.py` | F4 Stage 4: the broker (one asyncio.Future per question, tap/reply UX, text return). |
| `test_f4_ask_wiring.py` | F4 Stage 4: the transport and the CLI wiring around the broker. |
| `test_f6_interview_shape.py` | what the chat looks like when the agent interviews Lucas mid-turn |
| `test_f7_opencode_ask.py` | opencode parity: the ask transport and the retry vocabulary. |
| `test_f8_ask_answer_shape.py` | what an interview looks like in the chat, read on a phone. |
<!-- routing:end -->
