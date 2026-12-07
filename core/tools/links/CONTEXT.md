# links
> A link gets a name a room can be told out loud. Provider leaf: `cfpages` (Cloudflare Pages).

```bash
core/run tools/links/cfpages add|find|rm|build|check|publish|pull|secrets ...
```

Use sayable short names (`ai4good/setup`, `rva-chico`), never random codes. Query `links.txt` with `find` (never read whole). `gforms`/`gslides`/`gdocs new` and `gdrive share` accept `--short-name` (`../short_name.py`). Grammar & refusal rules: `SPECS.md`.

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `SPECS.md` | — | Why the redirect is Cloudflare's and not GitHub's, why a private folder gets no short name, and what makes a map that grows forever stay cheap. |
| `cfpages` | — | named short links: add, find, rm, build, check; publish a course page |
| `links.txt` | — | Every short link this workspace hands out: the short name someone is told out loud, and where it really goes. Read by core/tools/links/links_core.py; published as _redirects by `cfpages build`. |
| `links_core.py` | `base`, `Refused`, `load`, `preamble`, `save` | the short name map read+write boundary, and the redirect file it emits, for links/cfpages |
| `pages.py` | `Refused`, `resolve_page`, `mirror_of`, `redraw`, `mirror` | a course page and its artefacts mirrored into the publish repo and pushed, in one call, for links/cfpages |
<!-- routing:end -->
