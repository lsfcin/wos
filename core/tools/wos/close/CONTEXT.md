# close
> What a session close writes, and what it does with each artifact afterwards.

Imported by `../roundup` (explicit args, no shared shell state; `regenerate` receives pre-write `clean` flag). **Commits nothing**: outputs land in `outputs/state/`, never git (`core/hooks/git/SPECS.md` § Close).

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `agora.py` | `roadmaps`, `defined`, `has_agora`, `agora`, `issue_ids` | Read a repository's current ROADMAP priorities and check its handoff pointers. |
| `handoff.py` | `name_of`, `identity`, `records`, `started`, `transcript` | Repository handoffs: names and edit counts come from local records, never a model. |
| `report.py` | `marker`, `arm`, `missing`, `render`, `deliver` | The close report: what a session cost and what it left, shown to Lucas and never to the model. |
<!-- routing:end -->
