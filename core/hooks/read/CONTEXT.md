# read
> Who must read what before touching a folder — and how CONTEXT.md / LOD interfaces are delivered transparently.

**Gates and transparent injection (D3):** `context-gate.py`, `bash-context-gate.py`, and `context-tracker.py` deliver `CONTEXT.md` transparently on first Read (or inline on cold Write/Bash), ranked by `read_matrix.py` when a routing table is large (`context_inject.py`). Subagents are exempt from both the chain gate and auto-injection ([`../../SPECS.md`](../../SPECS.md) § AD-13): the orchestrator supplies key routing paths and policies in their prompt, while `spec-read-gate.py` still guards spec-locked modules.

[`chain.py`](chain.py) holds the one definition of a path's `CONTEXT.md` chain, workspace paths named in text, and LOD interface prerequisites; [`context_inject.py`](context_inject.py) holds D3 claim/grace state and access-ranked routing formatting.

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `bash-context-gate.py` | `main` | PreToolUse: Bash — require the nearest CONTEXT.md for writes, or the full chain in full scope. Known residual hole: writes inside an interpreter (e.g. python -c "open(path, 'w')") escape. |
| `chain.py` | `context_chain`, `interface_state`, `blocking_interface`, `prerequisites`, `paths_in` | the CONTEXT.md chain of a path, and the workspace paths named in a blob of text. |
| `code_lod.py` | `lod_dir`, `build_py_rich`, `write_code_lod`, `source_from_lod`, `record_lod_event` | Unified deterministic Level-of-Detail (Rich Interface) cache and telemetry for code and tabular files. |
| `context-gate.py` | `target_path`, `main` | PreToolUse: Read|Edit|Write|Grep|NotebookEdit — require the nearest CONTEXT.md for writes, or the full chain for all access in full scope. Reads are recorded by context-tracker.py. |
| `context-tracker.py` | `main` | PostToolUse: Read — record CONTEXT.md, SPEC.md, interface, and PDF-twin reads (ROADMAP-verify.md W1). |
| `context_inject.py` | `claim_inject`, `clear_inject_grace`, `inject_pending_in_batch`, `format_context_inject`, `emit_block_with_context` | Transparent D3 CONTEXT.md injection: atomic claim, batch grace, and access-ranked routing trim. |
| `handoff-gate.py` | `handoffs_in`, `refuse`, `main` | PreToolUse: Read + Write + Bash — a handoff is opened by taking it. Every other way in is refused with the one command that does it. |
| `lod_extractors.py` | `extract_js_ts`, `extract_dart`, `extract_tex` | Deterministic pure-Python rich interface extractors for JS/TS, Dart, and LaTeX. |
| `lod_tabular.py` | `extract_tabular` | Streaming rich interface extractor for CSV and TSV files (never loads large files into memory). |
| `md-read-lod.py` | `main` | PreToolUse: Read — serve a deterministic LOD outline before full reads of long Markdown files. |
| `md_lod.py` | `needs_lod`, `build_lod`, `write_lod_file` | Deterministic Level-of-Detail (L0/L1) outline generator for long Markdown files. |
| `pdf-gate.py` | `reads_raw`, `pdfs_in`, `engine_installed`, `refuse`, `main` | PreToolUse: Read + Bash — a PDF is read through its twin. Fresh twin: the PDF is blocked until the twin is read, which unlocks it. Missing or stale: refused with the command that makes it, or let through when no engine is installed. |
| `pre-read.py` | `codegraph_root`, `main` | PreToolUse: Read — transparently rewrite an unbounded read to an on-demand rich LOD interface. |
| `read_matrix.py` | `column`, `enabled`, `record`, `load`, `fold` | How often each file was READ, per day, for the last year — counted at the moment of the read. |
| `spec-read-gate.py` | `find_spec_module`, `block`, `remind`, `main` | PreToolUse: Edit|Write — block edits to a spec-locked module until its SPEC.md is Read this session. |
<!-- routing:end -->
