# chat
> Turn WhatsApp exports into navigable text with voice transcripts and redaction.

In `wazip --prompt-file`, put jargon in natural sentences. Bare word lists suppress punctuation.
Keep media in the archive by default. Emit a marker for unreadable audio via `core/tools/audio/stt.py` (local `large-v3-turbo`). Tests live in `core/tools/test/chat/`.

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `chat_stitch.py` | `transcript_for`, `fold`, `is_noise`, `stitch`, `span` | a chat export becomes one readable conversation: every "audio attached" line gains what was actually said underneath, bot menus that repeat verbatim go, and secrets are redacted. |
| `chat_transcribe.py` | `duration`, `audios`, `transcript_of`, `eta`, `run` | batch speech-to-text over an extracted chat export; one .txt transcript beside each audio. Resumable: an audio whose transcript already exists is skipped, so a killed run loses nothing. |
| `wazip` | — | a WhatsApp export becomes navigable text: audios transcribed inline, bot menus dropped, secrets redacted. |
<!-- routing:end -->
