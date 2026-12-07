# stubgen — Specs
> Which read interface each language gets on demand, paper checks, and how to lift the size cap while you work.

Companion to [`CONTEXT.md`](CONTEXT.md). Reading interfaces moved out of disk-generated stubs into on-demand pure-Python extractors under [`../read/`](../read/CONTEXT.md); this directory keeps LaTeX `labels.md`/bib checks and paper templates.

## On-demand Level-of-Detail (LOD) interfaces

All reading interfaces are **ephemeral caches in `scratch_root()/wos-lod/`** keyed by `path:mtime_ns:size` and rewritten transparently on the first unbounded `Read` (`core/hooks/read/pre-read.py` + `md-read-lod.py`). No `.pyi`, `.d.ts`, `.dart.api`, or `.texif` is generated on save or commit.

| Language / Type | Extractor | What it surfaces |
|---|---|---|
| Python (`.py`) | `code_lod.py` (`ast.parse`) | Header `#`, compact imports, constants, decorators, signatures, `# L-ranges`, docstring or `#` comment above def |
| JS / TS (`.js`, `.ts`, `.tsx`, `.jsx`) | `lod_extractors.py` | Header `//`, imports, compact `interface`/`type`/`enum`, object keys, functions/classes/methods, `// L-ranges`, JSDoc/`//` above def |
| Dart (`.dart`) | `lod_extractors.py` | Header `//`, imports, classes (incl. `_State`), collapsed constructors, `final`/`const`, `@override` methods, `// L-ranges`, `///` docs |
| LaTeX (`.tex`) | `lod_extractors.py` + `tex_interface_parser.py` | Header `%`, `\title`/abstract, sections/frames with `L-ranges` + snippets, equations, floats, macros, inputs, cites, TODOs |
| CSV / TSV (`.csv`, `.tsv`) | `lod_tabular.py` (streaming) | Row/col counts, `#` or optional `.csvif`/`.tsvif` `description:`, inferred types, 3 head + 2 tail rows (>50 KB blocks unbounded `full`) |
| Markdown (`.md`, `≥150L` or `≥6 KB`) | `md_lod.py` | YAML frontmatter metadata, headings/items/pages with `L-ranges` + leads (>50 KB blocks unbounded `full`) |

Non-code binary images still use `core/tools/assets/inspect` for `.imgif` twins; optional `.csvif`/`.tsvif` descriptions are read if present.

## Lifting the size cap while you work

**Edit `BLOCK_LINES` in [`../limits.env`](../limits.env), do the operation, revert.** Both `checks/size-gate.py` and `checks/line_counts.py` read it immediately, so there is no second switch and no per-file exemption to forget to remove.
