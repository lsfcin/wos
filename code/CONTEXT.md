# Code
> Software projects developed under this workspace
> spec: none

Read target files, grep callers, and read module facades (`index.ts` / `__init__.py`) before editing. Enforced by review: single responsibility per file, reuse over copy-paste, guessable names, refactor after each coding prompt.

- **Style (R1–R6), specs, structure:** [SPECS.md](SPECS.md) · [SPECS-style.md](SPECS-style.md) · [SPECS-structure.md](SPECS-structure.md)
- **Git flow/lock:** [`core/hooks/git/SPECS.md`](../core/hooks/git/SPECS.md) · **Limits:** `core/hooks/limits.env` · **Verify rationale:** [ROADMAP-verify.md](ROADMAP-verify.md)
- **New project/CONTEXT.md:** [`_templates/`](_templates/) (line 2 `> description`, line 3 `> spec:`; routing block auto-synced).

<!-- routing:start -->
## Routing

| Subdirectory | Description |
|--------------|-------------|
| [`_templates/`](_templates/CONTEXT.md) | Project templates — CONTEXT.md, README.md, SPECS.md, ROADMAP.md skeletons |
| [`aiwbot/`](aiwbot/CONTEXT.md) | Provider-agnostic bot: control swappable coding agents (claude·opencode·copilot) from chat. |

| File | API | Description |
|------|-----|-------------|
| `SETUP.md` | — | Per-language setup, facade templates, and project template reference |
| `SPECS-structure.md` | — | How a project is laid out: its files, its module specs, and its facade. |
| `SPECS-style.md` | — | How a file is written, how big it may get, and when a directory splits. |
| `SPECS.md` | — | Engineering conventions, architecture decisions, and process rules for all code/ projects. |
| `eslint.shared.js` | `localPlugin`, `sharedRules`, `countCallsInSubtree`, `getChainDepth` | Shared ESLint rules for all TypeScript/JavaScript projects under code/ — R1-R6 style enforcement. |
<!-- routing:end -->
