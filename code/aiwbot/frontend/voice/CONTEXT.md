# voice
> The audio-in-out pipeline: what the bot hears, and what it says back.
> spec: ../SPECS.md

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `__init__.py` | — | **facade** — facade: the audio-in-out pipeline: what the bot hears, and what it says back. |
| `hotwords.py` | `as_prompt` | explicit editable data (C4): what the STT is primed with before it listens. Kept as data, not inline in stt.py, so it can be tuned without touching wrapper logic. |
| `speech.py` | `to_speech` | an agent's markdown answer -> prose a TTS voice can actually read aloud. |
| `stt.py` | `run`, `transcribe` | aiwbot's binding of the shared STT: workspace vocabulary primed in (C1, C3, C4). |
| `tts.py` | `encode_ogg`, `synthesize` | TTS wrapper: Kokoro-82M pf_dora voice, lazy-loaded; local OGG/Opus encode (C5, C6). |
<!-- routing:end -->
