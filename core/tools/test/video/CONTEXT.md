# video
> T1 unit tests for the video tool. Fixtures live here; network-marked cases are excluded from verify-fast.

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `fixtures/ytdlp_dump.json` | — | One recorded `yt-dlp -J` answer — what the video tool's metadata read parses, without the network. |
| `test_video_cli.py` | `bundle` | T1 unit tests for the video CLI's batch path (no network, injected runners) |
| `test_video_core.py` | `no_live_cookies`, `clip`, `FakeMedia`, `ExplodingMedia`, `download_audio` | T0/T1 unit tests for video_core (no network; fixtures + injected runners) |
| `test_video_images.py` | `no_live_cookies`, `FakeProc`, `FakeMedia`, `FakeImages`, `ocr_image` | T1 unit tests for the image-post path (no network, injected runners) |
<!-- routing:end -->
