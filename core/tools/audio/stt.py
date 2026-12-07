# stt.py — speech-to-text boundary: faster-whisper large-v3-turbo, lazy-loaded; fails safe to "".
#
# Priming is the CALLER's data — a domain passes its own carrier prose to `run`, because the
# prompt is what buys both vocabulary and punctuation, and no two domains share one.
from __future__ import annotations
import ctypes
import inspect
import json
import os
import pathlib
import socket
import sys

_MODEL_NAME = "large-v3-turbo"
_DEFAULT_VAD = {"min_silence_duration_ms": 2000, "speech_pad_ms": 400}
_CUDA_LIBS = (
    "nvidia/cu13/lib/libcublas.so.13", "nvidia/cu13/lib/libcublasLt.so.13",
    "nvidia/cudnn/lib/libcudnn.so.9", "nvidia/cudnn/lib/libcudnn_ops.so.9",
    "nvidia/cudnn/lib/libcudnn_cnn.so.9", "nvidia/cudnn/lib/libcudnn_graph.so.9",
    "nvidia/cudnn/lib/libcudnn_heuristic.so.9",
)
# Whisper hallucinates on near-silent audio, and no decoding setting stops it: on one of Lucas's
# empty voice notes the plain prompt emitted "... ... ...", the jargon-primed one invented
# "e-mail e-mail e-mail", and enabling VAD only shortened that to "e-mail.com". What DOES
# separate them is the model's own confidence. Measured across all 15 of his voice notes, every
# real transcript scored between -0.153 and -0.482 while that garbage scored -1.489, so the
# threshold sits between with room on both sides. (`no_speech_prob` was 0.000 for every file,
# real or not — VAD strips the silence it would have keyed on, so it is not a usable signal.)
_MIN_LOGPROB = -0.9
_cached_model = None


class _Segment:
    """Minimal segment shape matching faster-whisper's segment metrics."""

    def __init__(self, text: str, avg_logprob: float, no_speech_prob: float = 0.0,
                 compression_ratio: float = 1.0) -> None:
        self.text = text
        self.avg_logprob = avg_logprob
        self.no_speech_prob = no_speech_prob
        self.compression_ratio = compression_ratio


def default_socket_path() -> pathlib.Path:
    """Unix socket path shared by sttd, dictate, and aiwbot."""
    override = os.environ.get("WOS_STT_SOCKET")
    if override:
        return pathlib.Path(override)
    runtime = os.environ.get("XDG_RUNTIME_DIR") or f"/tmp/wos-stt-{os.getuid()}"
    return pathlib.Path(runtime) / "wos-stt.sock"


def _rpc(sock_path: pathlib.Path, payload: dict, timeout: float = 30.0) -> dict:
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
        conn.settimeout(timeout)
        conn.connect(str(sock_path))
        conn.sendall((json.dumps(payload, ensure_ascii=False) + "\n").encode("utf-8"))
        chunks: list[bytes] = []
        while True:
            data = conn.recv(65536)
            if not data:
                break
            chunks.append(data)
            if b"\n" in data:
                break
    raw = b"".join(chunks).decode("utf-8").strip()
    return json.loads(raw) if raw else {"ok": False, "error": "empty reply"}


def daemon_alive(sock_path: pathlib.Path | None = None, timeout: float = 0.3) -> bool:
    """Return True if the shared sttd daemon answers ping on the Unix socket."""
    path = sock_path or default_socket_path()
    if not path.exists():
        return False
    try:
        return bool(_rpc(path, {"op": "ping"}, timeout=timeout).get("ok"))
    except (OSError, ValueError):
        return False


class DaemonWhisper:
    """Drop-in WhisperModel proxy talking to sttd over Unix domain socket."""

    def __init__(self, sock_path: pathlib.Path, timeout: float = 60.0) -> None:
        self.sock_path = pathlib.Path(sock_path)
        self.timeout = timeout

    def transcribe(self, path: str, language: str = "pt", initial_prompt: str | None = None,
                   vad_filter: bool = True, hotwords: str | None = None,
                   condition_on_previous_text: bool = True, vad_parameters: dict | None = None):
        resp = _rpc(self.sock_path, {
            "op": "transcribe",
            "path": str(path),
            "lang": language,
            "prompt": initial_prompt or "",
            "vad_filter": bool(vad_filter),
            "hotwords": hotwords or "",
            "condition_on_previous_text": bool(condition_on_previous_text),
            "vad_parameters": vad_parameters or dict(_DEFAULT_VAD),
        }, timeout=self.timeout)
        if not resp.get("ok"):
            raise RuntimeError(resp.get("error", "sttd transcribe failed"))
        segs = [
            _Segment(
                s["text"],
                float(s["avg_logprob"]),
                float(s.get("no_speech_prob", 0.0)),
                float(s.get("compression_ratio", 1.0)),
            )
            for s in resp.get("segments", [])
        ]
        return iter(segs), None


def load_cuda_whisper(root: pathlib.Path) -> tuple[object, str]:
    """Load faster-whisper on CUDA int8_float16 (preloading venv cu13/cudnn9), else CPU int8."""
    models_hf = root / "models" / "hf"
    if models_hf.is_dir():
        os.environ.setdefault("HF_HOME", str(models_hf))
    site = root / ".venv" / "lib" / f"python{sys.version_info.major}.{sys.version_info.minor}" / "site-packages"
    for rel in _CUDA_LIBS:
        lib = site / rel
        if lib.is_file():
            try:
                ctypes.CDLL(str(lib), mode=ctypes.RTLD_GLOBAL)
            except OSError:
                pass
    from faster_whisper import WhisperModel
    local_only = (models_hf / "hub").is_dir()
    try:
        return WhisperModel(_MODEL_NAME, device="cuda", compute_type="int8_float16", local_files_only=local_only), "cuda:int8_float16"
    except Exception:
        return WhisperModel(_MODEL_NAME, device="cpu", compute_type="int8", local_files_only=local_only), "cpu:int8"


def model():
    """Return a DaemonWhisper client when sttd is alive, else lazy-load local WhisperModel.
    faster_whisper is imported *inside* here, never at module top, so tests import without it."""
    global _cached_model
    sock = default_socket_path()
    if os.environ.get("WOS_STT_LOCAL") != "1" and daemon_alive(sock):
        return DaemonWhisper(sock)
    if _cached_model is None:
        from faster_whisper import WhisperModel
        _cached_model = WhisperModel(_MODEL_NAME, device="cpu", compute_type="int8")
    return _cached_model


def confident(segments: list) -> bool:
    """Did the model believe what it just wrote? Length-weighted mean avg_logprob."""
    if not segments:
        return False
    total = 0.0
    weights = 0
    for s in segments:
        w = max(1, len(str(getattr(s, "text", "")).strip()))
        total += float(s.avg_logprob) * w
        weights += w
    return (total / weights) >= _MIN_LOGPROB


def filter_segments(segments: list) -> tuple[list, list[dict]]:
    """Drop individual hallucinated/compressed segments before joining."""
    kept: list = []
    dropped: list[dict] = []
    for seg in segments:
        avg_lp = float(getattr(seg, "avg_logprob", 0.0))
        no_sp = float(getattr(seg, "no_speech_prob", 0.0))
        comp = float(getattr(seg, "compression_ratio", 1.0))
        reason = ""
        if comp > 2.4:
            reason = "compression_ratio"
        elif avg_lp < -1.2:
            reason = "low_logprob"
        if reason:
            dropped.append({
                "text": str(getattr(seg, "text", ""))[:80],
                "reason": reason,
                "avg_logprob": round(avg_lp, 3),
                "no_speech_prob": round(no_sp, 3),
                "compression_ratio": round(comp, 3),
            })
        else:
            kept.append(seg)
    return kept, dropped


def serialize_segment(seg) -> dict:
    """Serialize a faster-whisper segment with confidence and hallucination metrics."""
    return {
        "text": seg.text,
        "avg_logprob": float(getattr(seg, "avg_logprob", 0.0)),
        "no_speech_prob": float(getattr(seg, "no_speech_prob", 0.0)),
        "compression_ratio": float(getattr(seg, "compression_ratio", 1.0)),
    }


def transcribe_kwargs(fn, lang: str = "pt", prompt: str | None = None, vad_filter: bool = True,
                      hotwords: str | None = None, condition_on_previous_text: bool = True,
                      vad_parameters: dict | None = None) -> dict:
    """Build Whisper.transcribe kwargs compatible with both faster-whisper and minimal test fakes."""
    kw: dict = {"language": lang, "initial_prompt": prompt or None, "vad_filter": bool(vad_filter)}
    try:
        params = inspect.signature(fn).parameters
        has_varkw = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values())
    except (ValueError, TypeError):
        params, has_varkw = {}, False
    if has_varkw or "condition_on_previous_text" in params:
        kw["condition_on_previous_text"] = bool(condition_on_previous_text)
    if (has_varkw or "hotwords" in params) and hotwords:
        kw["hotwords"] = str(hotwords)
    if (has_varkw or "vad_parameters" in params) and vad_filter:
        kw["vad_parameters"] = vad_parameters or dict(_DEFAULT_VAD)
    return kw


# Never pass `hotwords` alongside `initial_prompt` on large-v3-turbo: faster-whisper
# concatenates hotwords_tokens + previous_tokens[-223:] inside <|startofprev|>, overflowing
# 223 tokens, injecting a bare word list, dropping avg_logprob by -0.25..-1.34, and inducing loops.
def run_detailed(path: pathlib.Path, whisper, hotwords: str, lang: str = "pt",
                 decoder_hotwords: str | None = None) -> dict:
    """Transcribe one file, filter bad segments individually, and report dropped metrics."""
    try:
        kw = transcribe_kwargs(whisper.transcribe, lang=lang, prompt=hotwords,
                               vad_filter=True, hotwords=decoder_hotwords)
        segments, _info = whisper.transcribe(str(path), **kw)
        listed = list(segments)
        kept, dropped = filter_segments(listed)
        if not kept or not confident(kept):
            joined = "".join(seg.text for seg in (kept or listed)).strip()
            if joined:
                print(f"stt.run rejected a low-confidence transcript: {joined[:80]!r}")
            return {"text": "", "rejected_text": joined, "dropped": dropped, "low_confidence": True}
        return {"text": "".join(seg.text for seg in kept).strip(), "rejected_text": "",
                "dropped": dropped, "low_confidence": False}
    except Exception as e:
        print(f"stt.run failed: {e}")
        return {"text": "", "rejected_text": "", "dropped": [], "low_confidence": False}


def run(path: pathlib.Path, whisper, hotwords: str, lang: str = "pt",
        decoder_hotwords: str | None = None) -> str:
    """Transcribe one file with an injectable model — the test boundary. Fail-safe to ""."""
    return run_detailed(path, whisper, hotwords, lang=lang, decoder_hotwords=decoder_hotwords)["text"]
