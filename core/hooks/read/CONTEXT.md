# read
> Who must read what before touching a folder — and how CONTEXT.md / LOD interfaces are delivered transparently.

D3 (`context-gate.py`, `bash-context-gate.py`, `context-tracker.py`, `context_inject.py`) injects `CONTEXT.md` once per subtree, access-ranked via `read_matrix.py`. Subagents are exempt (`../../SPECS.md` § AD-13; orchestrator passes routing/policies), except `spec-read-gate.py`. Canonical path/chain logic: `chain.py`.

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `bash-context-gate.py` | `main` | PreToolUse: Bash — require the nearest CONTEXT.md for writes, or the full chain in full scope. Known residual hole: writes inside an interpreter (e.g. python -c "open(path, 'w')") escape. |
| `chain.py` | `mirror_roots`, `is_mirror_path`, `context_chain`, `interface_state`, `blocking_interface` | the CONTEXT.md chain of a path, and the workspace paths named in a blob of text. |
| `code_lod.py` | `lod_dir`, `build_py_rich`, `write_code_lod`, `source_from_lod`, `record_lod_event` | Unified deterministic Level-of-Detail (Rich Interface) cache and telemetry for code and tabular files. |
| `context-gate.py` | `target_path`, `main` | PreToolUse: Read|Edit|Write|Grep|NotebookEdit — require the nearest CONTEXT.md for writes, or the full chain for all access in full scope. Reads are recorded by context-tracker.py. |
| `context-tracker.py` | `main` | PostToolUse: Read and Bash — record CONTEXT.md, SPEC.md, interface, and PDF-twin reads (ROADMAP-verify.md W1). |
| `context_inject.py` | `has_inject_claim`, `claim_inject`, `clear_inject_grace`, `inject_pending_in_batch`, `format_context_inject` | Transparent D3 CONTEXT.md injection: atomic claim, batch grace, and curated heads. |
| `handoff-gate.py` | `command_parts`, `program_files`, `commit_message_files`, `python_files`, `shell_files` | PreToolUse: Read + Write + Bash — a handoff is opened by taking it. Every other way in is refused with the one command that does it. |
| `lod_extractors.py` | `extract_js_ts`, `extract_dart`, `extract_tex` | Deterministic pure-Python rich interface extractors for JS/TS, Dart, and LaTeX. |
| `lod_tabular.py` | `extract_tabular` | Streaming rich interface extractor for CSV and TSV files (never loads large files into memory). |
| `md-read-lod.py` | `main` | PreToolUse: Read — serve a deterministic LOD outline before full reads of long Markdown files. |
| `md_lod.py` | `needs_lod`, `build_lod`, `write_lod_file` | Deterministic Level-of-Detail (L0/L1) outline generator for long Markdown files. |
| `pdf-gate.py` | `reads_raw`, `pdfs_in`, `engine_installed`, `refuse`, `main` | PreToolUse: Read + Bash — a PDF is read through its twin. Fresh twin: the PDF is blocked until the twin is read, which unlocks it. Missing or stale: refused with the command that makes it, or let through when no engine is installed. |
| `pre-read.py` | `codegraph_root`, `main` | PreToolUse: Read — transparently rewrite an unbounded read to an on-demand rich LOD interface. |
| `read_matrix.py` | `column`, `enabled`, `record`, `load`, `fold` | How often each file was READ, per day, for the last year — counted at the moment of the read. |
| `spec-read-gate.py` | `find_spec_module`, `block`, `remind`, `main` | PreToolUse: Edit|Write — block edits to a spec-locked module until its SPEC.md is Read this session. |
<!-- routing:end -->
