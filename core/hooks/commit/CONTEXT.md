# Commit
> Git pre-commit and post-commit pipeline: stage order, generators, and the one refusal boundary.

Fired globally via `core.hooksPath`: `pre_commit.Commit` separates `root` (machinery) from `toplevel` (committing repo) — never conflate. **Gates** refuse only via `Blocked`; **generators** write and stage. Stage order: `pre_commit.stages()`. Spec: `../SPECS.md` § Git pre-commit.

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `gates.py` | `source_quality`, `duplication_and_terms`, `lint` | The pre-commit stages that may REFUSE: line counts, duplication, facade boundaries, terms, lint. |
| `gates_project.py` | `project_contract` | What a code/ project must declare before it can commit: verify contract, goal link, spec, branch shape, .md type, citations, gitlink. |
| `generators.py` | `prepare`, `routing`, `skills` | The pre-commit stages that WRITE: brain stats, routing tables, labels.md, skill mirrors. |
| `post_commit.py` | `main` | Auto-push after a commit, so work survives a dead session and reaches the other machine. |
| `pre_commit.py` | `Blocked`, `git`, `spawn`, `is_partial`, `stage` | The git pre-commit pipeline: what every stage shares, and the one place a commit is refused. |
<!-- routing:end -->
