# pdf
> A PDF becomes its twin: a sibling folder whose .md holds all the text, every figure described, and the hash that says when it went stale. Provider leaves: `docling`, `pymupdf`.

```bash
core/run tools/pdf/docling <pdf>... [--describer agy|local|claude|none] [--relevance <dir>] [--origin <url>] [--force]
core/run tools/pdf/docling <pdf> --review | --reviewed-by <who>
```

- `docling` (GPU, PT-BR scans/tables) is default; `pymupdf` is CPU fallback. Engines run in `.venv-pdf` (`pdf_engine.py`). Cache: `.cache/describe.jsonl`.
- Output `res/res.md` is versioned; PNGs are gitignored; JPEGs versioned unless `--origin` URL; any secret gitignores the twin.
- **Boundary:** only `pdf_meta.py` / `pdf_engine.py` touch raw PDFs (enforced by `test_pdf_boundary.py`); other tools call `core/run tools/pdf/poppler text|render`. Benchmarks: `core/experiments/pdf-engine.md`, `core/experiments/vlm-describe.md`.

## Install
> feature: pdf

- **Precondition:** `core/run tools/wos/deps --feature pdf`
- **Install:** `uv venv -p 3.12 .venv-pdf && uv pip install --python .venv-pdf/bin/python -r core/tools/pdf/requirements-pdf.txt` (Windows: `.venv-pdf\Scripts\python.exe`), then `sudo apt-get install -y tesseract-ocr-por poppler-utils`
- **Verify:** the precondition passes

<!-- routing:start -->
## Routing

| Subdirectory | Description |
|--------------|-------------|
| `bench/` | The two bake-offs behind the PDF twin, re-runnable: which engine converts, and which describer reads figures. Results live in core/experiments/. |

| File | API | Description |
|------|-----|-------------|
| `docling` | — | a PDF becomes its twin folder (full .md, figures described, metadata) through Docling: GPU, scans in Portuguese, tables |
| `pdf_cache.py` | `key`, `Cache`, `get`, `put` | a figure described once is never described again: the same look with the same OCR, in this PDF or any other, reads its answer back. |
| `pdf_cli.py` | `parse`, `label`, `flagged_pages`, `review`, `stamp` | the command line both engine leaves share: many PDFs per call, one line each, a summary naming the failures, and the review pass. |
| `pdf_engine.py` | `main` | the conversion worker: one PDF in, markdown per page plus every figure out. Runs under .venv-pdf, never .venv. |
| `pdf_figures.py` | `Figure`, `look`, `name_all`, `embedded_count`, `save` | a twin's figures: the same image found twice is one figure, a logo on every page is decoration, each gets a name, a file and a markdown block. |
| `pdf_meta.py` | `sha256`, `twin_of`, `source_of`, `is_twin`, `twin_state` | the one place a PDF is opened raw, and what a twin says about it: hash, pdfinfo, text layer, pages rendered, the free audit, the frontmatter, and whether the twin is still true. |
| `pdf_relevance.py` | `area`, `document`, `Profile`, `profile`, `known` | whether a figure is worth a vision call: the text around it first, then where it sits, how big it is and what its pixels look like. |
| `pdf_twin.py` | `EngineMissing`, `run_engine`, `origin_live`, `build` | one PDF becomes its twin: a sibling folder whose .md holds all the text, every figure described, and the metadata that says whether the twin is still true. |
| `poppler` | — | a PDF's raw pages for another tool: the text layer split by form feed, or each page as a PNG. An agent reads the twin instead. |
| `pymupdf` | — | a PDF becomes its twin folder through PyMuPDF4LLM: CPU, seconds to a minute per PDF, finds fewer tables than docling |
| `requirements-pdf.txt` | — | PDF conversion engines for `.venv-pdf` (kept separate so `.venv` stays light for hooks). |
<!-- routing:end -->
