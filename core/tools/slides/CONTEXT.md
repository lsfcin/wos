# slides
> Presentations, read and edited in place. Provider leaf: `gslides` (Google Slides API); `pptx` builds the masters and layouts the API cannot.

```bash
core/run tools/slides/gslides list  --account personal --name "AI4Good"
core/run tools/slides/gslides read  --account personal <presentation_id>     # deck as navigable text
core/run tools/slides/gslides stats --account personal <presentation_id>     # style in numbers + archetype of each slide
core/run tools/slides/gslides lint  --account personal <presentation_id>     # small text, off the slide, over the template, off the footer line
core/run tools/slides/gslides new   --account personal "Aula 3"
core/run tools/slides/gslides text  --account personal --slide <slide_id> <presentation_id> "título"
core/run tools/slides/gslides preview --account personal --sheet <presentation_id>   # slide PNGs + 20-per-image contact sheets
core/run tools/slides/gslides apply --account personal <presentation_id> requests.json
core/run tools/slides/gslides export <url_or_id> --format pdf                # public export fallback without OAuth
core/run tools/slides/gslides sample <url_id_or_pdf> --out dir --max-samples 25 # keyframe visual clustering
core/run tools/slides/pptx template spec.json --out t.pptx                     # one master per section colour, same layouts in each
core/run tools/slides/pptx lint deck.pptx --fonts "Atkinson Hyperlegible Next" Anton   # Morph pairs, effect timing, the 1/3 rule, text size
core/run tools/slides/pptx flatten deck.pptx --out flat.pptx                   # one slide per click: the PDF reads as a flipbook
core/run tools/files/gdrive put --account personal --slides --name "template" t.pptx   # ...converted into Google Slides
```

**`read` prints element ids on purpose** — they are exactly what a `batchUpdate` request needs, so reading a deck hands back the handles for editing it, no second raw-JSON fetch.

**`sample` clusters progressive animations and outputs key slides** — inspect visual diagrams without saturating model context.

**`apply` is the real boundary; the other write commands are conveniences over it.** The Slides API is itself a list of typed requests, so the CLI wraps that list rather than inventing a DSL that would go stale the moment Google adds a request type. `--json` on `read` gives the input side of the same shape.

Two auth grants (same split as [`../files/`](../files/CONTEXT.md)), the rendering facts the API doesn't document, per-frame motion via `batchUpdate`, and why Slidev is gone: all in [`SPECS.md`](SPECS.md).

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `SPECS.md` | — | What the API actually returns, learned the expensive way — read alongside `CONTEXT.md`. |
| `deck_sample.py` | `parse_slide_target`, `download_public_export`, `render_pages`, `extract_slide_texts`, `clean_slide_lines` | Ingestion, progressive clustering and visual sampling for slide decks |
| `gslides` | — | Google Slides CLI: auth, list, read, stats, lint, new, add, text, apply, preview, export, sample |
| `pptx` | — | a slide template as real masters and layouts; lint a deck's motion and text; flatten every click into a slide for the PDF |
| `pptx_check.py` | `budget`, `lint`, `flatten` | motion read back from a .pptx: lint what a room or a PDF would get wrong, and flatten every click into its own slide |
| `pptx_layouts.py` | `section`, `split`, `content`, `statement`, `number` | every layout kind the template generator knows, as geometry over the shape primitives |
| `pptx_masters.py` | `build`, `summary` | a .pptx with one master per section colour, each carrying the same layouts |
| `pptx_motion.py` | `q`, `transition`, `morph_key`, `appear`, `fade_in` | motion a .pptx carries and a PDF cannot: transitions, click-timed effects, slide links |
| `pptx_shapes.py` | `box`, `placeholder`, `text`, `layout` | the DrawingML a layout is made of: a filled box, a placeholder, a fixed line of text |
| `pptx_theme.py` | `slots`, `rewrite` | one theme per section: the stock theme with its colour slots and fonts rewritten |
| `slides_core.py` | `get_service`, `get_presentation`, `list_presentations`, `create`, `apply` | Google Slides read+write boundary (account-agnostic) for Core/tools/slides/gslides |
| `slides_geom.py` | `rotation_deg`, `eff_scale`, `compose_transforms`, `bounds` | Google Slides transform algebra: rotation, effective scale, composition, bounds |
| `slides_outline.py` | `element_text`, `kind`, `outline` | a deck as navigable text: slide index, element ids, and the words on them |
| `slides_style.py` | `runs`, `archetype`, `stats`, `lint` | a deck's style read back from its JSON: statistics, the archetype of each slide, and lint |
<!-- routing:end -->
