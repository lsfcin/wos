# slides
> Edit live Google Slides decks and build PowerPoint templates.

Use stable element IDs from `read` (or its raw `--json`) when writing with `apply`. `sample` clusters progressive animations into keyframes.
See [SPECS.md](SPECS.md) for auth, rendering, and layout or motion traps. Check `core/tools/test/google/test_slides.py`.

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
