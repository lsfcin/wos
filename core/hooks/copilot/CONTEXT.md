# copilot
> Provider shim: translates Copilot hook payloads onto the canonical gates.

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `copilot-agent.sh` | — | Copilot wrapper that honors .agentrc.json and runs session-start and hooks |
| `copilot-post-tool.py` | `emit_allow`, `main` | Copilot PostToolUse hook: regenerate interfaces, sync context, record read-trackers. |
| `copilot-pre-tool.py` | `emit_allow`, `gate`, `main` | Copilot PreToolUse hook: enforce workspace read/edit/terminal policy via canonical core/hooks. |
| `copilot-session-start.py` | `load_input`, `read_workspace_excerpt`, `load_caveman_context`, `main` | Copilot SessionStart hook: inject workspace policy context + caveman rules. |
| `copilot_shared.py` | `load_input`, `session_id`, `normalize_path`, `collect_paths`, `first_string` | Shared plumbing for the Copilot pre/post tool shims: payload extraction + canonical hook exec. |
<!-- routing:end -->
