# delegate
> Cross-vendor delegation through answer and artifact contracts.

Use `return: answer` for reads and `return: artifact` for writes. The isolated copy runs `checks` and returns only `write_paths` on success. On failure inspect the reported `kept:` copy.
Try free routes first. `--score` reads history and `--rate ROW -1` records failure. See [the harness spec](../../agents/SPECS.md) for panel usage and traps. Run `core/tools/test/delegate/` for contract changes.

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `ask` | — | hand a task to another vendor's model, falling to the next model when one gives no answer |
| `critic.py` | `needs_critic`, `critic_rows`, `critic_verdict`, `critic_prompt`, `critique` | cross-vendor pre-bring() review on the isolated sandbox copy: choose reviewers, parse strict verdicts, and verify the critic never mutates the copy or real tree. |
| `delegation.py` | `is_contract`, `sections`, `parse`, `validate`, `bundle` | the delegation contract as text: read one, refuse what this version cannot keep, build the worker's prompt from it, and read, flag and cut what came back. Pure: no call, no disk write. |
| `orchestration-ranking.md` | — | Prioritized synthesis of WOS measurements and external references for high-quality, low-quota-burn orchestration (<100k target / 130k hard). |
| `produce.py` | `caller_harness`, `ladder`, `produced`, `report` | the artifact mode: pick the route ladder, run each route in its own copy, hold it to the contract's checks, retry with the evidence, and hand the orchestrator a report instead of the files. |
| `roles.txt` | — | Worker roles and stable pre-prompts read by `core/tools/delegate/ask` (head prefix-cached per provider). |
| `sandbox.py` | `owner`, `make`, `snapshot`, `escaped`, `changed` | the isolated copy a writing worker runs in: make it, list what the worker changed, run the checks there, and bring back only what passed. |
| `score.py` | `rate`, `scoreboard` | record verdicts in the delegation log and summarize recent results by worker and work. |
<!-- routing:end -->
