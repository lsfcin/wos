# Flows
> Workflow protocols that name the agents and steps to execute.

Keep synthesis with the owning flow and artifacts on disk. A fresh session reads the relay step and a single input artifact. Split oversized steps within the cap.
Use [the flow contract](../SCHEMA-layers.md#composition-and-cycles) and [the template](./_template.md#execution-loops) for DAGs and loop guards. Check with `core/run tools/wos/sync-skills --check`.

<!-- routing:start -->
## Routing

| Subdirectory | Description |
|--------------|-------------|
| `craft/` | The engineering cluster owned by the `craft` skill — build work in file-relayed loops. Invoked as `/craft`. |
| `research/` | Research-workflow protocols owned by the `research` skill. Invoked as `research <verb>` — filename = command tail. |

| File | Description |
|------|-------------|
| `_template.md` | One line — what durable artifact this flow produces. |
| `mechanism-search.md` | Systematic search for social mechanisms (individual motive → collective effect) against a quantified ralo — forced-diversity generation, deliberative human filter, output ready for a test-to-kill pilot. |
<!-- routing:end -->
