# audio
> Speech to text. Backend leaf: `faster-whisper large-v3-turbo`, local, no network.

The wrapper is domain-free on purpose: `run` takes the conditioning prompt as an argument, so the vocabulary lives with whoever owns it — aiwbot primes for workspace jargon, `code/obra` primes for construction and cartório terms. A bare word list ANYWHERE in that prompt suppresses punctuation; write it as writing someone could have said.

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `config.json` | — | Default shortcuts, idle timeout, and safety recording limits for desktop STT dictation. |
| `config.py` | `default_config_path`, `local_config_path`, `load_config` | Default and local configuration for desktop STT dictation: shortcuts, timeouts, polish |
| `dictate` | — | Usage: core/run tools/audio/dictate <toggle|repeat|status|config|install|uninstall|learn|audit|vocab|test-inject> |
| `ibus_engine.py` | `WosDictateEngine`, `IBusInjector`, `main`, `do_enable`, `do_disable` | Persistent IBus engine helper for injecting dictated UTF-8 text on Wayland |
| `ibus_inject.py` | `default_socket_path`, `notify`, `split_chunks`, `ibus_alive`, `set_state` | Inject dictated UTF-8 text via IBus daemon with wl-copy clipboard fallback |
| `install.py` | `unit_dir`, `missing`, `render_units`, `bindings`, `normalize_shortcut` | Install and remove desktop dictation on a GNOME + systemd desktop: user units and keyboard shortcuts |
| `learn.py` | `collect_user_messages`, `diff_token_pairs`, `run`, `format_audit` | Passive STT self-learning: span-aligned mining, 4C two-stage promotion, and audit |
| `refine.py` | `state_dir`, `load_aiwbot_carrier`, `load_vocab`, `build_prompt`, `apply_replacements` | Deterministic STT vocabulary correction, context disambiguation, hallucination filter, and log |
| `samples.py` | `count_samples`, `save_sample` | Bounded 10-sample error/recent audio archive (no RMS trimming: fixed RMS thresholds clip quiet endings; Silero VAD handles silence) |
| `stt.py` | `default_socket_path`, `daemon_alive`, `DaemonWhisper`, `load_cuda_whisper`, `model` | speech-to-text boundary: faster-whisper large-v3-turbo, lazy-loaded; fails safe to "". |
| `sttd` | — | local STT daemon |
| `tray.py` | `write_svg_icons`, `DictateTray`, `start_tray`, `set_state`, `close` | Vector-SVG StatusNotifierItem top-bar indicator for WOS desktop dictation |
| `vocab.json` | — | Editable manual STT vocabulary replacements and punctuated desktop carrier sentences. |
<!-- routing:end -->
