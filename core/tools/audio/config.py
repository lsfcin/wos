# Default and local configuration for desktop STT dictation: shortcuts, timeouts, polish
from __future__ import annotations

import json
import pathlib
import sys

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import refine  # noqa: E402

_DEFAULT_CFG = _HERE / "config.json"


def default_config_path() -> pathlib.Path:
    return _DEFAULT_CFG


def local_config_path() -> pathlib.Path:
    return refine.state_dir() / "config.json"


def _read_json(path: pathlib.Path | None) -> dict:
    if path is None or not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _accels(raw, fallback: str) -> list[str]:
    accels = [str(s).strip() for s in raw if str(s).strip()] if isinstance(raw, list) else []
    return accels or [fallback]


def load_config(default_path: pathlib.Path | None = None,
                local_path: pathlib.Path | None = None) -> dict:
    """Load versioned defaults merged with optional local overrides."""
    base = _read_json(default_path or default_config_path())
    override = _read_json(local_path or local_config_path())
    merged = {**base, **override}
    return {
        "shortcuts": _accels(merged.get("shortcuts"), "<Alt>v"),
        "repeat_shortcuts": _accels(merged.get("repeat_shortcuts"), "<Alt><Shift>v"),
        "idle_seconds": max(10, int(merged.get("idle_seconds", 300))),
        "max_record_seconds": max(10, int(merged.get("max_record_seconds", 300))),
        "chunk_chars": max(0, int(merged.get("chunk_chars", 24))),
        "chunk_delay_ms": max(0, int(merged.get("chunk_delay_ms", 18))),
        "polish": bool(merged.get("polish", False)),
        "no_ibus": bool(merged.get("no_ibus", False)),
    }
