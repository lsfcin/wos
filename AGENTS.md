# Workspace Root
> Canonical workspace entrypoint. Read before any task.

<!-- norms:start -->
- FILESYSTEM = source of truth. No memory, no assumptions.
- **PROVIDER-AGNOSTIC STORAGE**: the workspace owns its state, never a harness; if it insists, symlink the path into WOS.
- NAME HANDED-OUT LINKS (`core/run tools/links/cfpages` or `--short-name`; targets in [`core/tools/links/links.txt`](core/tools/links/links.txt), quote short link only); cite external pages by original URL.
- **SECRETS STAY OUT OF GIT**: passwords, tokens, CPF/CNPJ go in a gitignored `<subtree>/segredos.env`; the text keeps the label.
- IMPROVE WOS after every task; if unfeasible now, file defects in that repo's `ISSUES.md` and work in `ROADMAP.md` tagged `[src: agent YYYY-MM-DD]`. Never write to `brain/INBOX.md`.
- DON'T ASSUME: ask Lucas on intent/design (be opinionated; he decides). Costly choices: panel via `delegate/ask` (other vendor/medium) beside each option; minor: decide and say "minha leitura". Put approvals and key questions in the final message (never popup `preview` alone). Hard-to-picture UI choices: ship options behind one switch ("peca por excesso").
- EXPAND ACRONYMS on first use. Aliases: [`core/SCHEMA.md`](core/SCHEMA.md) § Vocabulary.
- PLAIN WORD OVER JARGON: most precise wins, simpler breaks ties. ONE IDEA, ONE WORD — log renames in [`core/SCHEMA.md`](core/SCHEMA.md) § Retired tokens. Chat with Lucas in PT-BR; files keep their tree's language.
- EDIT > CREATE: improve existing files, except prototypes. Preserve others' docs (use a separate file unless Lucas authorizes); Lucas-authored docs may be edited directly.
- CUT FILES OVER CAP (lines AND chars; reflowing is not cutting). `TYPE-<name>.md` siblings need Lucas's OK.
- SYMMETRY IS A CORE VALUE, semantic and structural. When you find an asymmetry, write it down.
- **DONE WORK IS DELETED. GIT IS THE HISTORY.** No strikethrough, no annotated dead items.
- USE OUR TOOLS: prefer WOS skills (fold reusable provider guidance into WOS). Multi-step work: weigh `core/run tools/delegate/ask` (bounded contract, `checks`, `--score`, free first, `--rate -1` on failure) or native subagents (≤2, no waves, cheapest `core/levels.txt` level; pass routing paths and policies in their prompt — no auto-injected `CONTEXT.md`).
- REDUCING IS THE WAY: improve by cutting; growing needs Lucas's OK. Cut where lines are READ (`core/run tools/wos/session/reads`). Delete weak features whole (+1 rejection note in `SPECS.md`); keep open variants until Lucas picks.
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
