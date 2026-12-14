# video_media.py — heavy layers for the video tool: audio download + local transcription (L2), frame OCR (L3), frame description (L4). Whisper model + tesseract langs are config data, not names.
import json, pathlib, subprocess, sys, tempfile
from video_core import _run
import describe

_MODELS = {}
VLM_BATCH_TIMEOUT = 120
VLM_MAX_FAILURES = 2


def _load_model(name):
    from faster_whisper import WhisperModel
    if name not in _MODELS:
        _MODELS[name] = WhisperModel(name, device="cpu", compute_type="int8")
    return _MODELS[name]


def _download(url, fmt, prefix, runner=None):
    tmp = pathlib.Path(tempfile.mkdtemp(prefix=prefix))
    _run(["-f", fmt, "-o", str(tmp / "m.%(ext)s"), url], runner)
    files = sorted((p for p in tmp.iterdir() if p.is_file() and p.stat().st_size > 0),
                   key=lambda p: p.stat().st_size, reverse=True)
    return files[0] if files else None


def download_audio(url, runner=None):
    return _download(url, "bestaudio/best", "video-a-", runner)


def download_video(url, runner=None):
    return _download(url, "mp4/best", "video-v-", runner)


def transcribe(audio_path, model="base", lang=None, _model=None):
    """L2 — local speech-to-text; returns joined transcript."""
    m = _model or _load_model(model)
    try:
        segments, _info = m.transcribe(str(audio_path), language=lang)
        return " ".join(s.text.strip() for s in segments).strip()
    except Exception:
        return ""


def ocr_image(img_path, lang="por+eng"):
    """L3 primitive — OCR one image; returns raw text. One OCR for every tool: core/tools/describe.py."""
    return describe.ocr(img_path, lang)


_FRAME_CACHE = {}


def _video_duration(video_path):
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                            "-of", "default=noprint_wrappers=1:nokey=1", str(video_path)],
                           capture_output=True, text=True, encoding='utf-8', timeout=30)
        return float(r.stdout.strip())
    except Exception:
        return 0.0


def sample_frames(video_path, n=10, workdir=None):
    key = (str(video_path), n)
    if key in _FRAME_CACHE and workdir is None:
        frames = _FRAME_CACHE[key]
        if all(p.exists() for p in frames):
            return frames
    tmp = pathlib.Path(workdir or tempfile.mkdtemp(prefix="video-f-"))
    dur = _video_duration(video_path)
    if dur > 0:
        rate = n / dur
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(video_path),
                        "-vf", f"fps={rate}", "-frames:v", str(n), str(tmp / "f-%03d.png")],
                       capture_output=True, timeout=180)
    else:
        subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(video_path),
                        "-vf", "thumbnail", "-frames:v", str(n), str(tmp / "f-%03d.png")],
                       capture_output=True, timeout=180)
    frames = sorted(tmp.glob("f-*.png"))
    if workdir is None:
        _FRAME_CACHE[key] = frames
    return frames


def ocr_frames(video_path, n=10, lang="por+eng", workdir=None):
    """L3 — sample frames and OCR burned-in text, deduped across frames."""
    seen, lines = set(), []
    for fr in sample_frames(video_path, n, workdir):
        for ln in ocr_image(fr, lang).splitlines():
            ln = ln.strip()
            if ln and ln not in seen:
                seen.add(ln)
                lines.append(ln)
    return "\n".join(lines)


def caption_image(img_path, describer="agy"):
    """L4 primitive — describe one image (pure-visual content) through the shared describer, agy first.

    The local Qwen3-VL-2B this used to load scored 159/189 facts and invented a floor-plan legend in
    the 2026-09-25 bake-off (core/experiments/vlm-describe.md); Lucas moved video onto agy with pdf.
    """
    return describe.describe(img_path, describer, prompt=describe.FRAME_PROMPT).text


def _caption_results(paths, caption):
    failures = 0
    for i, path in enumerate(paths, 1):
        reason = "describer returned no text"
        try:
            text = (caption(path) or "").strip()
        except Exception as exc:
            text, reason = "", f"{type(exc).__name__}: {exc}"
        if text:
            failures = 0
            yield i, text
            continue
        failures += 1
        print(f"video: VLM caption {i}/{len(paths)} failed: {reason}", file=sys.stderr)
        if failures == VLM_MAX_FAILURES:
            if i < len(paths):
                print(f"video: skipping {len(paths) - i} VLM captions after {failures} consecutive failures",
                      file=sys.stderr)
            break


def caption_batch(paths, describer="agy", _caption=None):
    """Yield numbered captions with a deadline for the whole describer chain."""
    if not paths or describer == describe.NOBODY:
        return
    if _caption is not None:
        yield from _caption_results(paths, _caption)
        return

    # describe() has no timeout argument. Killing its caller closes the pipe that
    # worker_guard uses to stop the backend. Flushed records survive that timeout.
    cmd = [sys.executable, str(pathlib.Path(__file__).resolve()), describer, *map(str, paths)]
    try:
        result = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                timeout=VLM_BATCH_TIMEOUT, encoding='utf-8')
        output = result.stdout
        if result.returncode:
            print(f"video: VLM batch failed with exit code {result.returncode}", file=sys.stderr)
    except subprocess.TimeoutExpired as exc:
        print(f"video: VLM batch timed out after {VLM_BATCH_TIMEOUT} s", file=sys.stderr)
        output = (exc.output or b"").decode('utf-8', errors='replace')
    except OSError as exc:
        print(f"video: could not start VLM batch: {exc}", file=sys.stderr)
        return
    for line in output.split("\n")[:-1]:  # discard a record cut off by process termination
        yield json.loads(line)


def caption_frames(video_path, n=10, describer="agy", workdir=None):
    """L4 — sample frames and describe pure-visual content (no speech/on-screen text), deduped across frames."""
    frames = sample_frames(video_path, n, workdir)
    return "\n".join(dict.fromkeys(text for _, text in caption_batch(frames, describer)))


if __name__ == "__main__":
    describer, *paths = sys.argv[1:]
    for record in _caption_results(paths, lambda path: caption_image(path, describer)):
        print(json.dumps(record), flush=True)
