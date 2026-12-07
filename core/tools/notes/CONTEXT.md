# notes
> Pages and note databases, read as navigable text. Provider leaf: `notion` (Notion REST API).

```bash
core/run tools/notes/notion auth|whoami|list|read|search|apply|text --account personal ...
```

- **`apply` is atomic-validated** (builds all calls before sending); **`text`** rewrites one block from `**bold**` / `[label](url)` (use named links, never bare `mention/link_preview`).
- **`read` prints block ids** (stable handles — no index shifting like `gdocs`; order matters only between `append`s).
- **Traps:** 404 usually means page not shared with the integration ([my-integrations](https://www.notion.so/my-integrations)); Notion has no read/write token split; `VERSION` in `notion_core.py` pins the API contract. Auth/family protocol: `../SPECS.md`.

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `SPECS.md` | — | Notion API gotchas and the auth mechanics specific to this tool. |
| `notion` | — | Notion CLI: auth, whoami, list, search, read, apply, text |
| `notion_auth.py` | `AuthMissing`, `NotShared`, `config_dir`, `token_path`, `save_token` | Notion's integration-token store, and the instructions a failure prints |
| `notion_core.py` | `ApiRefused`, `normalize_id`, `url`, `request`, `paged` | Notion REST boundary (workspace-agnostic) for Core/tools/notes/notion |
| `notion_lines.py` | `run`, `runs`, `paragraph` | compact text (**bold**, [label](url)) to the rich_text runs Notion stores |
| `notion_outline.py` | `rich_text`, `block_text`, `marker`, `prop_value`, `title_of` | a page as navigable text: block ids, structure, and the words on them |
| `notion_write.py` | `OpRefused`, `plan`, `apply`, `load`, `text_op` | the three writes the Notion API has, planned in full before any one is sent |
<!-- routing:end -->
