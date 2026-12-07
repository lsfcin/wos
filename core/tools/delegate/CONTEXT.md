# delegate
> Hand a task to another vendor's model through one contract: `return: answer` reads, `return: artifact` writes in an isolated copy held to checks. Leaf: `ask`; routes from `core/workers.txt`.

`core/run tools/delegate/ask <contract.md>` (YAML frontmatter: `goal, work, role, read_paths, write_paths, checks, attempt, return` + `## Context`). Free routes first; `--score` shows history; `--rate -1` logs failures. Panel: `ask --out outputs/<topic>-panel.md prompt.md`. Artifact mode runs `checks` in an isolated copy (`sandbox.py`), brings back only `write_paths`, and returns a report (`produce.py`; failed runs name `kept:` copy to inspect/delete). Log: `core/state/delegations.tsv`. Traps: `core/agents/SPECS.md`.

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `ask` | — | hand a task to another vendor's model, falling to the next model when one gives no answer |
| `delegation.py` | `is_contract`, `sections`, `parse`, `validate`, `bundle` | the delegation contract as text: read one, refuse what this version cannot keep, build the worker's prompt from it, and read, flag and cut what came back. Pure: no call, no disk write. |
| `produce.py` | `ladder`, `produced`, `report` | the artifact mode: pick the route ladder, run each route in its own copy, hold it to the contract's checks, retry with the evidence, and hand the orchestrator a report instead of the files. |
| `rank.py` | `norm`, `index`, `match`, `rank`, `short` | rank candidate models by the Artificial Analysis Intelligence Index, with a 24 h cache of the free API answer. |
| `roles.txt` | — | Worker roles and stable pre-prompts read by `core/tools/delegate/ask` (head prefix-cached per provider). |
| `sandbox.py` | `owner`, `make`, `snapshot`, `escaped`, `changed` | the isolated copy a writing worker runs in: make it, list what the worker changed, run the checks there, and bring back only what passed. |
| `score.py` | `rate`, `scoreboard` | record verdicts in the delegation log and summarize recent results by worker and work. |
<!-- routing:end -->
