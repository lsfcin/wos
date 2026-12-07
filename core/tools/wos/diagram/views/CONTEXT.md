# views
> One drawing per file. A view renders data it is handed and computes nothing about the workspace.

Pure HTML renderers: take values from `../diagram_data.py` or `../diagram_health.py`, never read files directly. Export `render(...)` and `legend(...)` using class names from `../diagram_page.py` (no `<style>` blocks). Prefer position/length over colour/density (`core/refs/graphical-perception.yaml`). Exception: `diagram_fanin.py` holds 3 candidate shapes until Lucas picks.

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
