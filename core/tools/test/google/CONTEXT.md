# google
> T1 coverage for the Google-backed tools and the auth they share: what a person addresses must be what the API receives, and a dead token must hand back a runnable fix. No network.

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `test_docs.py` | `paragraph` | T1 docs: an index a document reports must still mean that place when the edit is applied. |
| `test_forms.py` | — | T1 forms: a form written as JSON must reach the API as the form that was written. |
| `test_gauth.py` | `accounts`, `consent` | T1 auth recovery: a dead Google token must hand Lucas a runnable fix, not a traceback. |
| `test_gmail.py` | `users`, `messages`, `list`, `get`, `execute` | T1 gmail: a search reaches read mail too, and `read` hands back the whole body, never the preview. No network. |
| `test_sheets.py` | `rng` | T1 sheets: a cell addressed the way a person reads it must reach the API as that same cell, and a format spec must change only what it names. |
| `test_slides.py` | — | T1 slides: the geometry a deck reports must be the geometry the write path accepts. |
| `test_write_approval.py` | `plan_state`, `plan`, `approve`, `gdrive` | T1 write approval: no write token loads unless Lucas approved, in a later turn, the exact plan it carries out. |
<!-- routing:end -->
