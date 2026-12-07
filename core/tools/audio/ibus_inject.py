# Inject dictated UTF-8 text via IBus daemon with wl-copy clipboard fallback
from __future__ import annotations

import json
import os
import pathlib
import re
import shutil
import socket
import subprocess
import unicodedata


def default_socket_path() -> pathlib.Path:
    override = os.environ.get("WOS_IBUS_SOCKET")
    if override:
        return pathlib.Path(override)
    runtime = os.environ.get("XDG_RUNTIME_DIR") or f"/tmp/wos-stt-{os.getuid()}"
    return pathlib.Path(runtime) / "wos-ibus.sock"


def notify(title: str, body: str = "", timeout_ms: int = 1800) -> None:
    """Best-effort desktop notification via notify-send."""
    if not shutil.which("notify-send"):
        return
    cmd = ["notify-send", "-a", "WOS Ditado", "-t", str(timeout_ms), title]
    if body:
        cmd.append(body)
    subprocess.run(cmd, check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _split_long_token(token: str, max_chars: int) -> list[str]:
    out: list[str] = []
    buf: list[str] = []
    for ch in token:
        if len(buf) >= max_chars and not unicodedata.combining(ch):
            out.append("".join(buf))
            buf = [ch]
        else:
            buf.append(ch)
    if buf:
        out.append("".join(buf))
    return out


def split_chunks(text: str, max_chars: int) -> list[str]:
    """Split text on word+space boundaries up to max_chars without cutting combining marks."""
    if not text or max_chars <= 0 or len(text) <= max_chars:
        return [text] if text else []
    chunks: list[str] = []
    cur = ""
    for tok in re.findall(r"\S+\s*|\s+", text):
        if len(tok) > max_chars:
            if cur:
                chunks.append(cur)
                cur = ""
            chunks.extend(_split_long_token(tok, max_chars))
        elif len(cur) + len(tok) <= max_chars:
            cur += tok
        else:
            if cur:
                chunks.append(cur)
            cur = tok
    if cur:
        chunks.append(cur)
    return chunks


def _rpc(sock_path: pathlib.Path, payload: dict, timeout: float = 2.0) -> dict:
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
        conn.settimeout(timeout)
        conn.connect(str(sock_path))
        conn.sendall((json.dumps(payload, ensure_ascii=False) + "\n").encode("utf-8"))
        data = conn.recv(65536).decode("utf-8").strip()
        return json.loads(data) if data else {"ok": False, "error": "empty reply"}


def ibus_alive(sock_path: pathlib.Path | None = None) -> bool:
    path = sock_path or default_socket_path()
    if not path.exists():
        return False
    try:
        return bool(_rpc(path, {"op": "ping"}, timeout=0.3).get("ok"))
    except (OSError, ValueError):
        return False


def set_state(state: str, sock_path: pathlib.Path | None = None) -> bool:
    """Update top-bar tray indicator state (idle|recording|transcribing)."""
    path = sock_path or default_socket_path()
    if not path.exists():
        return False
    try:
        return bool(_rpc(path, {"op": "state", "state": state}, timeout=0.3).get("ok"))
    except (OSError, ValueError):
        return False


def inject(text: str, use_ibus: bool = True, sock_path: pathlib.Path | None = None,
           chunk_chars: int = 0, chunk_delay_ms: int = 0) -> str:
    """Inject text at cursor via IBus, falling back to wl-copy + notification."""
    if not text:
        return "empty"
    path = sock_path or default_socket_path()
    if use_ibus and path.exists():
        est = (len(text) / max(1, chunk_chars)) * (chunk_delay_ms / 1000.0) if (chunk_chars > 0 and chunk_delay_ms > 0) else 0.0
        try:
            resp = _rpc(path, {
                "op": "inject", "text": text,
                "chunk_chars": int(chunk_chars), "chunk_delay_ms": int(chunk_delay_ms),
            }, timeout=max(2.5, est + 3.0))
            if resp.get("ok"):
                return "ibus"
        except (OSError, ValueError):
            pass
    if shutil.which("wl-copy"):
        subprocess.run(["wl-copy"], input=text, text=True, encoding="utf-8", check=False)
        preview = text[:90] + ("..." if len(text) > 90 else "")
        notify("Ditado copiado — cole com Ctrl+V", preview, timeout_ms=2500)
        return "clipboard"
    notify("Ditado concluído (sem injetor)", text[:90], timeout_ms=2500)
    return "none"
