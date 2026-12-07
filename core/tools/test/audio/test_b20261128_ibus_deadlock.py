# Regression test for b20261128-ibus-deadlock: async engine switch and safe WosDictateEngine fields
from __future__ import annotations

import sys
import types


def test_ibus_async_injection_never_calls_sync_switch(monkeypatch, tmp_path):
    fake_text = lambda s: types.SimpleNamespace(get_text=lambda: s)
    fake_ibus = types.SimpleNamespace(
        Engine=type("E", (), {"enabled": property(lambda self: False, lambda self, v: (_ for _ in ()).throw(RuntimeError("unable to set value for field")))}),
        Text=types.SimpleNamespace(new_from_string=fake_text),
    )
    fake_glib = types.SimpleNamespace(idle_add=lambda fn: fn(), timeout_add=lambda _ms, fn: fn())
    fake_gio = types.SimpleNamespace(DBusConnection=object, BusType=types.SimpleNamespace(SESSION=0))
    fake_repo = types.SimpleNamespace(IBus=fake_ibus, GLib=fake_glib, Gio=fake_gio)
    monkeypatch.setitem(sys.modules, "gi", types.SimpleNamespace(require_version=lambda *_a: None, repository=fake_repo))
    monkeypatch.setitem(sys.modules, "gi.repository", fake_repo)
    monkeypatch.delitem(sys.modules, "ibus_engine", raising=False)
    monkeypatch.delitem(sys.modules, "tray", raising=False)
    import ibus_engine
    import tray

    class _FakeBus:
        calls: list[str] = []
        get_global_engine = staticmethod(lambda: types.SimpleNamespace(get_name=lambda: "xkb:us:intl:eng"))
        set_global_engine = staticmethod(lambda *_a: (_ for _ in ()).throw(AssertionError("sync call forbidden")))
        set_global_engine_async_finish = staticmethod(lambda _res: True)

        def set_global_engine_async(self, name, _t, _c, cb, data):
            self.calls.append(name)
            cb(self, name, data)

    eng = ibus_engine.WosDictateEngine()
    eng.committed = []
    eng.commit_text = lambda t: eng.committed.append(t.get_text())
    eng.do_enable()
    eng.do_focus_in()
    assert ibus_engine.WosDictateEngine.active_instance is eng and eng._is_enabled is True
    bus = _FakeBus()
    res = ibus_engine.IBusInjector(bus=bus, idle_add=lambda fn: fn(), timeout_add=lambda _ms, fn: fn()).inject("Olá mundo")
    eng.do_focus_out()
    eng.do_disable()
    assert res["ok"] is True and eng.committed == ["Olá mundo"] and bus.calls == ["wos-dictate", "xkb:us:intl:eng"]

    icon_dir = tray.write_svg_icons(tmp_path)
    for name in (*(f"wos-rec-{i}.svg" for i in range(9)), *(f"wos-tx-{i}.svg" for i in range(12))):
        assert (icon_dir / name).is_file()
    assert "<rect" not in (icon_dir / "wos-rec-0.svg").read_text(encoding="utf-8")
    assert "<rect" not in (icon_dir / "wos-tx-0.svg").read_text(encoding="utf-8")
    import re
    cys = [float(y) for i in range(12) for y in re.findall(r'cy="([0-9.]+)"', (icon_dir / f"wos-tx-{i}.svg").read_text(encoding="utf-8"))]
    assert len(cys) == 36 and min(cys) >= 10.5 and max(cys) <= 13.5
    assert abs((sum(cys) / len(cys)) - 12.0) < 1e-6


def test_ibus_chunked_typing_and_focus_cancel(monkeypatch):
    import ibus_inject
    assert ibus_inject.split_chunks("ação rápida com acentuação", 12) == ["ação rápida ", "com ", "acentuação"]
    assert ibus_inject.split_chunks("abc", 0) == ["abc"]

    fake_text = lambda s: types.SimpleNamespace(get_text=lambda: s)
    fake_ibus = types.SimpleNamespace(
        Engine=type("E", (), {}),
        Text=types.SimpleNamespace(new_from_string=fake_text),
    )
    fake_glib = types.SimpleNamespace(idle_add=lambda fn: fn(), timeout_add=lambda _ms, fn: fn())
    fake_gio = types.SimpleNamespace(DBusConnection=object, BusType=types.SimpleNamespace(SESSION=0))
    fake_repo = types.SimpleNamespace(IBus=fake_ibus, GLib=fake_glib, Gio=fake_gio)
    monkeypatch.setitem(sys.modules, "gi", types.SimpleNamespace(require_version=lambda *_a: None, repository=fake_repo))
    monkeypatch.setitem(sys.modules, "gi.repository", fake_repo)
    monkeypatch.delitem(sys.modules, "ibus_engine", raising=False)
    import ibus_engine

    class _FakeBus:
        def __init__(self):
            self.calls = []
        get_global_engine = staticmethod(lambda: types.SimpleNamespace(get_name=lambda: "xkb:us:intl:eng"))
        set_global_engine_async_finish = staticmethod(lambda _res: True)
        def set_global_engine_async(self, name, _t, _c, cb, data):
            self.calls.append(name)
            cb(self, name, data)

    def _run_timer(_ms, fn):
        while fn():
            pass

    eng = ibus_engine.WosDictateEngine()
    eng.committed = []
    eng.commit_text = lambda t: eng.committed.append(t.get_text())
    eng.do_enable()
    bus = _FakeBus()
    res = ibus_engine.IBusInjector(bus=bus, idle_add=lambda fn: fn(), timeout_add=_run_timer).inject(
        "primeiro bloco segundo bloco terceiro", chunk_chars=16, chunk_delay_ms=15
    )
    assert res["ok"] is True and res["chunks"] >= 2
    assert "".join(eng.committed) == "primeiro bloco segundo bloco terceiro"
    assert bus.calls == ["wos-dictate", "xkb:us:intl:eng"]

    # Switching focus during chunked typing cancels remaining chunks cleanly and restores layout.
    eng2 = ibus_engine.WosDictateEngine()
    eng2.committed = []
    def _commit_then_blur(t):
        eng2.committed.append(t.get_text())
        eng2.do_focus_out()
    eng2.commit_text = _commit_then_blur
    eng2.do_enable()
    bus2 = _FakeBus()
    res2 = ibus_engine.IBusInjector(bus=bus2, idle_add=lambda fn: fn(), timeout_add=_run_timer).inject(
        "um dois tres quatro cinco seis", chunk_chars=10, chunk_delay_ms=15
    )
    assert res2["ok"] is False and res2["cancelled"] is True
    assert len(eng2.committed) == 1 and bus2.calls == ["wos-dictate", "xkb:us:intl:eng"]
