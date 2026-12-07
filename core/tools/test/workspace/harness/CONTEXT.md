# harness
> The suite's own preconditions: nothing about the workspace, everything about the runner.

Guards suite integrity before other results count: `sys.path` shadowing (`test_import_paths.py`) and inherited git hook env vars `GIT_DIR`/`GIT_INDEX_FILE` (`test_hook_environment.py`).

<!-- routing:start -->
## Routing

| File | Description |
|------|-------------|
| `test_hook_environment.py` | T0 harness invariant: the suite must mean the same thing run by hand and run by a git hook. Zero-token, verify-fast. |
| `test_import_paths.py` | T0 harness invariant: the suite's sys.path cannot silently shadow a module. |
<!-- routing:end -->
