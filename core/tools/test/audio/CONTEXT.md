# audio
> T1 unit tests for the audio tool (transcription, self-learning, desktop dictation); Whisper, IBus, and systemd are faked.

Never touch the real desktop: monkeypatch `systemctl`, `dconf`, and `gsettings`, and assert refusal paths touch nothing (an unpatched test once rebound Lucas's live shortcut).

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
