# dashboard
> The checks that are about the REPORT rather than about the tree: what a list may claim, and
> what the count was last time.

Split from [`../`](../CONTEXT.md) 2026-08-25, when the parent passed the hard file cap. The boundary is the one [`core/hooks/entropy/dashboard/`](../../../../../hooks/entropy/dashboard/CONTEXT.md) already uses next door: every check in `core/hooks/entropy/` answers one question about the tree, and these modules ask all of them and render the answer. A test of the rendering belongs with the rendering.

**A list reports its own repo and nothing else** (ruled 2026-09-04). The root used to sum every nested project into a table it committed, and those projects are repos its git ignores — so the number described a disk, and the clone without them read the same commit as red. The report and its trend history live in this machine's `outputs/state/`, never in git (2026-11-19).

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `test_b9_dry_run.py` | — | B9 regression — a verification run is not a write. |
| `test_entropy_trend.py` | — | T0 entropy trend (entropy_trend.py): header baseline over a rolling window instead of bare counts. |
| `test_report_shape.py` | `report` | T0 what the report shows, and what it stays quiet about: a clean check is a table row, never a section. |
<!-- routing:end -->
