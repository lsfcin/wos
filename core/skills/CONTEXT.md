# skills
> Provider-agnostic workflows you can request by name in chat.

`core/skills/<name>.md` is the source; harness mirrors (`core/harnesses.txt`) are generated. Authoring, sync commands, case-sensitivity trap, exclusions, and folder-shaped skills (`caveman/`): `SPECS.md`.

<!-- routing:start -->
## Routing

| Subdirectory | Description |
|--------------|-------------|
| `caveman/` | Ultra-compressed communication mode — vendored suite: router skill, mode subfiles, hooks, scripts. |
| `prepare/` | Prepare a raw prompt for an agent: optimize, contextualize, and recommend level/effort settings. |
| `slides/` | The /slides tree: craft subskills, three second-level branches, the provider leaf and one yaml per ref. |

| File | Description |
|------|-------------|
| `SPECS.md` | Contract for creating, editing, and syncing a skill, plus the folder-shaped global-skill exception. |
| `_template.md` | One-line summary of what this skill does and when to invoke it. |
| `accessible-deck.md` | Transform slide presentations (Google Slides, PDF, PPTX) into accessible study guides and Google NotebookLM podcast scripts with diagram audio-descriptions and tri-block pedagogy. |
| `calendar.md` | List upcoming events and query date ranges from Google Calendar across all configured accounts (personal, cin, ufrpe). |
| `compass.md` | Gentle strategic review of Brain: what has good wind, reorder by motivation, ditch guilt-free, close wins, next easy start. |
| `craft.md` | Run the craft flow: develop a feature in file-relayed loops with model autorouting (clarify → plan → ground → architecture → TDD → code → user test → ship). |
| `dedup.md` | Semantic duplication audit for a code project, defaulting to the one in the working directory: near-duplicate logic that the verbatim-clone gate misses. |
| `docs.md` | Read and edit Google Docs in place across all configured accounts — markdown round trip or surgical batchUpdate, comments included. |
| `drive.md` | List, search, and download files from Google Drive across all configured accounts (personal, cin, ufrpe). |
| `gforms.md` | Google Forms as versioned specs: create, edit and read answers across all configured accounts — a form written as JSON, applied in one call. |
| `handoff.md` | Emit a copy-pasteable resume prompt for the next session. For the full session-close ritual use /roundup, which calls this. |
| `inbox.md` | Triage brain/INBOX.md in bounded thematic batches; route entries and reorganize whole destination roadmaps and reference indexes while preserving their meaning and evidence. |
| `install.md` | Install this workspace on the machine you are running on: check every step in SETUP.md, report what is missing, and execute it. Takes one feature short name, or nothing for everything. |
| `mail.md` | Triage Gmail across all configured accounts — classify, confirm routes, write to brain/INBOX.md. |
| `orchestrate.md` | Load first on any multi-step (>2 steps) or handoff task before reading files or running commands inline; <=100k orchestrator (130k hard), <=75k worker, narrow contracts & cross-vendor checks. |
| `prepare.md` | Turn a raw task into an optimized agent prompt: interviews for intent, classifies the task, recommends model and effort. |
| `publish.md` | Rebuild the public repo from this workspace and push it — what crosses, what the target regenerates, and the target's own suite as the gate. One way: nothing is ever edited on the far side. |
| `research.md` | Execute a research workflow from the workspace Core research system. |
| `roundup.md` | Full session-close ritual: drain the lists, route session knowledge to durable files, then verify and hand off. Use at session end. |
| `sheets.md` | Read and edit Google Sheets in place across all configured accounts — cells by A1 address, values as TSV, style, conditional rules and validation as a JSON spec. |
| `slides.md` | Make slide decks that look and teach well — lectures, talks, conference/defense, pitch — router. Loads the craft subskills, and the provider leaf (gslides) to read and edit decks. |
<!-- routing:end -->
