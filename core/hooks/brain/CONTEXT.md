# brain
> brain/ attention stats and the GOALS.md dashboard.

<!-- routing:start -->
## Routing

| Subdirectory | Description |
|--------------|-------------|
| [`_templates/`](_templates/CONTEXT.md) | The shape of a brain/ — CONTEXT.md, GOALS.md, INBOX.md and two goal shapes, with nobody's content in them. |

| File | API | Description |
|------|-----|-------------|
| `SPECS.md` | — | Goal file format, section growth triggers, signals, dynamics, timing, and backlog conventions. |
| `brain_attention.py` | `parse_owns`, `governing_repo`, `harvest`, `Attention`, `count` | Brain attention — what commits actually touched a goal, across every repo in the workspace. |
| `brain_common.py` | `workspace_rel`, `areas`, `git`, `replace_block` | Brain stats — shared config, git helpers, and block replacement. |
| `brain_dashboard.py` | `bar`, `area_from_file`, `timing_display`, `parse_goal_file`, `update_goals_table` | Brain stats — GOALS.md dashboard rendering (area/goal bars, active-goals table). |
| `brain_stats.py` | `trend_label`, `build_stats_block`, `compress_done`, `load_goal_files`, `staged_goal_files` | Brain attention tracker — per-file stats, done compression, commit orchestration. |
| `memory-gate.py` | `added` | PreToolUse, capability write — an agent's fact goes to the file that owns it, never to a memory store. |
<!-- routing:end -->
