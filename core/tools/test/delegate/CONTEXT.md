# delegate
> T1 unit tests for the delegate tool. Every model is faked: no network, no quota.

<!-- routing:start -->
## Routing

| File | Interface | API | Description |
|------|-----------|-----|-------------|
| [`test_b20261120_classify_reads_answer_as_quota.py`](test_b20261120_classify_reads_answer_as_quota.py) | [`test_b20261120_classify_reads_answer_as_quota.pyi`](test_b20261120_classify_reads_answer_as_quota.pyi) | — | T1 regression b20261120-classify-reads-answer-as-quota: a clean, long answer that talks about quota or login is an answer, not a spent quota. |
| [`test_b20261124_worker_outlives_caller.py`](test_b20261124_worker_outlives_caller.py) | [`test_b20261124_worker_outlives_caller.pyi`](test_b20261124_worker_outlives_caller.pyi) | `fake` | T1 regression b20261124-worker-outlives-caller: a worker and everything it spawned die with its caller or at its deadline, and no worker starts when the machine has no memory to give it. |
| [`test_b20261202_artifact_reaches_nested_repo.py`](test_b20261202_artifact_reaches_nested_repo.py) | [`test_b20261202_artifact_reaches_nested_repo.pyi`](test_b20261202_artifact_reaches_nested_repo.pyi) | `root` | T1 regression b20261202-artifact-nested-repo: an artifact whose write_paths sit in a nested repo is made, checked and brought back in that repo, and one contract never spans two repos. |
| [`test_catalog.py`](test_catalog.py) | [`test_catalog.pyi`](test_catalog.pyi) | `unknown_models` | T0 the worker catalog: core/models.txt, core/workers.txt, core/agents/SPECS.md, core/tools/wos/levels and core/flows/craft/routing.md say one thing about which model is reached how, and a quota miss leaves the chain only for a while. |
| [`test_delegate.py`](test_delegate.py) | [`test_delegate.pyi`](test_delegate.pyi) | — | T1 delegate/ask: a spent quota or a broken call falls to the next model, the first verdict wins, none at all stops with every reason, and a debate never gives two roles to one vendor. Models faked. |
| [`test_delegation.py`](test_delegation.py) | [`test_delegation.pyi`](test_delegation.pyi) | — | T1 delegate contract: a contract file reads as one frontmatter and its sections, a read-only v0 refuses what it cannot keep, context is inlined under its budget and pointed at above it, and a worker's return is read, flagged and cut without losing its fixed fields. |
| [`test_produce.py`](test_produce.py) | [`test_produce.pyi`](test_produce.pyi) | `root` | T1 delegate produce: Artifact contracts restrict writes and publish checked changes after retries or escalation. |
<!-- routing:end -->
