# Bounded 10-sample error/recent audio archive (no RMS trimming: fixed RMS thresholds clip quiet endings; Silero VAD handles silence)
from __future__ import annotations

import json
import os
import pathlib
import shutil
import time

import refine


def _prune_bucket(samples_dir: pathlib.Path, prefix: str, keep: int) -> None:
    wavs = sorted(samples_dir.glob(f"{prefix}-*.wav"), key=lambda p: p.name)
    if keep <= 0:
        excess = wavs
    elif len(wavs) > keep:
        excess = wavs[:len(wavs) - keep]
    else:
        excess = []
    for old_wav in excess:
        old_wav.unlink(missing_ok=True)
        old_wav.with_suffix(".json").unlink(missing_ok=True)


def count_samples(samples_dir: pathlib.Path | None = None) -> dict[str, int]:
    target = samples_dir or (refine.state_dir() / "samples")
    if not target.is_dir():
        return {"flagged": 0, "recent": 0, "total": 0}
    flagged = len(list(target.glob("flagged-*.wav")))
    recent = len(list(target.glob("recent-*.wav")))
    return {"flagged": flagged, "recent": recent, "total": flagged + recent}


def save_sample(wav_path: pathlib.Path, meta: dict, flagged: bool,
                samples_dir: pathlib.Path | None = None,
                max_flagged: int = 5, max_recent: int = 5) -> pathlib.Path | None:
    """Persist WAV + A/B metadata into bounded flagged/recent FIFO buckets (total <= 10)."""
    if not wav_path.is_file():
        return None
    target = samples_dir or (refine.state_dir() / "samples")
    prefix = "flagged" if flagged else "recent"
    ts_ms = int(time.time() * 1000)
    try:
        target.mkdir(parents=True, exist_ok=True, mode=0o700)
        os.chmod(target, 0o700)
        stem = f"{prefix}-{ts_ms}"
        out_wav = target / f"{stem}.wav"
        while out_wav.exists():
            ts_ms += 1
            stem = f"{prefix}-{ts_ms}"
            out_wav = target / f"{stem}.wav"
        shutil.copy2(wav_path, out_wav)
        os.chmod(out_wav, 0o600)
        payload = {"ts": round(ts_ms / 1000.0, 3), "bucket": prefix, **meta}
        out_json = target / f"{stem}.json"
        out_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                            encoding="utf-8", newline="\n")
        os.chmod(out_json, 0o600)
        _prune_bucket(target, "flagged", max_flagged)
        _prune_bucket(target, "recent", max_recent)
        return out_wav
    except OSError:
        return None
