# audio
> T1 unit tests for the audio tool: transcription, self-learning and desktop dictation. Whisper, IBus and systemd are faked.

A test here never reaches the real desktop: anything that would run `systemctl`, `dconf` or `gsettings` is monkeypatched, and a refusal path asserts it touched nothing — on 2026-11-30 one unpatched check rebound Lucas's live dictation shortcut.

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `test_audio_dictate.py` | — | T1 desktop dictation: a dictation is never lost, and the install is idempotent and refuses where it cannot run |
| `test_audio_learn.py` | — | T1 audio self-learning: temporal correlation, conservative promotion, manual priority |
| `test_audio_stt.py` | `transcribe` | T1 audio STT: sttd Unix socket protocol, idle unload, client fallback, and refine |
| `test_b20261128_ibus_deadlock.py` | — | Regression test for b20261128-ibus-deadlock: async engine switch and safe WosDictateEngine fields |
| `test_b20261128_sttd_memory_retention.py` | — | Regression test for b20261128-sttd-memory-retention: sttd kills worker subprocess on idle/unload |
<!-- routing:end -->
