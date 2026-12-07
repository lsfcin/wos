# opencode policy plugin — Specs
> How `.opencode/plugins/workspace-policy.js` translates opencode lifecycle events onto canonical WOS hooks.

Split from [`CONTEXT.md`](CONTEXT.md) on 2026-12-07 (symmetric with `.zcode/SPECS.md`). Canonical gates and shim contract: [`core/hooks/SPECS.md`](../core/hooks/SPECS.md); install check: [`SETUP.md`](../SETUP.md) § Already wired.

## Event and tool mapping

The plugin translates `tool.execute.before`/`after` and `experimental.session.compacting` into the canonical stdin-JSON + `CLAUDE_TOOL_NAME`/`CLAUDE_TOOL_INPUT` protocol, mapping exit 2 to `throw`. Every payload carries a session-stable id (`opencode${process.pid}`) and resolves Python via `core/run --python`.

| opencode event | Script | Block via |
|---|---|---|
| `tool.execute.before`, any mapped tool | `core/hooks/dispatch.py` | exit 2 → throw |
| `tool.execute.after`, `read` | `facade/facade-tracker.py`, `read/context-tracker.py` | n/a |
| `tool.execute.after`, `edit`/`write`/`apply_patch` | `core/hooks/post-edit.sh` | n/a |
| `experimental.session.compacting` | `core/hooks/session/precompact-wipe.py` | n/a |

Tool remaps: `read→Read`, `edit→Edit`, `write→Write`, `apply_patch→Edit` (paths parsed from `patchText`), `grep→Grep` (`path`), `bash→Bash` (`command`). Unmapped tools (`glob`, `webfetch`, `skill`, `todowrite`) pass through. Empty fields are omitted (`buildPayloads`), never sent empty, because `hook_input.capability()` checks key presence (`apply_patch` keeps empty `old_string`/`new_string` intentionally).

## Warning surfacing & load order

opencode has no inline pre-hook warning channel: blocking messages reach the LLM via `throw`, while non-blocking pre-hook warnings go to `client.app.log` and `client.tui.showToast` (after unwrapping `hookSpecificOutput.additionalContext`). Post-hook output (`additionalContext` / D3 `CONTEXT.md` injection) is appended unwrapped to `output.output`.

Project-level plugin (`.opencode/plugins/`), loaded after global config. Syntax check: `node --input-type=module -e "import('./.opencode/plugins/workspace-policy.js').then(m=>console.log(typeof m.WorkspacePolicy))"`.
