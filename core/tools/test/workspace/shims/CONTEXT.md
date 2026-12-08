# shims
> The harness fleet: every provider's registration resolves, reaches the dispatcher, and declares
> itself in the one place the mirror list lives.

Covers `core/hooks/copilot/`, `core/hooks/antigravity/`, `.opencode/`, and `core/harnesses.txt`. Proves registrations resolve structurally (not full runtime behaviour).

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `test_antigravity_shim.py` | — | T0: Antigravity provider shim unit test suite. |
| `test_b13_harness_declaration.py` | — | B13 regression — the harness mirror list is declared once, in a data file something reads. |
| `test_b20260905_a_ceiling_that_greps_one_file_type_misses_the_config_that_broke_it.py` | — | b20260905 regression — a registration is a registration whatever file type it lives in. |
| `test_b20261207_codex_lod_rewrite.py` | — | T0: Codex sliced reads (sed/head/tail) never block and unbounded cat rewrites cmd/command to LOD. |
| `test_b5_zcode_check_registrations_removed.py` | — | T0 B5 regression — the zcode check instruments are out and stay out. Zero-token, verify-fast. |
| `test_codex_shell_context.py` | — | Codex pipelines and command lists reach the facade tracker and D3 shell tracker. |
| `test_codex_shim.py` | `module`, `run_hook`, `seen` | Codex integration: patches reach every write gate and successful shell reads unlock interfaces. |
| `test_every_harness_reaches_the_workers.py` | `app_install` | Every harness in core/harnesses.txt reaches the outside workers, even one installed off PATH. |
| `test_every_shim_routes_write_and_shell.py` | `table`, `configured`, `codex`, `copilot`, `antigravity` | Every harness shim hands BOTH write and shell calls to dispatch.py (branch lock enforcement). |
| `test_shim_paths.py` | — | T0 the shim contract (core/hooks/SPECS.md): every canonical script a provider shim spawns must exist. Zero-token, verify-fast. |
| `test_shim_rtk_rewrite.py` | `rtk_env` | T0: cross-harness RTK command rewriting across Antigravity, opencode, and Copilot shims. |
<!-- routing:end -->
