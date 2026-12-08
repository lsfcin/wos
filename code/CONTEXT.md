# Code
> Software projects developed under this workspace.
> spec: none

Read callers and the module facade before editing. For UI choices that need to be seen to decide, put alternatives behind one switch.
Start with [SPECS.md](SPECS.md) for style, structure, and project templates. See [git flow](../core/hooks/git/SPECS.md), [limits](../core/hooks/limits.env), and [verify rationale](ROADMAP-verify.md).

<!-- routing:start -->
## Routing

| Subdirectory | Description |
|--------------|-------------|
| `_templates/` | Project templates — CONTEXT.md, README.md, SPECS.md, ROADMAP.md skeletons |
| `aiwbot/` | Control swappable coding agents from chat. |

| File | API | Description |
|------|-----|-------------|
| `SETUP.md` | — | Per-language setup, facade templates, and project template reference |
| `SPECS-structure.md` | — | How a project is laid out: its files, its module specs, and its facade. |
| `SPECS-style.md` | — | How a file is written, how big it may get, and when a directory splits. |
| `SPECS.md` | — | Engineering conventions, architecture decisions, and process rules for all code/ projects. |
| `eslint.shared.js` | `localPlugin`, `sharedRules`, `countCallsInSubtree`, `getChainDepth` | Shared ESLint rules for all TypeScript/JavaScript projects under code/ — R1-R6 style enforcement. |
<!-- routing:end -->
