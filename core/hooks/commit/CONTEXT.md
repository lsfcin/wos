# Commit
> The git pre-commit and post-commit pipeline: what runs on every commit, in what order, and the
> one place a commit is refused.

Contract: `../SPECS.md` § Git pre-commit. Fired globally via `core.hooksPath`, so `pre_commit.Commit` carries two distinct roots (`root` = machinery, `toplevel` = repo committing — never conflate). **Gates** refuse only by raising `Blocked` (with fix message); **generators** write and stage. Stage order is fixed in `pre_commit.stages()`.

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
