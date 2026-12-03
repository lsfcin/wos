# Install and remove desktop dictation on a GNOME + systemd desktop: user units and keyboard shortcuts
from __future__ import annotations

import ast
import pathlib
import re
import shutil
import subprocess

_CUSTOM_ROOT = "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/"
_CUSTOM_LIST_KEY = "org.gnome.settings-daemon.plugins.media-keys"
_SLOT = "/wos-dictate"
_CONFLICT_SCHEMAS = (
    "org.gnome.desktop.wm.keybindings",
    "org.gnome.shell.keybindings",
    "org.gnome.settings-daemon.plugins.media-keys",
    "org.gnome.mutter.keybindings",
    "org.gnome.mutter.wayland.keybindings",
)
# What the desktop half runs on. Absent on Windows and macOS, which is why the install refuses
# there instead of half-working: those backends are a ROADMAP item ([stt-desktop-ux]).
NEEDS = ("systemctl", "gsettings", "dconf", "pw-record", "wl-copy", "ibus")
SERVICES = ("wos-stt.service", "wos-ibus.service")
TIMER = "wos-stt-learn.timer"


def unit_dir() -> pathlib.Path:
    return pathlib.Path.home() / ".config" / "systemd" / "user"


def missing() -> list[str]:
    """The commands this machine lacks for desktop dictation; empty when it can be installed."""
    return [cmd for cmd in NEEDS if not shutil.which(cmd)]


def render_units(root: pathlib.Path, cfg: dict, python: str = "/usr/bin/python3") -> dict[str, str]:
    """Every systemd user unit the feature owns, rendered from the workspace root and config."""
    run = f"{root}/core/run"
    return {
        "wos-stt.service": (
            "[Unit]\nDescription=WOS shared local STT daemon (faster-whisper CUDA + idle unload)\n"
            "After=default.target\n\n[Service]\nType=simple\n"
            f"WorkingDirectory={root}\nEnvironment=PYTHONUNBUFFERED=1\nEnvironment=HF_HOME={root}/models/hf\n"
            f"ExecStart={run} tools/audio/sttd --idle-seconds {int(cfg['idle_seconds'])}\n"
            "Restart=on-failure\nRestartSec=3\nMemoryHigh=1536M\nMemoryMax=2G\n\n"
            "[Install]\nWantedBy=default.target\n"),
        # System python on purpose: the IBus bindings (gi) come from the distro, not from the venv.
        "wos-ibus.service": (
            "[Unit]\nDescription=WOS IBus CommitText injector for Wayland desktop dictation\n"
            "After=graphical-session.target\n\n[Service]\nType=simple\n"
            f"WorkingDirectory={root}\nEnvironment=PYTHONUNBUFFERED=1\n"
            f"ExecStart={python} {root}/core/tools/audio/ibus_engine.py\n"
            "Restart=on-failure\nRestartSec=3\nMemoryHigh=128M\nMemoryMax=256M\n\n"
            "[Install]\nWantedBy=default.target\n"),
        "wos-stt-learn.service": (
            "[Unit]\nDescription=WOS local STT passive vocabulary learner\n\n[Service]\nType=oneshot\n"
            f"WorkingDirectory={root}\nExecStart={run} tools/audio/dictate learn --quiet\n"),
        TIMER: (
            "[Unit]\nDescription=Daily WOS local STT passive vocabulary learner\n\n"
            "[Timer]\nOnCalendar=daily\nPersistent=true\n\n[Install]\nWantedBy=timers.target\n"),
    }


def bindings(cfg: dict, root: pathlib.Path) -> list[tuple[str, str, str]]:
    """(dconf slot, accelerator, command) for every shortcut: toggle first, then repeat."""
    out: list[tuple[str, str, str]] = []
    for verb, key, base in (("toggle", "shortcuts", "wos-dictate"), ("repeat", "repeat_shortcuts", "wos-dictate-repeat")):
        for idx, accel in enumerate(cfg[key]):
            out.append((base if idx == 0 else f"{base}-{idx + 1}", accel, f"{root}/core/run tools/audio/dictate {verb}"))
    return out


def normalize_shortcut(accel: str) -> str:
    """Normalize a GTK/GNOME accelerator string for conflict comparison."""
    mods = sorted(m.lower().replace("primary", "control").replace("ctrl", "control")
                  for m in re.findall(r"<([^>]+)>", accel))
    key = re.sub(r"<[^>]+>", "", accel).strip().lower()
    return "".join(f"<{m}>" for m in mods) + key


def _run(cmd: list[str], timeout: float = 3.0) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", check=False, timeout=timeout)


def _parse_str_list(raw: str) -> list[str]:
    text = raw.strip()
    if text.startswith("@as "):
        return []
    try:
        parsed = ast.literal_eval(text)
    except (ValueError, SyntaxError):
        return []
    return [str(x) for x in parsed] if isinstance(parsed, list) else []


def _custom_paths() -> list[str]:
    out = _run(["gsettings", "get", _CUSTOM_LIST_KEY, "custom-keybindings"])
    return _parse_str_list(out.stdout) if out.returncode == 0 else []


def _dump_gnome_bindings() -> str:
    lines: list[str] = []
    for schema in _CONFLICT_SCHEMAS:
        out = _run(["gsettings", "list-recursively", schema])
        if out.returncode == 0:
            lines.extend(out.stdout.splitlines())
    for path in _custom_paths():
        if _SLOT in path:
            continue
        val = _run(["dconf", "read", f"{path}binding"]).stdout.strip()
        if val:
            lines.append(f"custom {path} [{val}]")
    return "\n".join(lines)


def find_gnome_conflicts(shortcuts: list[str], gsettings_dump: str | None = None) -> dict[str, list[str]]:
    """Return {shortcut: [conflicting schema/key entries]} for GNOME bindings."""
    wanted = {normalize_shortcut(s): s for s in shortcuts if s.strip()}
    conflicts: dict[str, list[str]] = {}
    dump = gsettings_dump if gsettings_dump is not None else _dump_gnome_bindings()
    for line in dump.splitlines():
        parts = line.split(None, 2)
        if len(parts) < 3:
            continue
        schema, key, raw_val = parts
        vals = _parse_str_list(raw_val) if raw_val.startswith(("[", "@as")) else [raw_val.strip("'\"")]
        for val in vals:
            orig = wanted.get(normalize_shortcut(val))
            if orig:
                conflicts.setdefault(orig, []).append(f"{schema} {key} ({val})")
    return conflicts


def _set_slots(wanted: list[tuple[str, str, str]]) -> list[str]:
    """Write our slots, drop stale ones, keep everyone else's: the one writer of our dconf state."""
    current = _custom_paths()
    created = [f"{_CUSTOM_ROOT}{slot}/" for slot, _a, _c in wanted]
    for path, (_slot, accel, command) in zip(created, wanted):
        for key, val in (("name", f"WOS Ditado ({accel})"), ("command", command), ("binding", accel)):
            subprocess.run(["dconf", "write", f"{path}{key}", repr(val)], check=True, timeout=2.0)
    for old in current:
        if _SLOT in old and old not in created:
            _run(["dconf", "reset", "-f", old])
    keep = [p for p in current if _SLOT not in p] + created
    subprocess.run(["gsettings", "set", _CUSTOM_LIST_KEY, "custom-keybindings", repr(keep)], check=True, timeout=2.0)
    return created


def install(root: pathlib.Path, cfg: dict, force: bool = False) -> dict:
    """Idempotent: write changed units, enable them, bind shortcuts. A second run changes nothing."""
    lacking = missing()
    if lacking:
        return {"ok": False, "missing": lacking}
    wanted = bindings(cfg, root)
    conflicts = find_gnome_conflicts([accel for _s, accel, _c in wanted])
    if conflicts and not force:
        return {"ok": False, "conflicts": conflicts}
    udir = unit_dir()
    udir.mkdir(parents=True, exist_ok=True)
    changed = [name for name, text in render_units(root, cfg).items()
               if not (udir / name).is_file() or (udir / name).read_text(encoding="utf-8") != text]
    for name in changed:
        (udir / name).write_text(render_units(root, cfg)[name], encoding="utf-8", newline="\n")
    _run(["systemctl", "--user", "daemon-reload"])
    _run(["systemctl", "--user", "enable", "--now", *SERVICES, TIMER], timeout=10.0)
    for unit in SERVICES:
        if unit in changed:
            _run(["systemctl", "--user", "restart", unit], timeout=5.0)
    return {"ok": True, "units_changed": changed, "shortcuts": _set_slots(wanted), "conflicts": conflicts}


def uninstall() -> dict:
    """Stop and remove every unit and shortcut install() created; the dictation log stays."""
    units = [*SERVICES, TIMER]
    _run(["systemctl", "--user", "disable", "--now", *units], timeout=10.0)
    removed = [name for name in render_units(pathlib.Path("/"), {"idle_seconds": 0})
               if (unit_dir() / name).is_file()]
    for name in removed:
        (unit_dir() / name).unlink()
    _run(["systemctl", "--user", "daemon-reload"])
    _set_slots([])
    return {"ok": True, "units_removed": removed}
