# session
> The instruments: what a session costs, what fills its window, and what a read was served.

Mirrors `core/tools/wos/session/`. Zero-token, no network; synthetic transcript fixtures only (never reads real transcripts).

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `test_b20260905_the_cost_line_prices_every_session_at_opus_rates.py` | `response`, `project` | b20260905 regression — the cost line believes the model stamp only when the record proves it. |
| `test_context.py` | `turn`, `result`, `use`, `transcript` | T1 the context instrument (core/hooks/SPECS.md): what fills the window, attributed from the transcript. |
| `test_reads.py` | `transcript`, `read_pair` | T1 the read instrument: a Read costs what it was SERVED, and a stub is not a source. |
| `test_trace.py` | `response`, `spawn`, `call`, `project` | T1 the trace instrument: who a session spawned, where its clock went, and what came back loudest. |
| `test_usage.py` | `response`, `text`, `thinking`, `project` | T1 the cost instrument: what counts as one turn, and which half of output is re-read. |
<!-- routing:end -->
