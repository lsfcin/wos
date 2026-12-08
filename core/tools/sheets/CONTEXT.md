# sheets
> Spreadsheets read and edited in place. Provider leaf: `gsheets` (Google Sheets API).

CLI: `core/run tools/sheets/gsheets list|read|set|append|new|format|apply --account <alias> ...`
`read` prints A1 cells (`--formulas`/`--json`); `set`/`append` take `USER_ENTERED` TSV (pt-BR locale: `7,5`, `=MÉDIA(...)`); `apply` is the raw write boundary and `format` compiles JSON (`SPECS.md` § Format spec + auth split).

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `SPECS.md` | — | sheets — specs |
| `gsheets` | — | Google Sheets CLI: auth, list, read, set, append, new, format, apply |
| `sheets_a1.py` | `col_index`, `col_letters`, `split_a1`, `quote`, `grid_range` | a sheet's cells addressed as people write them: A1 ranges ↔ GridRange, TSV ↔ values, hex ↔ colour |
| `sheets_core.py` | `get_service`, `edit_url`, `list_spreadsheets`, `tabs`, `get_values` | Google Sheets read+write boundary (account-agnostic) for core/tools/sheets/gsheets |
| `sheets_spec.py` | `condition`, `requests` | a sheet's look written as JSON: a format spec (style, borders, sizes, conditional rules, validation) → Sheets API batchUpdate requests |
<!-- routing:end -->
