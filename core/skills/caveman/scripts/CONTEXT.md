# scripts
> Compression CLI behind `/caveman compress <file>` — detect, call model, validate, retry (upstream-adapted).

Run from parent: `python3 -m scripts <abs-path>`. No `.vendor` exemption — obeys size gate (log re-splits in `../SPECS.md` § Local adaptations). Strict `__init__.py` pipeline (no upward imports): detect → compress → validate (≤2 retries).

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `__init__.py` | — | **facade** — Caveman compress scripts. |
| `__main__.py` | — | Package entry point: `python3 -m scripts <filepath>` runs the compression CLI. |
| `benchmark.py` | `count_tokens`, `benchmark_pair`, `print_table`, `main` | Measures what a compression pass saved: token counts before and after, as a table. |
| `cli.py` | `print_usage`, `main` | Caveman Compress CLI |
| `compress.py` | `call_claude`, `compress_file` | Caveman memory compression orchestrator: compress, back up, validate, retry, restore. |
| `detect.py` | `detect_file_type`, `should_compress` | Detect whether a file is natural language (compressible) or code/config (skip). |
| `extract.py` | `read_file`, `extract_headings`, `extract_code_blocks`, `extract_urls`, `extract_paths` | Markdown extractors: pull out the structures compression must not disturb. |
| `prompts.py` | `build_compress_prompt`, `build_fix_prompt` | Prompt bodies for the compress and fix passes — text only, no I/O. |
| `safety.py` | `is_sensitive_path`, `strip_llm_wrapper` | Refuse-before-read denylist: files that must never be shipped to a third-party API. |
| `validate.py` | `ValidationResult`, `validate_headings`, `validate_code_blocks`, `validate_urls`, `validate_paths` | Post-compression checks: what the model was forbidden to touch must be identical. |
<!-- routing:end -->
