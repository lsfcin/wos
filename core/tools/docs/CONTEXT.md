# docs
> Edit live Google Docs and fill local Word forms.

Read [SPECS.md](SPECS.md) before choosing a Markdown round trip or an indexed batch. It covers comment anchors, safe edit ordering, revisions, auth, and Word form traps.
Test Google Docs changes with `core/tools/test/google/test_docs.py`.

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `SPECS.md` | — | What the Docs API actually returns, and how a .docx form is filled without it — learned the expensive way; read alongside `CONTEXT.md`. |
| `docs_core.py` | `IndexOrderError`, `get_service`, `get_document`, `create`, `request_index` | Google Docs read+write boundary (account-agnostic) for Core/tools/docs/gdocs |
| `docs_drive.py` | `list_documents`, `export_md`, `push_md`, `create_from_md`, `comments` | the half of a Google Doc that the Docs API cannot reach: listing, markdown, comments |
| `docs_outline.py` | `paragraph_text`, `style`, `outline` | a document as navigable text: body indices, structure, and the words on them |
| `docx` | — | fill a labelled .docx form table from JSON keeping its formatting, read one back to JSON, or print body text with list numbers |
| `docx_template.py` | `uniq_cells`, `match_label`, `set_font`, `fill_cell`, `from_template` | fill a labelled .docx form table keeping its formatting, and read it back the same way |
| `gdocs` | — | Google Docs CLI: auth, list, read, new, push, apply, text, replace, comments |
<!-- routing:end -->
