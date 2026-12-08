# hooks
> Enforcement for commits and agent tool calls.

Never hardcode checker thresholds or extensions. Use root `*_law.py` and `limits.env` ([SPECS.md](SPECS.md)).
Always set `encoding='utf-8', newline='\n'` on text writes for Windows/WSL2.
Tests live in `core/tools/test/workspace/gates/` and `core/tools/test/law/`. See `SETUP.md` and `code/ROADMAP-verify.md`.

<!-- routing:start -->
## Routing

| Subdirectory | Description |
|--------------|-------------|
| `antigravity/` | Provider shim: translates Antigravity lifecycle events to canonical WOS gates. |
| `brain/` | brain/ attention stats and the GOALS.md dashboard. |
| `checks/` | Standalone blocking checks for commits and edits. |
| `codex/` | Translate Codex lifecycle events and patches into the canonical workspace hook protocol. |
| `commit/` | The git pre-commit and post-commit pipeline: what runs on every commit, in what order, and the one place a commit is refused. |
| `compact/` | Shrink tool output before it reaches the context — the input-side twin of caveman. |
| `copilot/` | Provider shim: translates Copilot hook payloads onto the canonical gates. |
| `entropy/` | The Level 0 checks that count what the tree has drifted into. One question each. |
| `facade/` | The facade discipline: read the facade before editing, never import around it. |
| `git/` | Gates and self-heals about git state itself: branch shape, gitlinks, .gitignore. |
| `postedit/` | Sourced post-edit stages: regenerate interfaces, remind, sync, lint. |
| `read/` | Who must read what before touching a folder — and how CONTEXT.md / LOD interfaces are delivered transparently. |
| `routing/` | Routing-table generator and shared delimited-block writer. |
| `session/` | Session lifecycle: start, prune, precompact wipe, and the SessionStart reminders. |
| `stubgen/` | Paper templates, LaTeX label/bib checks, and the LOD interface spec. |
| `trigger/` | When a feature fires, read from the registrations rather than from where its file sits. |

| File | API | Description |
|------|-----|-------------|
| `SPECS.md` | — | What each gate blocks, what the hooks write, and the contract a new agent's shim must satisfy. |
| `described.txt` | — | Descriptions (`<path>\t<description>`) for files that cannot carry comments (`workspace_meta.py`). |
| `dispatch.py` | `table_path`, `load_table`, `run_gate`, `emit`, `collect` | PreToolUse, PostToolUse: one process for every gate — read stdin once, ask the moment and the capability once, run what they select. |
| `extensionless.txt` | — | Extensionless filenames dictated outside the workspace (`test_every_extensionless_tracked_file_is_explained`). |
| `feature_law.py` | `load_registry`, `names`, `load_profile`, `needs`, `is_enabled` | Live feature switches (`core/features.txt` + `core/profile.txt`), never restated elsewhere. |
| `file_law.py` | `is_tool_entrypoint`, `is_code_file`, `load_limits`, `allowed_extensionless`, `is_vendored` | File-shape law for size, crowding, and line-count checks (`limits.env`, `vendored.txt`, `generated.txt`). |
| `gates.txt` | — | Lifecycle gate table (moment + capability) read by `dispatch.py` and `trigger_law.py`. |
| `generated.txt` | — | Generated files (each naming its generator), exempt from authoring rules (`core/hooks/SPECS.md`). |
| `gitignore-exceptions.txt` | — | Reviewed `<domain>/<dir>` subdirs intentionally kept out of the `.gitignore` allowlist. |
| `hook_input.py` | `parse_stdin`, `capability`, `command_only`, `is_bounded_read`, `is_subagent` | Shared parser for Claude Code hook stdin JSON — nested (current) and flat (legacy shim) schemas. |
| `limits.env` | — | Numeric thresholds for the workspace, read solely through `core/hooks/file_law.py`. |
| `platform_law.py` | `venv_script`, `interpreter`, `session_state`, `system_temp`, `scratch_root` | The platform boundary: the one file in this workspace allowed to know what an operating system is. |
| `post-commit` | — | auto-push feature/*. Same handoff as pre-commit beside it. Never blocks: git ignores a post-commit's exit status, and every failure here is a warning. |
| `post-edit.sh` | — | PostToolUse, capability `write` — regenerates interfaces, checks first-line comment, syncs CONTEXT.md |
| `pre-commit` | — | Workspace pre-commit hook. Applied globally: git config --global core.hooksPath <this directory> |
| `schema_law.py` | `load_law`, `load_scopes`, `load_retired`, `load_retired_exceptions` | Parser for `core/SCHEMA.md`, shared by every Level 0 check so no rule is copied twice. |
| `scoreboard.py` | `path`, `enabled`, `record`, `tally`, `started` | Runtime event tally (`fired` / `blocked` / `found`) per feature, read by `tools/wos/features --scoreboard`. |
| `vendored.txt` | — | Third-party files we did not author, exempt from every authoring rule for the reason core/hooks/SPECS.md § Generated artifacts gives. |
<!-- routing:end -->
