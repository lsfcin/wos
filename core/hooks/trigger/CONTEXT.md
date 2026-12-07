# trigger
> When a feature fires, read from the registrations rather than from where its file sits.

`trigger_law.py` resolves **when** from real registrations (`settings.json`, `pre-commit` stage order, `SETUP.md`); `hook_reach.py` walks entrypoint reachability (moment-free to stay acyclic). Unplaceable features are reported, never guessed.

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `hook_reach.py` | `target`, `chain`, `code`, `index`, `reaches` | Which files a hook ENTRYPOINT actually reaches. The sibling of hook_input.py one level up: that one parses what comes INTO a hook, this one says what a hook goes on to RUN. |
| `hooktime.py` | `commands`, `timed`, `floor`, `main` | What the enforcement layer COSTS when it fires, in seconds, read from the registrations rather than from a hardcoded list. Usage: core/run hooks/trigger/hooktime.py [--reps N] [--config PATH]. No network, no model. |
| `trigger_law.py` | `ordered`, `registrations`, `sites`, `moments_of` | WHEN it fires — fourth law module: reads declared registrations to say when each live feature runs. |
<!-- routing:end -->
