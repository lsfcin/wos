# T1 desktop dictation: a dictation is never lost, and the install is idempotent and refuses where it cannot run
from __future__ import annotations

import importlib.machinery
import importlib.util
import json
import pathlib

from conftest import TOOLS

CFG = {"shortcuts": ["<Alt>v"], "repeat_shortcuts": ["<Alt><Shift>v"], "idle_seconds": 120}


def _load_dictate():
    loader = importlib.machinery.SourceFileLoader("wos_dictate", str(TOOLS / "audio" / "dictate"))
    mod = importlib.util.module_from_spec(importlib.util.spec_from_loader("wos_dictate", loader))
    loader.exec_module(mod)
    return mod


def test_repeat_types_the_newest_dictation_again(tmp_path, monkeypatch, capsys):
    dictate = _load_dictate()
    log = tmp_path / "dictations.jsonl"
    rows = [{"raw": "primeiro", "corrected": "Primeiro."}, {"raw": "segundo", "corrected": "Segundo."}, {"raw": "", "corrected": ""}]
    log.write_text("\n".join(json.dumps(r) for r in rows) + "\nnot json\n", encoding="utf-8", newline="\n")
    assert dictate.last_dictation(log) == "Segundo."
    monkeypatch.setattr(dictate.refine, "state_dir", lambda: tmp_path)
    typed: list[tuple[str, bool, int, int]] = []
    monkeypatch.setattr(
        dictate.ibus_inject, "inject",
        lambda text, use_ibus=True, chunk_chars=0, chunk_delay_ms=0: typed.append((text, use_ibus, chunk_chars, chunk_delay_ms)) or "ibus",
    )
    assert dictate.cmd_repeat(clipboard=False) == 0
    assert typed == [("Segundo.", True, 24, 18)]
    assert "[ibus] Segundo." in capsys.readouterr().out


def test_repeat_with_no_log_says_so(tmp_path, monkeypatch):
    dictate = _load_dictate()
    monkeypatch.setattr(dictate.refine, "state_dir", lambda: tmp_path)
    assert dictate.last_dictation(tmp_path / "absent.jsonl") == ""
    assert dictate.cmd_repeat(clipboard=False) == 1


def test_units_and_shortcuts_render_from_root_and_config():
    import install
    root = pathlib.Path("/w")
    units = install.render_units(root, CFG)
    assert set(units) == {"wos-stt.service", "wos-ibus.service", "wos-stt-learn.service", "wos-stt-learn.timer"}
    assert "ExecStart=/w/core/run tools/audio/sttd --idle-seconds 120" in units["wos-stt.service"]
    assert "ExecStart=/usr/bin/python3 /w/core/tools/audio/ibus_engine.py" in units["wos-ibus.service"]
    assert install.bindings(CFG, root) == [
        ("wos-dictate", "<Alt>v", "/w/core/run tools/audio/dictate toggle"),
        ("wos-dictate-repeat", "<Alt><Shift>v", "/w/core/run tools/audio/dictate repeat"),
    ]


def test_install_refuses_and_names_what_is_missing(monkeypatch, tmp_path):
    import install
    monkeypatch.setattr(install.shutil, "which", lambda cmd: None if cmd in ("systemctl", "ibus") else f"/usr/bin/{cmd}")
    monkeypatch.setattr(install, "unit_dir", lambda: tmp_path)

    def _touches_the_machine(*a, **kw):
        raise AssertionError("a refused install must not reach systemd or dconf")
    monkeypatch.setattr(install, "_run", _touches_the_machine)
    monkeypatch.setattr(install, "_set_slots", _touches_the_machine)
    res = install.install(pathlib.Path("/w"), CFG)
    assert res == {"ok": False, "missing": ["systemctl", "ibus"]}
    assert not list(tmp_path.iterdir())


def test_install_writes_only_changed_units(monkeypatch, tmp_path):
    import install
    calls: list[list[str]] = []
    monkeypatch.setattr(install, "missing", lambda: [])
    monkeypatch.setattr(install, "find_gnome_conflicts", lambda shortcuts: {})
    monkeypatch.setattr(install, "_set_slots", lambda wanted: [s for s, _a, _c in wanted])
    monkeypatch.setattr(install, "_run", lambda cmd, timeout=3.0: calls.append(cmd))
    monkeypatch.setattr(install, "unit_dir", lambda: tmp_path)
    first = install.install(pathlib.Path("/w"), CFG)
    assert first["ok"] and len(first["units_changed"]) == 4
    assert ["systemctl", "--user", "restart", "wos-stt.service"] in calls
    calls.clear()
    second = install.install(pathlib.Path("/w"), CFG)
    assert second["units_changed"] == [] and not any("restart" in c for c in calls)
    assert second["shortcuts"] == ["wos-dictate", "wos-dictate-repeat"]


def test_samples_bounded_buckets_and_permissions(tmp_path):
    import stat
    import struct
    import wave
    import samples

    wav = tmp_path / "rec.wav"
    with wave.open(str(wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(16000)
        wf.writeframes(struct.pack("<8000h", *([200] * 8000)))

    sdir = tmp_path / "samples"
    for i in range(7):
        samples.save_sample(wav, {"raw": f"flag-{i}", "reason": "auto_filter"}, flagged=True, samples_dir=sdir)
    for i in range(7):
        samples.save_sample(wav, {"raw": f"rec-{i}", "reason": "recent"}, flagged=False, samples_dir=sdir)

    counts = samples.count_samples(sdir)
    assert counts == {"flagged": 5, "recent": 5, "total": 10}
    assert stat.S_IMODE(sdir.stat().st_mode) == 0o700
    assert len(list(sdir.glob("flagged-*.json"))) == 5
    assert len(list(sdir.glob("recent-*.json"))) == 5


def test_rejected_dictation_recoverable_via_repeat_and_skipped_by_learn(tmp_path):
    import learn
    import refine

    dictate = _load_dictate()
    state_dir = tmp_path / "state"
    manual = tmp_path / "vocab.json"
    manual.write_text(json.dumps({"replacements": {}, "carrier": ["Confere o roundup."]}), encoding="utf-8", newline="\n")
    log = refine.log_dictation("fala de baixa confianca no antieliazine", "", source="desktop",
                               log_path=state_dir / "dictations.jsonl", rejected=True)
    assert dictate.last_dictation(log) == "fala de baixa confianca no antieliazine"

    claude_dir = tmp_path / "claude"
    claude_dir.mkdir()
    (claude_dir / "sess.jsonl").write_text(
        json.dumps({"type": "user", "timestamp": 1_900_000_000.0,
                    "message": {"content": "fala de baixa confianca no anti-aliasing"}}) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    res = learn.run(state_dir=state_dir, manual_vocab_path=manual, transcript_roots=[claude_dir])
    assert res["replacements"] == {} and res["candidates"] == []
