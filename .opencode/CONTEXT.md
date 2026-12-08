# opencode
> opencode configuration, plugins, and skills for this workspace.

`.opencode/plugins/workspace-policy.js` bridges opencode events to `core/hooks/dispatch.py`, trackers, `post-edit.sh`, and `precompact-wipe.py` (`opencode${process.pid}`, `core/run --python`).
Internals & mapping: `SPECS.md` · Gate contract: `core/hooks/SPECS.md` · Install: `SETUP.md` § Already wired.

<!-- routing:start -->
## Routing

| Subdirectory | Description |
|--------------|-------------|
| `skills/` | OpenCode's discovery point for the skill library: generated copies of core/skills, not tracked. |

| File | API | Description |
|------|-----|-------------|
| `index.js` | — | **facade** — opencode config facade — public surface consumed by plugins/workspace-policy.js. |
| `SPECS.md` | — | How `.opencode/plugins/workspace-policy.js` translates opencode lifecycle events onto canonical WOS hooks. |
| `agents/craft-high.md` | — | Craft-flow executor, high level — planning, plan review, architecture, escalated coding. Spawned by the craft flow with a single loop file as input. |
| `agents/craft-low.md` | — | Craft-flow executor, low level — mechanical steps (grounding, branch, ship). Spawned by the craft flow with a single loop file as input. |
| `agents/craft-medium.md` | — | Craft-flow executor, medium level — tests-first, code-until-green, user test. Spawned by the craft flow with a single loop file as input. |
| `jsconfig.json` | — | ← add first-line comment |
| `plugins/jsconfig.json` | — | ← add first-line comment |
| `plugins/workspace-policy.js` | `WorkspacePolicy`, `blockMsg` | Workspace policy plugin for opencode. |
| `wp-helpers.js` | `python`, `buildPayloads`, `buildGrepPayload`, `run`, `warn` | Helpers for the workspace-policy opencode plugin. |
<!-- routing:end -->
