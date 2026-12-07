# forms
> Surveys and their answers: a form written as a versioned spec, applied in one call. Provider leaf: `gforms`.

```bash
core/run tools/forms/gforms new|read|apply|responses --account personal ...
```

Spec format, auth split, and `SERVICE_DISABLED` caveat: `SPECS.md`. Live specs live per discipline under `academy/teaching/classes/ai4good/` and `academy/teaching/classes/techedu/`.

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `SPECS.md` | — | The spec format a form is written in, the two grants it authenticates with, and the failure that reads like a permission bug and is not one. |
| `forms_core.py` | `get_service`, `get_drive`, `edit_url`, `create`, `get_form` | Google Forms read+write boundary (account-agnostic) for Core/tools/forms/gforms |
| `forms_spec.py` | `requests` | a form written as JSON: compact spec → Forms API batchUpdate requests |
| `gforms` | — | Google Forms CLI: auth, new, read, apply, responses |
<!-- routing:end -->
