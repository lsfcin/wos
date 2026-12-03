# paper
> Academic sources and text: search papers, extract text, annotate, check terminology.

<!-- routing:start -->
## Routing

| File | Interface | API | Description |
|------|-----------|-----|-------------|
| [`annotate`](annotate) | — | — | persistent paper annotation store keyed by arXiv ID, DOI, or URL; returns JSON |
| [`openalex.py`](openalex.py) | [`openalex.pyi`](openalex.pyi) | `get`, `short`, `rank_by_name`, `profile`, `authors_on` | openalex.py — who a researcher is and who works on a topic, from OpenAlex (Lattes refuses machines) |
| [`papers`](papers) | — | — | search academic papers via arXiv (default) or Semantic Scholar (--ss, reports venue + peer_reviewed); returns JSON |
| [`parse`](parse) | — | — | extract readable text or markdown from DOCX, PPTX, HTML, or plain text files; a PDF is refused toward core/run tools/pdf/docling |
| [`perfil`](perfil) | — | — | researcher profile (ORCID, institutions, topics, recent works) or who publishes on a topic, from OpenAlex; returns JSON |
| [`terms`](terms) | — | — | scan .tex files for terminology inconsistencies defined in terms.yaml |
<!-- routing:end -->
