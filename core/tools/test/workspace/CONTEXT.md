# workspace
> Level 0 workspace-wide invariants: pointers resolve, .gitignore self-heals, imports do not shadow.

Whole-tree invariants: [`gates/`](gates/CONTEXT.md), [`generators/`](generators/CONTEXT.md), [`shims/`](shims/CONTEXT.md) mirror `core/hooks/`; [`ceilings/`](ceilings/CONTEXT.md) checks backlog ceilings; [`harness/`](harness/CONTEXT.md) checks runner preconditions.

<!-- routing:start -->
## Routing

| Subdirectory | Description |
|--------------|-------------|
| [`ceilings/`](ceilings/CONTEXT.md) | Whether the backlog is shrinking — one ceiling per defect, and every ceiling only ever goes down. |
| [`gates/`](gates/CONTEXT.md) | What a blocking gate must say, and who it must fire for. One subdirectory per `core/hooks/` directory covered; what stays at this level belongs to no single one. |
| [`generators/`](generators/CONTEXT.md) | What the generators must produce, and what they must never produce. Mirrors `core/hooks/generators/`. |
| [`harness/`](harness/CONTEXT.md) | The suite's own preconditions: nothing about the workspace, everything about the runner. |
| [`shims/`](shims/CONTEXT.md) | The harness fleet: every provider's registration resolves, reaches the dispatcher, and declares itself in the one place the mirror list lives. |

| File | API | Description |
|------|-----|-------------|
| `test_b20260901_a_bash_tool_costs_thirty_seconds_a_commit_here.py` | — | b20260901-a-bash-tool-costs-thirty-seconds-a-commit-here regression. |
| `test_b20260902_core_run_reads_any_two_letters_sh_as_a_shebang.py` | — | core/run runs what it says it runs: a bash target runs as bash, a python target reaches the interpreter, and a python target whose comment merely contains those two letters is still python. |
| `test_brain_attention.py` | — | T0 the goal-file `>**owns**` block: a field ends where its block ends. Zero-token, verify-fast. |
| `test_gitignore_self_heal.py` | — | T0 self-healing .gitignore allowlist check (core/hooks/SPECS.md): a new domain subdir with a CONTEXT.md must get its `!<domain>/<dir>/` allow line added automatically, no human action. |
| `test_partial_commit_staging.py` | — | T0 commit hygiene: a PARTIAL commit (`git commit -- <paths>`) never gains unrequested aggregates. |
| `test_pointer_integrity.py` | `check_separators`, `check_pointers` | T0 pointer-integrity check (Level 0): every relative ](path) link across CONTEXT.md / ROADMAP*.md / SCHEMA.md / AGENTS.md must resolve. Zero-token, runs in verify-fast. |
| `test_projects_declaration.py` | `declared_in_gitignore`, `listed_in_projects` | T0 the project map (core/SCHEMA.md § The .md type system): every internal project is declared, and the declaration cannot drift from the one place git already names them. |
| `test_setup_executable.py` | — | T0 the install is a procedure, not prose (core/SCHEMA.md § The .md type system): every SETUP.md step declares its feature and carries a precondition, an install and a verify check. |
<!-- routing:end -->
