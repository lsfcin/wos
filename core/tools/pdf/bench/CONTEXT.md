# bench
> Re-runnable PDF twin bake-offs: conversion engine and figure describer. Results: `core/experiments/`.

Both scripts exercise the production engine/describer paths. Never version corpora — pass real/private PDFs, figures, and answer keys as an external folder.

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `describers.py` | `hits`, `run`, `main` | Describe every image in `<set-dir>` with each describer alone and score against `keys.json` + OCR. Usage: core/run tools/pdf/bench/describers.py <set-dir> [--describers agy,claude,local] |
| `engines.py` | `measure`, `main` | Usage: core/run tools/pdf/bench/engines.py <corpus-dir> [--engines docling,pymupdf] — convert every PDF in a folder with each engine through the production worker; one TSV row per PDF×engine: coverage, figures, tables, seconds, peak VRAM |
| `relevance_sheet.py` | `main` | Render an HTML contact sheet of `<out-dir>/signals.tsv` crops, twin text, and profile verdicts. Usage: core/run tools/pdf/bench/relevance_sheet.py <out-dir> <profile-dir> |
| `relevance_signals.py` | `described`, `rows`, `main` | Extract `pdf_relevance` signal rows, figure crops, and twin descriptions for a PDF listing. Usage: core/run tools/pdf/bench/relevance_signals.py <listing> <out-dir> [--relevance <profile-dir>] |
| `relevance_train.py` | `labelled`, `out_of_fold`, `bar`, `fit_all`, `write` | Fit `pdf_relevance` L1 weights on `signals.tsv` + `labels.tsv` with leave-one-document-out CV. Usage: core/run tools/pdf/bench/relevance_train.py <out-dir> [--recall 0.98] [--write <profile-dir>] |
<!-- routing:end -->
