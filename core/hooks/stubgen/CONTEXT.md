# stubgen
> Paper templates, LaTeX label/bib checks, and the LOD interface spec.

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `SPECS.md` | — | Which read interface each language gets on demand, paper checks, and how to lift the size cap while you work. |
| `paper-template.py` | `apply_template`, `main` | Initialize or adapt an `academy/papers/<name>/` directory (`new` | `adapt`). |
| `tex-interface-gen.py` | `check_relationships`, `regenerate_labels`, `bib_check`, `main` | Regenerate labels.md and run bib/review checks (LaTeX LOD is on-demand). |
| `tex_interface_parser.py` | `line_of`, `extract_braced`, `extract_caption`, `first_prose_snippet`, `find_paper_root` | LaTeX source parser for tex-interface-gen.py. Extracts structure, equations, floats, citations, labels, and inputs. |
<!-- routing:end -->
