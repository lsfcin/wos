# diagram
> Workspace drawn from its own declarations: one generated HTML picture, zero tokens, no model.

CLI: `core/run tools/wos/diagram/architecture [--check | --out /tmp/x.html]` (writes `ARCHITECTURE.html`; `/roundup` regenerates on close).
**Invariants:** nothing inferred/hand-drawn; fail-loud on partial routing parses; deterministic (no timestamps/SHAs); workspace-only.

<!-- routing:start -->
## Routing

| Subdirectory | Description |
|--------------|-------------|
| `views/` | One drawing per file: pure HTML renderers that compute nothing about the workspace. |

| File | API | Description |
|------|-----|-------------|
| `architecture` | — | draw the workspace as it is (enforcement matrix, routing tree, folder mass) into one self-contained ARCHITECTURE.html; --check exits 1 when the committed file is stale |
| `diagram_data.py` | `area_of`, `trigger_of`, `lifecycle`, `features`, `matrix` | The canonical data behind ARCHITECTURE.html: what the workspace declares, what contains what, and how much of it there is. |
| `diagram_footer.py` | `render` | The page's honesty block: what this picture covered, what it inferred, and where to change it. |
| `diagram_health.py` | `harness_owned`, `orphans`, `by_layer`, `findings`, `detail` | What the workspace's declarations say about its HEALTH, as opposed to its contents. |
| `diagram_page.py` | `render` | Single self-contained HTML output for the workspace drawings — no external scripts or assets. |
<!-- routing:end -->
