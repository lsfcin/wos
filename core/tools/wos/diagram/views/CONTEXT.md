# views
> One drawing per file: pure HTML renderers that compute nothing about the workspace.

Take data from `../diagram_data.py` or `../diagram_health.py` (never read files); export `render`/`legend` using `../diagram_page.py` classes (no `<style>`). Prefer position/length over colour (`core/refs/graphical-perception.yaml`); `diagram_fanin.py` keeps 3 candidates until Lucas picks.

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `diagram_fanin.py` | `render_graph`, `render_bars`, `legend` | The wiring fan-in: how many features one switch point carries, and which points carry the load. |
| `diagram_lifecycle.py` | `render`, `legend` | The lifecycle sequence: which features fire at which moment of a session, in the order they run. |
| `diagram_matrix.py` | `render`, `legend` | The enforcement matrix: every declared feature against every site that enforces it. |
| `diagram_overview.py` | `render` | The summary layer: the two questions answered before any detail arrives. |
| `diagram_routing.py` | `render`, `legend` | The routing tree: which directory routes to which, drawn from the auto-synced routing blocks. |
| `diagram_treemap.py` | `render`, `legend` | Folder mass: how much of the workspace each directory actually is, by tracked bytes. |
<!-- routing:end -->
