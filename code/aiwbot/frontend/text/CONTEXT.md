# text
> Agent markdown becomes Telegram HTML: blocks, inline spans, tables, and chunks that never break a tag.
> spec: ../SPECS.md

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `__init__.py` | — | **facade** — facade: agent markdown becomes Telegram HTML. Import text only through here. |
| `format.py` | `relative_time`, `plain`, `clip_chars`, `title_words`, `title_from_prompt` | pure text formatting: markdown/tables -> Telegram HTML, session headers. No I/O. |
| `htmlsplit.py` | `split_html`, `strip_tags` | split Telegram HTML into sendable chunks without ever breaking a tag. |
| `inline.py` | `convert` | markdown inline spans -> Telegram HTML (bold, strike, code, links, italic). |
| `markdown.py` | `stable_prefix`, `format_body` | agent markdown -> Telegram HTML: block level (fences, tables, headings, lists). |
| `table.py` | `is_row`, `is_separator`, `render` | pipe-tables -> Telegram row blocks: rows become labelled text, never a <pre> box. |
<!-- routing:end -->
