# sheets
> Spreadsheets, read and edited in place. Provider leaf: `gsheets` (Google Sheets API).

```bash
core/run tools/sheets/gsheets list|read|set|append|new|format|apply --account <alias> ...
```

- `read` prints A1-addressed cells (`--formulas`, `--json` for raw grid).
- `set`/`append` take TSV as `USER_ENTERED` (pt-BR locale: `7,5` is numeric, `=MÉDIA(...)` is a formula).
- `apply` is the raw write boundary; `format` compiles A1-addressed JSON (`SPECS.md` § Format spec, plus auth split).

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
