# publish
> Coverage for the one-way sync: what the floor refuses, and what the destination is left holding.

Zero-token, no network; every test uses throwaway repos/origins.

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `test_b20260917_a_refused_tree_cannot_let_one_project_out.py` | — | b20260917 regression — the floor's precedence: the longest prefix wins, both ways. |
| `test_b20260917_the_sync_never_finished_at_the_destination.py` | — | b20260917 regression — the sync copied bytes and stopped: three ways the DESTINATION was left unfinished, each of which reported clean. |
| `test_b20261119_publish_vs_lock.py` | `target` | b20261119-publish-vs-lock regression — the sync takes the target's branch lock and gives it back. |
| `test_rebuild_batch.py` | `take` | Verify batched routing rebuilds and the publish notice at workspace take. |
<!-- routing:end -->
