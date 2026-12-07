# wos
> Tools that act on the workspace itself: spec list, contract check, skill mirrors.

<!-- routing:start -->
## Routing

| Subdirectory | Description |
|--------------|-------------|
| [`close/`](close/CONTEXT.md) | What a session close writes, and what it does with each artifact afterwards. |
| [`diagram/`](diagram/CONTEXT.md) | The workspace drawn from its own declarations: one generated HTML picture, zero tokens, no model. |
| [`publish/`](publish/CONTEXT.md) | What crosses into the public repo his students clone, what no feature claims, and the refusal that runs before the first byte is copied. |
| [`session/`](session/CONTEXT.md) | What a session costs and what fills it, read from the local transcripts. No network, no model. |
| [`spec/`](spec/CONTEXT.md) | Whether a module under `code/` has a contract, and whether that contract is complete. |

| File | API | Description |
|------|-----|-------------|
| `claim` | — | hand a repo's branch lock to a session, on Lucas's explicit word only. |
| `deps` | — | check every dependency declared in core/tools/deps.txt, reporting what each miss breaks; --check exits 1 on any miss |
| `features` | — | list/toggle/check features (`core/features.txt`, `core/profile.txt`) and view runtime scoreboard. |
| `gitwrap` | — | put the branch-lock wrapper ahead of the real git on this machine's PATH, or say whether it is. |
| `handoff` | — | one handoff per repository, written and taken locally, without a model. |
| `levels` | — | map `core/levels.txt` work levels onto harness agent files (`--set` renders, `--check` verifies). |
| `move` | — | move a repo's folder, its branch lock and its dirt with it. |
| `note` | — | leave a note for a repo you do not hold, list what waits, or clear it as its holder. |
| `permissions` | — | inspect, apply (`--set`), or verify (`--check`) `core/permissions.txt` across harnesses. |
| `reflow` | — | undo the line breaks a dead rule left behind: one paragraph, one line. Zero-token, no network. |
| `roundup` | — | the session close: every repo this session holds (or only those named) goes back to develop. |
| `size` | — | Authored `.md` corpus size and session diff (`roundup` hook); zero-token, no network. |
| `skills/mirror.py` | `is_skill`, `is_command`, `disabled`, `list_skills`, `list_commands` | Skill/command mirror generator and orphan pruner (library driven by `core/tools/wos/sync-skills`). |
| `skills/validate.py` | `frontmatter`, `validate_skills`, `validate_flows`, `validate_flow_loops`, `validate_flow_dag` | Frontmatter and `uses:` DAG validator for skills, flows, and agents (`core/SCHEMA-layers.md`; driven by `sync-skills`). |
| `sync-global-skills` | — | link workspace-vendored global skills into $HOME |
| `sync-skills` | — | regenerate skill mirrors from core/skills/*.md |
| `take` | — | take a free repo's branch lock on feature/NAME before the first write. |
<!-- routing:end -->
