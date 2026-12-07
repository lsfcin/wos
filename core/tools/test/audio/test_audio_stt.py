# T1 audio STT: sttd Unix socket protocol, idle unload, client fallback, and refine
from __future__ import annotations

import importlib.machinery
import importlib.util
import io
import json
import pathlib
import threading
import urllib.error

from conftest import TOOLS


def _load_sttd():
    path = TOOLS / "audio" / "sttd"
    loader = importlib.machinery.SourceFileLoader("wos_sttd", str(path))
    spec = importlib.util.spec_from_loader("wos_sttd", loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


class _FakeSeg:
    def __init__(self, text: str, avg_logprob: float = -0.25) -> None:
        self.text = text
        self.avg_logprob = avg_logprob


class _FakeWhisper:
    def __init__(self, segments) -> None:
        self.segments = segments
        self.calls: list[dict] = []

    def transcribe(self, path, language="pt", initial_prompt=None, vad_filter=True):
        self.calls.append({"path": path, "language": language,
                           "initial_prompt": initial_prompt, "vad_filter": vad_filter})
        return iter(self.segments), None


def test_sttd_socket_transcribe_ping_and_unload(tmp_path, monkeypatch):
    import stt
    sttd = _load_sttd()
    fake = _FakeWhisper([_FakeSeg("claude sonnet"), _FakeSeg(" no roundup")])
    loads = {"n": 0}

    def _loader():
        loads["n"] += 1
        return fake, "fake-cuda"

    engine = sttd.SttEngine(idle_seconds=60.0, loader=_loader)
    sock = tmp_path / "stt.sock"
    stop = threading.Event()
    ready = threading.Event()
    srv = threading.Thread(target=sttd.serve, args=(sock, engine, stop, ready), daemon=True)
    srv.start()
    try:
        assert ready.wait(timeout=5.0)
        assert stt.daemon_alive(sock)
        monkeypatch.setenv("WOS_STT_SOCKET", str(sock))
        monkeypatch.delenv("WOS_STT_LOCAL", raising=False)
        client = stt.model()
        assert isinstance(client, stt.DaemonWhisper)
        out = stt.run(tmp_path / "voice.wav", client, "Bot, roda.", lang="pt")
        assert out == "claude sonnet no roundup"
        assert loads["n"] == 1
        assert fake.calls[0]["initial_prompt"] == "Bot, roda."
        assert engine.status()["loaded"] is True
        assert stt._rpc(sock, {"op": "unload"})["unloaded"] is True
        assert engine.status()["loaded"] is False
    finally:
        stop.set()
        srv.join(timeout=2.0)


def test_sttd_idle_unload_frees_model():
    sttd = _load_sttd()
    now = {"t": 100.0}
    engine = sttd.SttEngine(idle_seconds=30.0, loader=lambda: (_FakeWhisper([]), "fake"),
                            clock=lambda: now["t"])
    engine.transcribe({"path": "/tmp/a.wav"})
    assert engine.status()["loaded"] is True
    now["t"] = 120.0
    assert engine.maybe_unload() is False
    now["t"] = 135.0
    assert engine.maybe_unload() is True
    assert engine.status()["loaded"] is False


def test_stt_model_falls_back_when_daemon_absent(tmp_path, monkeypatch):
    import stt
    missing = tmp_path / "missing.sock"
    monkeypatch.setenv("WOS_STT_SOCKET", str(missing))
    assert stt.daemon_alive(missing) is False


def test_refine_replacements_and_prompt_shape(tmp_path):
    import refine
    manual = tmp_path / "vocab.json"
    manual.write_text(json.dumps({
        "replacements": {"cloud": "claude", "bote": "bot", "claudsonner": "claude sonnet"},
        "carrier": ["Faz o roundup no ptyxis."],
    }), encoding="utf-8", newline="\n")
    learned = tmp_path / "learned.json"
    learned.write_text(json.dumps({
        "replacements": {"cloud": "WRONG_OVERRIDE", "rondape": "roundup"},
        "terms": ["handoff", "ptyxis"],
    }), encoding="utf-8", newline="\n")

    vocab = refine.load_vocab(manual, learned)
    assert vocab["replacements"]["cloud"] == "claude"
    assert vocab["replacements"]["rondape"] == "roundup"

    prompt = refine.build_prompt(vocab["carrier"], ["Bot, roda os testes."], vocab["learned_terms"])
    assert "Faz o roundup no ptyxis." in prompt
    assert "handoff" in prompt
    assert prompt.endswith(".")

    fixed = refine.apply_replacements("Cloud, bote e rondape no cloudsonner? cloud!", vocab["replacements"])
    assert fixed == "Claude, bot e roundup no cloudsonner? claude!"
    assert refine.apply_replacements("claudsonner", vocab["replacements"]) == "claude sonnet"


def test_refine_polish_ollama_and_fail_safe(monkeypatch):
    import refine

    class _FakeResp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    monkeypatch.setattr(
        refine.urllib.request, "urlopen",
        lambda req, timeout=4.0: _FakeResp(json.dumps({"response": "Claude, roda o roundup."}).encode("utf-8")),
    )
    assert refine.polish_ollama("claude é roda o roundup") == "Claude, roda o roundup."

    def _boom(*a, **kw):
        raise urllib.error.URLError("offline")

    monkeypatch.setattr(refine.urllib.request, "urlopen", _boom)
    assert refine.polish_ollama("texto original") == "texto original"


def test_config_merge_and_conflict_detection(tmp_path) -> None:
    import config
    import install
    d_path, l_path = tmp_path / "default.json", tmp_path / "local.json"
    d_path.write_text(json.dumps({"shortcuts": ["<Alt>v"], "idle_seconds": 300}), encoding="utf-8", newline="\n")
    l_path.write_text(json.dumps({"shortcuts": ["<Alt>v", "<Super>r"], "polish": True, "chunk_chars": 32}), encoding="utf-8", newline="\n")
    merged = config.load_config(d_path, l_path)
    assert merged["shortcuts"] == ["<Alt>v", "<Super>r"] and merged["idle_seconds"] == 300 and merged["polish"] is True
    assert merged["chunk_chars"] == 32 and merged["chunk_delay_ms"] == 18
    assert merged["repeat_shortcuts"] == ["<Alt><Shift>v"]
    dump = (
        "org.gnome.desktop.wm.keybindings close ['<Alt>F4']\n"
        "org.gnome.settings-daemon.plugins.media-keys terminal ['<Primary><Alt>t']\n"
        "custom /org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/custom0/ ['<Super>e']\n"
    )
    assert install.find_gnome_conflicts(["<Alt>v"], gsettings_dump=dump) == {}
    conflicts = install.find_gnome_conflicts(["<Control><Alt>t", "<Super>e"], gsettings_dump=dump)
    assert "<Control><Alt>t" in conflicts and "<Super>e" in conflicts


def test_filter_segments_and_sttd_decode_params(tmp_path):
    import stt
    sttd = _load_sttd()
    segs = [
        stt._Segment("frase boa.", -0.25, no_speech_prob=0.1, compression_ratio=1.2),
        stt._Segment("e aí e aí e aí e aí", -0.4, no_speech_prob=0.1, compression_ratio=2.8),
        stt._Segment("Tchau, tchau.", -0.7, no_speech_prob=0.85, compression_ratio=1.1),
        stt._Segment("lixo", -1.3, no_speech_prob=0.2, compression_ratio=1.1),
    ]
    kept, dropped = stt.filter_segments(segs)
    assert [s.text for s in kept] == ["frase boa.", "Tchau, tchau."]
    assert [d["reason"] for d in dropped] == ["compression_ratio", "low_logprob"]
    assert stt.confident([stt._Segment("x" * 60, -0.3), stt._Segment("tiny", -1.6)]) is True

    captured = {}
    class _FullWhisper:
        def transcribe(self, path, language="pt", initial_prompt=None, vad_filter=True,
                       condition_on_previous_text=False, hotwords=None, vad_parameters=None):
            captured.update({"cond": condition_on_previous_text, "hw": hotwords, "vad": vad_parameters})
            return iter(segs), None

    res = stt.run_detailed(tmp_path / "a.wav", _FullWhisper(), "Prompt.")
    assert res["text"] == "frase boa.Tchau, tchau." and len(res["dropped"]) == 2
    assert captured["cond"] is True and captured["hw"] is None
    assert captured["vad"] == {"min_silence_duration_ms": 2000, "speech_pad_ms": 400}
    low = stt.run_detailed(tmp_path / "b.wav", _FakeWhisper([_FakeSeg("talvez fala", -1.05)]), "Prompt.")
    assert low["low_confidence"] is True and low["text"] == "" and low["rejected_text"] == "talvez fala"
    engine = sttd.SttEngine(idle_seconds=60.0, loader=lambda: (_FullWhisper(), "fake"))
    resp = engine.transcribe({"path": "/tmp/a.wav"})
    assert resp["ok"] and len(resp["segments"]) == 4 and resp["segments"][1]["compression_ratio"] == 2.8


def test_strip_hallucinations_and_3a1_context_rules():
    import refine
    cleaned, ev = refine.strip_hallucinations("é, é isso. E aí... E aí... Tchau. Tchau. Tchau.")
    assert cleaned == "é, é isso." and len(ev) >= 2
    assert refine.strip_hallucinations("Tudo certo. Tchau, tchau.")[0] == "Tudo certo."
    assert refine.strip_hallucinations("Valeu. Obrigado, obrigado.")[0] == "Valeu. Obrigado, obrigado."
    assert refine.strip_hallucinations("Valeu. Obrigado. Obrigado. Obrigado.")[0] == "Valeu."
    assert refine.strip_hallucinations("Ok, entretanto. Ok, entretanto. Ok, entretanto. Ok, entretanto.")[0] == "Ok, entretanto."
    vem_out, vem_ev = refine.strip_hallucinations("Então, vem aí... Vem aí... Vem aí...")
    assert vem_out.lower().count("vem aí") == 1 and vem_ev
    loop_out, ev2 = refine.strip_hallucinations("no máximo 40 e 40 e 40 e 40 e 40. Repetido. Repetido.")
    assert "40 e 40 e 40" not in loop_out and ev2
    dup_out, ev3 = refine.strip_hallucinations("Primeira frase longa para testar. Primeira frase longa para testar.")
    assert dup_out == "Primeira frase longa para testar." and ev3

    vocab = refine.load_vocab(TOOLS / "audio" / "vocab.json", pathlib.Path("/nonexistent.json"))
    prompt = refine.build_prompt(vocab["carrier"], refine.load_aiwbot_carrier(), ["handoff", "roundup"])
    assert len(prompt) <= 600 and "roundup" in prompt
    tok_files = list((TOOLS.parents[1] / "models" / "hf" / "hub").rglob("tokenizer.json"))
    if tok_files:
        import importlib
        assert len(importlib.import_module("tokenizers").Tokenizer.from_file(str(tok_files[0])).encode(" " + prompt).ids) <= 220
    cases = [
        ("nessa seção do cloudcode vamos usar freejs com anti-elhas em",
         "nessa sessão do Claude Code vamos usar Three.js com anti-aliasing"),
        ("a sessão 3 de metodologia e o preâmbulo da sessão 4",
         "a seção 3 de metodologia e o preâmbulo da seção 4"),
        ("hospedei no Google Cloud usando cloud computing",
         "hospedei no Google Cloud usando cloud computing"),
        ("estourou minha cota do Cloud no chat.jpt depois do hand off",
         "estourou minha cota do Claude no ChatGPT depois do handoff"),
        ("quando passa uma nuvem no chão 3D vs nuvem code da antropic",
         "quando passa uma nuvem no chão 3D vs Claude Code da Anthropic"),
        ("aperto ao tv para o round up no randolph",
         "aperto Alt+V para o roundup no handoff"),
    ]
    for raw, expected in cases:
        once = refine.refine_text(raw, vocab)
        assert once == expected, f"got {once!r}"
        assert refine.refine_text(once, vocab) == expected  # idempotent
