# dashboard
> The entropy report: running every check over one repo, and what the findings look like.

Checks stay in `../` (the commit gate imports them directly). One repo per run (default: workspace; `--repo <path>` for another; projects list: `PROJECTS.md`). `/roundup` updates the `entropy:` block of `ISSUES.md`; ceilings live in `core/tools/test/workspace/ceilings/test_corpus_ceiling.py`.

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `entropy-dashboard.py` | `collect`, `main` | The entropy dashboard. Runs every Level 0 check over ONE repo — this one, or the `--repo` named — and writes one generated report, so agents and Lucas read a pre-computed file instead of re-scanning the tree. Zero-token, no LLM. |
| `entropy_report.py` | `render` | The entropy report: what the dashboard's findings look like on the page. |
| `entropy_trend.py` | `record`, `baseline`, `format_trend` | The dashboard's own history: one `date<TAB>count` line per run, in this machine's state. |
<!-- routing:end -->
