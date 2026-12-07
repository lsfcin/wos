# norms
> Rules obeyed rather than enforced. One file each; `AGENTS.md`'s rule block is generated from them.

A norm that gains an automated checker becomes a hook (`../SCHEMA.md` § Vocabulary). Every byte here is paid on every session — write the rule, put rationale in `SPECS.md`. Published by `../hooks/routing/norms.py` in `../features.txt` order (switched-off norms are omitted from `AGENTS.md`).

<!-- routing:start -->
## Routing

| File | Description |
|------|-------------|
| `dogfood.md` | The workspace's own tools and flows get used, which is what makes them worth having. |
| `filesystem.md` | The filesystem is the source of truth; nothing is answered from memory or assumption. |
| `interview.md` | Doubt about intent is resolved by asking Lucas, never by guessing. |
| `language.md` | The most precise word wins and the simpler one breaks the tie; one idea gets one word. |
| `notify.md` | What Lucas must see lands in the last message of the turn, written in his language. |
| `reduce.md` | Growing needs Lucas's OK; edit over create, cut over keep, and delete done or weak work because git is history. |
| `secrets.md` | A credential or someone else's personal data never enters a versioned file; it lives in a gitignored segredos.env and the text carries the label. |
<!-- routing:end -->
