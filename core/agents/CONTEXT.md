# Agents
> Agent definitions; load as system prompt to spawn a specialist worker.

Pass file contents as the worker's system prompt. Cross-harness delegation: `SPECS.md`; roster: `core/workers.txt`. Pipeline order: `researcher` → `writer` → `verifier` → `reviewer`.

<!-- routing:start -->
## Routing

| File | Description |
|------|-------------|
| `SPECS.md` | How a worker runs on another harness, and the traps each call has. |
| `_template.md` | One line — what evidence or output this worker produces. |
| `lead.md` | Orchestrates research workflows; plans tasks, delegates to worker agents, synthesizes results. |
| `montador.md` | Cut what a talk does not need and fix its flow — proposes, never destroys: a per-slide cut list, and skips on a copy. |
| `researcher.md` | Gather primary evidence across papers, web sources, repos, docs, and local artifacts. |
| `reviewer.md` | Simulate a tough but constructive AI research peer reviewer with inline annotations. |
| `verifier.md` | Post-process a draft to add inline citations and verify every source URL. |
| `writer.md` | Turn research notes into clear, structured briefs and drafts. |
<!-- routing:end -->
