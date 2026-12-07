# dashboard
> The checks that are about the REPORT rather than about the tree: what a list may claim, and
> what the count was last time.

Each repo reports only itself (never sums ignored nested repos); reports and trends live in `outputs/state/`, never git.

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `test_b9_dry_run.py` | — | B9 regression — a verification run is not a write. |
| `test_entropy_trend.py` | — | T0 entropy trend (entropy_trend.py): header baseline over a rolling window instead of bare counts. |
| `test_report_shape.py` | `report` | T0 what the report shows, and what it stays quiet about: a clean check is a table row, never a section. |
<!-- routing:end -->
