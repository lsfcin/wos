# Workspace Root
> Canonical workspace entrypoint. Read before any task.

<!-- norms:start -->
- FILESYSTEM = source of truth. No memory, no assumptions.
- **SECRETS STAY OUT OF GIT**: passwords, tokens, CPF/CNPJ go in a gitignored `<subtree>/segredos.env`; the text keeps the label.
- DON'T ASSUME: ask Lucas on intent/design (be opinionated; he decides); minor choices: decide and say "minha leitura". Costly choices: panel via `delegate/ask` (other vendor/medium). Put approvals and key questions in the final message.
- LANGUAGE: chat with Lucas in PT-BR; files keep their tree's language. Plain, precise words; one idea, one word (`core/SCHEMA.md` § Retired tokens).
- **REDUCE, EDIT, DELETE**: growing needs Lucas's OK; improve by cutting. Edit over create; preserve others' docs unless Lucas authorizes. Done work is deleted (git is history — no strikethrough); delete weak features whole (+1 rejected line in `ROADMAP.md`).
- USE OUR TOOLS: prefer WOS tools/skills. Multi-step work: weigh `core/run tools/delegate/ask` (see `core/tools/delegate/CONTEXT.md`) or native subagents (≤2, cheapest `core/levels.txt`; pass routing/policies in prompt — no auto-injected `CONTEXT.md`).
<!-- norms:end -->

Git flow/lock: `core/hooks/git/SPECS.md` · Hooks/shims: `core/hooks/SPECS.md` · Toolchain: `SETUP.md`
Intent: `ROADMAP.md` · Known defects/checks: `ISSUES.md`

<!-- routing:start -->
## Routing

| Subdirectory | Description |
|--------------|-------------|
| `code/` | Software projects developed under this workspace |
| `core/` | Agent library: skills, agents, prompts, flows, tools. Provider-agnostic. |
<!-- routing:end -->
