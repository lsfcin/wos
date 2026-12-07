# video
> Link to navigable text — metadata, captions, transcript, OCR, VLM caption.

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `SETUP.md` | — | Dependencies for `core/tools/video/video` (link → navigable text). See goal workspace-os / TODO:121. |
| `video` | — | extract navigable text (metadata/captions/transcript/OCR/VLM caption) from video/image links; a link with no media falls back to core/tools/web/fetch |
| `video_core.py` | `source_of`, `metadata`, `clean_vtt`, `get_captions`, `assemble` | extract navigable text (metadata, captions, transcript) from video/image URLs; whisper/OCR backends are config data |
| `video_images.py` | `metadata`, `download_images`, `gather` | image-post path (Instagram carousels etc): gallery-dl metadata + image download, then OCR/VLM per image. yt-dlp reads video only and returns nothing for these. |
| `video_media.py` | `download_audio`, `download_video`, `transcribe`, `ocr_image`, `sample_frames` | heavy layers for the video tool: audio download + local transcription (L2), frame OCR (L3), frame description (L4). Whisper model + tesseract langs are config data, not names. |
<!-- routing:end -->
