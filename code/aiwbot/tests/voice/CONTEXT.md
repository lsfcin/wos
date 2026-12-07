# voice
> The audio-in-out pipeline: transcribe in, speak out, and what the chat says while it listens.
> spec: none

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `__init__.py` | — | **facade** — marks tests/voice as a package. |
| `test_f6_voice_feedback.py` | — | a voice note says something back before it has been transcribed (Lucas, 2026-07-28: "demora para aparecer qualquer feedback"). The download plus whisper take seconds, and silence for that long reads as being ignored. |
| `test_hotwords.py` | — | free unit test: hotwords is explicit editable data (C4), not inline in stt.py. |
| `test_reply_voice.py` | `FakeMsg`, `FailingMsg`, `reply_voice`, `reply_voice` | free unit test: reply.send_voice (C5), mirrors safe_reply's Telegram-error tolerance so a rejected voice send degrades to None rather than raising. |
| `test_speech.py` | — | free unit test: markdown answer -> prose a TTS voice can read (F3b). |
| `test_stt.py` | `FakeSegment`, `FakeModel`, `transcribe` | free unit test: STT wrapper (C1 transcription, C3 fail-safe, C6 no live calls). |
| `test_tts.py` | — | free unit test: TTS wrapper (C5 voice reply) + local OGG/Opus encode (C6, no live calls). |
| `test_voice_echo_and_picker.py` | — | Lucas's 2026-07-27 live test: STT conditioning prompt shape, the transcript echo, and a picker that stops reshuffling itself under his thumb. |
<!-- routing:end -->
