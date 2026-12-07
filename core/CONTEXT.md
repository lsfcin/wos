# Core
> Agent library: skills, agents, prompts, flows, tools. Provider-agnostic.

**Runtime-agnostic** — no provider-specific code. Ask for skills by name in chat. Tools call via bash. Flows orchestrate agents. `agents/lead.md` is the entrypoint for any research task; it plans and spawns the specialist workers beside it.

<!-- routing:start -->
## Routing

| Subdirectory | Description |
|--------------|-------------|
| [`agents/`](agents/CONTEXT.md) | Agent definitions; load as system prompt to spawn a specialist worker. |
| [`flows/`](flows/CONTEXT.md) | Workflow protocols; each names the agents and steps to execute. |
| [`hooks/`](hooks/CONTEXT.md) | The enforcement layer: git hooks, agent lifecycle hooks, and the Level 0 checks they run. |
| [`norms/`](norms/CONTEXT.md) | Rules obeyed rather than enforced. One file each; `AGENTS.md`'s rule block is generated from them. |
| [`refs/`](refs/CONTEXT.md) | Captured references for the agent library — level-1 links in [REFS.md](refs/REFS.md). |
| [`skills/`](skills/CONTEXT.md) | Provider-agnostic workflows you can request by name in chat. |
| [`tools/`](tools/CONTEXT.md) | CLI tools callable via bash, one directory per family; routing block auto-synced on save. |

| File | Description |
|------|-------------|
| `SCHEMA-layers.md` | Frontmatter and composition rules for skills, agents, norms, and flows (the runtime-parsed half of [`SCHEMA.md`](SCHEMA.md)). |
| `SCHEMA.md` | Law for `.md` types, placement, cutting, and canonical terms; parsed by [`schema_law.py`](hooks/schema_law.py) (drift is a bug). |
| `SPECS.md` | Architecture decisions and conventions for the Core agent library. |
| `features.txt` | Toggleable feature registry: group, enforcement, scope, switchability; answers live in `core/profile.txt` (`feature_law.py`). |
| `harnesses.txt` | Supported agent harnesses and their relative skill mirror locations name	skills_dir	commands_dir |
| `levels.txt` | Work-type to capacity level (`low`/`medium`/`high`/`max`); `tools/wos/levels` maps levels per harness. |
| `models.txt` | What each model can do, whatever route reaches it: one row per model. Read by core/tools/workers.py, joined to core/workers.txt by `model`. |
| `periodicos.txt` | What a tree asks to have run every N days, read by core/tools/wos/roundup at the close of a session that held that tree's repo. |
| `permissions.txt` | Neutral permission levels: what an agent may do without asking. |
| `profile.txt` | Default feature switches and non-switch settings for `core/features.txt` (`core/hooks/feature_law.py`). |
| `public.txt` | Eligible public-repo roots and target checkout path (`core/tools/wos/publish/crossing.py`). |
| `run` | The one command that runs anything in core/: find this clone's interpreter, then exec with it. |
| `workers.txt` | Outside workers (one model per harness route, pinned id, cost, last proof); model traits live in `core/models.txt` (`core/tools/workers.py`). |
<!-- routing:end -->
