# opencode
> opencode configuration, plugins, and skills for this workspace.

Project-level plugin (`.opencode/plugins/workspace-policy.js`) translates opencode lifecycle events onto `core/hooks/dispatch.py`, trackers, `post-edit.sh`, and `precompact-wipe.py` (using `opencode${process.pid}` and `core/run --python`).

Plugin internals, event/tool mapping, and warning surfacing: [`SPECS.md`](SPECS.md). Canonical gate contract: [`core/hooks/SPECS.md`](../core/hooks/SPECS.md). Install check: [`SETUP.md`](../SETUP.md) § Already wired.

<!-- routing:start -->
## Routing

| Subdirectory | Description |
|--------------|-------------|
| [`skills/`](skills/CONTEXT.md) | OpenCode's discovery point for the skill library: generated copies of core/skills, not tracked. |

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
