# trigger
> When a feature fires, read from the registrations rather than from where its file sits.

Split out of this directory's root on 2026-08-18, the day it landed: the root holds the law and its two entrypoint families, and two more modules there put it past the crowding signal.

[`trigger_law.py`](trigger_law.py) answers **when**, the fourth question beside what a file *is*, what a name *may be* and what is *switched on*. Its data files are declarations that already existed: a harness `settings.json`, the `pre-commit` dispatcher's own stage order, and the `SETUP.md` install step registering what must live outside this repo.

[`hook_reach.py`](hook_reach.py) is the walk — which file an entrypoint goes on to run. It is deliberately moment-free, which is what keeps the pair acyclic.

**A feature this cannot place is reported, never guessed.** That is the whole difference from the directory convention it replaced, which put the always-loaded norms at *on save* because the file generating them runs then.

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `hook_reach.py` | `target`, `chain`, `code`, `index`, `reaches` | Which files a hook ENTRYPOINT actually reaches. The sibling of hook_input.py one level up: that one parses what comes INTO a hook, this one says what a hook goes on to RUN. |
| `hooktime.py` | `commands`, `timed`, `floor`, `main` | What the enforcement layer COSTS when it fires, in seconds, read from the registrations rather than from a hardcoded list. Usage: core/run hooks/trigger/hooktime.py [--reps N] [--config PATH]. No network, no model. |
| `trigger_law.py` | `ordered`, `registrations`, `sites`, `moments_of` | WHEN it fires — fourth law module: reads declared registrations to say when each live feature runs. |
<!-- routing:end -->
