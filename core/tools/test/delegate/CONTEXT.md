# delegate
> T1 unit tests for the delegate tool. Every model is faked: no network, no quota.

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `produce_helpers.py` | `root`, `run_produce`, `critic_routes` | Shared fixtures and helpers for artifact-mode delegate tests (`test_produce.py`, `test_critic*.py`). |
| `test_b20261120_classify_reads_answer_as_quota.py` | — | T1 regression b20261120-classify-reads-answer-as-quota: a clean, long answer that talks about quota or login is an answer, not a spent quota. |
| `test_b20261124_worker_outlives_caller.py` | `fake` | T1 regression b20261124-worker-outlives-caller: a worker and everything it spawned die with its caller or at its deadline, and no worker starts when the machine has no memory to give it. |
| `test_b20261202_artifact_reaches_nested_repo.py` | `root` | T1 regression b20261202-artifact-nested-repo: an artifact whose write_paths sit in a nested repo is made, checked and brought back in that repo, and one contract never spans two repos. |
| `test_b20261203_opencode_sandbox_escape.py` | — | T1 regression b20261203-opencode-sandbox-escape: opencode receives --dir and OPENCODE_PERMISSION denying external writes, and produce() rejects any write into the real repo outside the copy. |
| `test_b20261203_parallel_runs_not_escape.py` | `repo` | T1 regression b20261203-parallel-runs-not-escape: a commit, or another delegate run's bring(), while a worker runs is not that worker's sandbox escape; a real write outside the copy still is, and the copy is kept. |
| `test_catalog.py` | `unknown_models` | T0 the worker catalog: core/models.txt, core/workers.txt, core/agents/SPECS.md, core/tools/wos/levels and core/flows/craft/routing.md say one thing about which model is reached how, and a quota miss leaves the chain only for a while. |
| `test_critic.py` | — | T1 delegate critic: cross-vendor pre-bring() review, rejection retry, tamper detection, and fail-closed verdicts. |
| `test_critic_edges.py` | — | T1 delegate critic edges: diff truncation visibility, fail-closed outages, explicit auto-skip, and contract validation. |
| `test_delegate.py` | `fake_worker` | T1 delegate/ask: a spent quota or a broken call falls to the next model, the first verdict wins, none at all stops with every reason, and a debate never gives two roles to one vendor. Models faked. |
| `test_delegation.py` | — | T1 delegate contract: frontmatter parsing, read-only v0 guards, bounded context, and return cutting. |
| `test_produce.py` | — | T1 delegate produce: Artifact contracts restrict writes and publish checked changes after retries or escalation. |
| `test_score.py` | `log` | T1 delegate score: score failed routes and orchestrator verdicts from a temporary delegation log. |
<!-- routing:end -->
