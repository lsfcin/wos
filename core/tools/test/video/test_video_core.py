# test_video_core.py — T0/T1 unit tests for video_core (no network; fixtures + injected runners)
import pathlib, shutil, subprocess
from types import SimpleNamespace
import pytest
import video_core as vc
import video_media as vm

FIX = pathlib.Path(__file__).parent / "fixtures"


@pytest.fixture(autouse=True)
def no_live_cookies(monkeypatch, tmp_path):
    monkeypatch.setattr(vc, "COOKIES", tmp_path / "cookies.txt")


def clip(**fields):
    return {"ok": True, "title": "T", "uploader": "U", **fields}


class FakeMedia:
    """Stand-in for video_media — records calls, returns canned text."""
    def __init__(self, spoken="", screen="", caption=""):
        self.spoken, self.screen, self.caption, self.calls = spoken, screen, caption, []

    def download_audio(self, url):
        self.calls.append("dl_audio")
        return "a.m4a" if self.spoken else None

    def transcribe(self, path):
        return self.spoken

    def download_video(self, url):
        self.calls.append("dl_video")
        return "v.mp4" if (self.screen or self.caption) else None

    def ocr_frames(self, path):
        return self.screen

    def caption_frames(self, path):
        return self.caption


def test_metadata_parses_dump():
    dump = (FIX / "ytdlp_dump.json").read_text(encoding='utf-8')
    meta = vc.metadata("http://x", runner=lambda a: SimpleNamespace(stdout=dump))
    assert meta["ok"]
    assert meta["title"] == "Test Clip"
    assert meta["uploader"] == "Chan"
    assert "en" in meta["auto_captions"]


def test_metadata_failure_no_crash():
    meta = vc.metadata("http://x", runner=lambda a: SimpleNamespace(stderr="ERROR: login required"))
    assert meta["ok"] is False
    assert "login" in meta["error"]


def test_clean_vtt():
    assert vc.clean_vtt((FIX / "sample.vtt").read_text(encoding='utf-8')) == "Hello world\nthis is a test"


def test_assemble_stops_at_metadata():
    def boom(url):
        raise AssertionError("captions must not be fetched when none advertised")

    b = vc.assemble("http://x", _metadata=lambda u: clip(description="a flower shop in 3D"), _captions=boom)
    assert b["method"] == "metadata"
    assert "flower shop" in b["text"]


def test_assemble_uses_captions():
    meta = clip(description="desc", auto_captions=["en"])
    b = vc.assemble("http://x", _metadata=lambda u: meta, _captions=lambda u: "spoken words")
    assert "captions" in b["method"]
    assert "spoken words" in b["text"] and "desc" in b["text"]


def test_assemble_speech_forced():
    fm = FakeMedia(spoken="the spoken line")
    b = vc.assemble("http://x", level="speech", _metadata=lambda u: clip(), _media=fm)
    assert "speech" in b["method"]
    assert "the spoken line" in b["text"]


def test_assemble_auto_escalates_to_speech_then_ocr():
    fm = FakeMedia(spoken="", screen="text on the screen")
    b = vc.assemble("http://x", _metadata=lambda u: clip(), _media=fm)
    assert fm.calls == ["dl_audio", "dl_video"]  # tried speech, empty, escalated to ocr
    assert "ocr" in b["method"] and "text on the screen" in b["text"]


def test_assemble_auto_skips_heavy_when_metadata_suffices():
    fm = FakeMedia(spoken="nope")
    b = vc.assemble("http://x", _metadata=lambda u: clip(description="already enough"), _media=fm)
    assert fm.calls == []  # no download when L0 already has text
    assert b["method"] == "metadata"


def test_transcribe_joins_segments():
    class FakeModel:
        def transcribe(self, path, language=None):
            return [SimpleNamespace(text=" hi "), SimpleNamespace(text="there")], None

    assert vm.transcribe("x", _model=FakeModel()) == "hi there"


@pytest.mark.skipif(not shutil.which("tesseract"), reason="tesseract not installed")
def test_ocr_image_reads_fixture():
    assert "HELLO OCR" in vm.ocr_image(FIX / "text_on_image.png", lang="eng")


def test_source_of():
    assert vc.source_of("https://instagram.com/reel/x") == "instagram"
    assert vc.source_of("https://youtu.be/x") == "youtube"
    assert vc.source_of("https://example.com/v") == "web"


def test_save_no_overwrite(tmp_path):
    meta = clip(title="My Clip", description="body")
    b1 = vc.assemble("http://x", save=True, base=tmp_path, _metadata=lambda u: meta)
    b2 = vc.assemble("http://x", save=True, base=tmp_path, _metadata=lambda u: meta)
    p1, p2 = pathlib.Path(b1["saved_path"]), pathlib.Path(b2["saved_path"])
    assert p1.exists() and p2.exists() and p1 != p2
    assert "body" in p1.read_text(encoding='utf-8')


class ExplodingMedia(FakeMedia):
    """faster_whisper raises IndexError when given a post with no audio stream."""
    def transcribe(self, path):
        raise AssertionError("transcribe() reached for a post with no audio stream")


def test_image_post_never_reaches_transcribe():
    class FakeImages:
        def gather(self, url, level="auto"):
            return {"ok": True, "title": "carousel"}, ["text in the images"], ["ocr"]

    out = vc.assemble("http://insta/p/x", level="full",
                      _metadata=lambda u: {"ok": False, "error": "Unsupported URL"},
                      _media=ExplodingMedia(spoken="never"),
                      _images=FakeImages())
    assert out["ok"]
    assert "text in the images" in out["text"]
    assert "ocr" in out["method"]


@pytest.mark.parametrize("description", ["", " \n"])
def test_no_audio_stream_does_not_reach_transcribe(description):
    out = vc.assemble("http://x", level="speech",
                      _metadata=lambda u: clip(description=description), _media=ExplodingMedia())
    assert "speech" not in out["method"]
    assert out["text"] == ""
    assert out["ok"] is False
    assert out["error"] == "no text extracted"


def test_mixed_instagram_carousel_gathers_images():
    class FakeImages:
        def gather(self, url, level="auto"):
            return {"ok": True, "title": "mixed", "count": 3}, ["[2/3] slide 2 text", "[3/3] slide 3 text"], ["ocr"]

    out = vc.assemble("https://instagram.com/p/x", level="full",
                      _metadata=lambda u: clip(title="video slide 1", description="caption"),
                      _media=FakeMedia(spoken="audio slide 1", screen="screen slide 1"),
                      _images=FakeImages())
    assert out["ok"]
    assert "caption" in out["text"]
    assert "slide 2 text" in out["text"]
    assert "slide 3 text" in out["text"]


@pytest.mark.parametrize("force", [False, True])
def test_long_video_frame_extraction_requires_force(force):
    fm = FakeMedia(spoken="podcast talk", screen="screen text", caption="visual desc")
    out = vc.assemble("https://youtube.com/watch?v=long", level="full", force=force,
                      _metadata=lambda u: clip(title="Long Video", duration=300), _media=fm)
    assert out["ok"]
    assert "podcast talk" in out["text"]
    assert out.get("held_long_video", False) is (not force)
    if force:
        assert fm.calls == ["dl_audio", "dl_video"]
        assert "screen text" in out["text"] and "visual desc" in out["text"]
    else:
        assert fm.calls == ["dl_audio"]
        assert "5m00s" in out["long_video_reason"]


def test_frame_caption_timeout_keeps_completed_frames(monkeypatch, capsys):
    frames = [f"f{i}.png" for i in range(10)]
    monkeypatch.setattr(vm, "sample_frames", lambda *args: frames)

    def run(cmd, *, timeout, **kwargs):
        assert timeout == 120
        assert cmd[2:] == ["agy", *frames]
        raise subprocess.TimeoutExpired(cmd, timeout, output=b'[1, "diagram"]\n[2, "diagram"]\n[3, "cut')

    monkeypatch.setattr(vm.subprocess, "run", run)
    assert vm.caption_frames("video.mp4") == "diagram"
    assert "VLM batch timed out after 120 s" in capsys.readouterr().err
