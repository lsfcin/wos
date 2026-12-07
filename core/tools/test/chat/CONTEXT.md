# chat
> T1 coverage for the chat tool: what an audio line must keep, what noise must go, and what must
> never reach a versioned file.

Three separate boundaries: illegible audio keeps a marker, repeated bot menus drop, 11-digit numbers redact as CPF only with context. Domain priming vocab is tested in `code/obra/tests/test_hotwords.py`.

<!-- routing:start -->
## Routing

| File | Description |
|------|-------------|
| `test_chat_stitch.py` | T1 chat stitching: an audio line must never lose what was said, a bot menu must never survive, and a secret must never reach a versioned file. Zero-token, no network, no model. |
<!-- routing:end -->
