# Workspace Root
> Canonical workspace entrypoint. Read before any task.

<!-- norms:start -->
- FILESYSTEM = source of truth. No memory, no assumptions.
- **PROVIDER-AGNOSTIC STORAGE**: the workspace owns its state, never a harness; if it insists, symlink the path into WIS.
- NAME OUR HANDED-OUT LINKS (`core/run tools/links/cfpages` or `--short-name`); cite external pages by original URL. Targets live in [`core/tools/links/links.txt`](core/tools/links/links.txt); docs quote the short link only.
- **SECRETS STAY OUT OF GIT**: passwords, tokens, CPF/CNPJ go in a gitignored `<subtree>/segredos.env`; the text keeps the label.
- IMPROVE WOS: after a task, step back and refine structure. Unfeasible now? File defects in that repo's `ISSUES.md` and work in its `ROADMAP.md`, tagged `[src: agent YYYY-MM-DD]`. `brain/INBOX.md` is Lucas's capture, never an agent's.
- DON'T ASSUME: ask Lucas on intent and design choices (be an opinionated expert; he decides). Costly or hard-to-reverse choices: run a panel via `delegate/ask` (other vendor, or `medium`) and put its verdict beside each option; minor choices: skip and say "minha leitura". Put approvals and crucial questions in the turn's last message, never rely on a popup `preview` alone. Visual/UI choices hard to picture in prose: build every option behind one switch (default unchanged) so he tests and picks ("peca por excesso").
- EXPAND ACRONYMS on first use. Aliases: [`core/SCHEMA.md`](core/SCHEMA.md) § Vocabulary.
- PLAIN WORD OVER JARGON: most precise wins, simpler breaks ties; keep a word only if cutting it hurts the sentence. ONE IDEA, ONE WORD — record replacements in [`core/SCHEMA.md`](core/SCHEMA.md) § Retired tokens. Chat with Lucas in PT-BR; files keep their tree's language.
- EDIT > CREATE: improve existing files, except prototypes. Preserve others' docs (use a separate file unless Lucas authorizes); Lucas-authored docs may be edited directly.
- A FILE OVER THE CAP IS CUT, NOT SPLIT — `TYPE-<name>.md` siblings need Lucas's explicit OK. Reflowing is not cutting: files are capped in both lines AND chars, so only deleting satisfies both.
- SYMMETRY IS A CORE VALUE, semantic and structural. When you find an asymmetry, write it down.
- **DONE WORK IS DELETED. GIT IS THE HISTORY.** No strikethrough, no annotated dead items.
- USE OUR TOOLS: use WOS skills (fold reusable provider-skill guidance into WOS). Multi-step work: weigh `core/run tools/delegate/ask` (bounded contract, `checks`, short report, background task) or native subagents (≤2 at once, no waves, cheapest `core/levels.txt` level). Pick by `ask --score`, try free on cheap steps, rate −1 with a reason (`ask --rate`), and fix root cause, contract, or route.
- REDUCING IS THE WAY: improve by cutting; growing the workspace needs Lucas's OK first. Cut where lines are READ (`core/run tools/wos/session/reads`), not where they sit. Delete weak features whole with one rejection note in `SPECS.md`; keep open variants until Lucas picks.
<!-- norms:end -->

Git flow/lock (`core/hooks/git/lock.py`): [`core/hooks/git/SPECS.md`](core/hooks/git/SPECS.md).
Hooks/shims: [`core/hooks/SPECS.md`](core/hooks/SPECS.md) · Toolchain: [SETUP.md](SETUP.md).
Intent: [`ROADMAP.md`](ROADMAP.md) · Known defects/checks: [`ISSUES.md`](ISSUES.md).

<!-- routing:start -->
## Routing

| Subdirectory | Description |
|--------------|-------------|
| [`code/`](code/CONTEXT.md) | Software projects developed under this workspace |
| [`core/`](core/CONTEXT.md) | Agent library: skills, agents, prompts, flows, tools. Provider-agnostic. |
<!-- routing:end -->
