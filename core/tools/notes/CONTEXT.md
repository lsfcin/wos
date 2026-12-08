# notes
> Read and edit Notion pages and databases by block.

`apply` validates all calls before sending. Use stable block IDs from `read`, preserve append order, and use named Markdown links in `text`.
See [SPECS.md](SPECS.md) for misleading 404s, grants, and API version pinning. Check `core/tools/test/test_notion_write.py`.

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
