# backend
> Provider-agnostic boundary: each coding-agent CLI → normalized AgentEvent stream; one class per provider.
> spec: ../SPECS-boundary.md

**Boundary:** root holds only provider-agnostic code (`base`, `caps`, `cli`, `proc`, `binaries`) — no file here may name `claude` or `opencode`. Provider implementations live in `providers/` (add one by adding a module there + registering in `__init__.py`).

<!-- routing:start -->
## Routing

| Subdirectory | Description |
|--------------|-------------|
| `providers/` | One class per coding-agent CLI, plus the records that CLI keeps: its parser, its store, its catalogue. |

| File | API | Description |
|------|-----|-------------|
| `__init__.py` | `get_backend`, `backend_names` | **facade** — facade: boundary types + backend registry. Import backends only through here. |
| `base.py` | `AgentEvent`, `TurnOptions`, `add_flag`, `AgentBackend`, `try_json` | the provider-agnostic boundary: AgentEvent + AgentBackend contract + shared primitives. |
| `binaries.py` | `resolve`, `find` | resolve a CLI's executable: PATH first, then the places its installer puts it. |
| `caps.py` | `Capabilities` | capability declaration: what modes/models a backend may actually be offered. |
| `cli.py` | `CliBackend`, `build_args`, `parse`, `list_sessions`, `last_response` | CliBackend: the single subprocess-driven send() loop; subclasses supply build_args + parse. |
| `proc.py` | `run_capture`, `child_env`, `stream_lines`, `silent_run`, `events_from_run` | subprocess driver + run-result → events handling (shared by all CLI backends). |
<!-- routing:end -->
