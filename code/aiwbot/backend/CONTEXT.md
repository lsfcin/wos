# backend
> Shared boundary that normalizes coding-agent output.
> spec: ../SPECS-boundary.md

Keep root modules `base`, `caps`, `cli`, `proc`, and `binaries` provider-agnostic. Never name `claude` or `opencode` there. Provider code lives in `providers/`.
Add hooks to `AgentBackend` in `base.py` with a safe no-op default and re-export the public interface through the `__init__.py` facade. Tests live in `../tests/boundary/`.

<!-- routing:start -->
## Routing

| Subdirectory | Description |
|--------------|-------------|
| `providers/` | One CLI adapter per provider, with its parsers, stores, and catalogs. |

| File | API | Description |
|------|-----|-------------|
| `__init__.py` | `get_backend`, `backend_names` | **facade** — facade: boundary types + backend registry. Import backends only through here. |
| `base.py` | `AgentEvent`, `TurnOptions`, `add_flag`, `AgentBackend`, `try_json` | the provider-agnostic boundary: AgentEvent + AgentBackend contract + shared primitives. |
| `binaries.py` | `resolve`, `find` | resolve a CLI's executable: PATH first, then the places its installer puts it. |
| `caps.py` | `Capabilities` | capability declaration: what modes/models a backend may actually be offered. |
| `cli.py` | `CliBackend`, `build_args`, `parse`, `list_sessions`, `last_response` | CliBackend: the single subprocess-driven send() loop; subclasses supply build_args + parse. |
| `proc.py` | `run_capture`, `child_env`, `stream_lines`, `silent_run`, `events_from_run` | subprocess driver + run-result → events handling (shared by all CLI backends). |
<!-- routing:end -->
