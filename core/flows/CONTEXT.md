# Flows
> Workflow protocols; each names the agents and steps to execute.

Frontmatter/DAG contract: `core/SCHEMA.md` · Template: `_template.md`.

## Rules that hold for every flow
- **Artifact is memory:** durable output goes on disk, never chat-only.
- **Delegate gathering, never synthesis:** subagents collect; the owning flow writes.
- **Fresh session reads one file:** relay step + single input artifact, never chat history.
- **Size is a signal:** split oversized steps; never raise the cap.
- **Loops are bounded:** require exit condition, numeric cap, and state change (`_template.md` § Execution Loops).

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
