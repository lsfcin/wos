# chat
> Exported conversation to navigable text — voice notes transcribed inline, bot noise dropped,
> secrets redacted. Provider leaf: `wazip` (WhatsApp).

```bash
core/run tools/chat/wazip <export.zip>... --out <dir> [--prompt-file <carrier.txt>] [--keep-media <dir>]
```

- **Priming trap:** `--prompt-file` must embed domain jargon inside natural sentences (e.g. `code/obra/hotwords_obra.py`); a bare word list suppresses punctuation.
- Engine: `core/tools/audio/stt.py` (local `large-v3-turbo`). Illegible audio emits an explicit marker, never silence. Media stays in the zip (not git) by default.

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `chat_stitch.py` | `transcript_for`, `fold`, `is_noise`, `stitch`, `span` | a chat export becomes one readable conversation: every "audio attached" line gains what was actually said underneath, bot menus that repeat verbatim go, and secrets are redacted. |
| `chat_transcribe.py` | `duration`, `audios`, `transcript_of`, `eta`, `run` | batch speech-to-text over an extracted chat export; one .txt transcript beside each audio. Resumable: an audio whose transcript already exists is skipped, so a killed run loses nothing. |
| `wazip` | — | a WhatsApp export becomes navigable text: audios transcribed inline, bot menus dropped, secrets redacted. |
<!-- routing:end -->
