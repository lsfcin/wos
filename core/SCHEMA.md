# Core Library Schema
> Law for `.md` types, placement, cutting, and canonical terms; parsed by [`schema_law.py`](hooks/schema_law.py) (drift is a bug).
> answers: what type a file is, where it lives, how it splits, what a word means
> enforced-by: core/hooks/checks/type-gate.py, core/hooks/entropy/entropy_naming.py,
> core/hooks/entropy/entropy_list.py, core/tools/wos/skills/validate.py

<!-- warn-exempt: the tables here are parsed, not read, so a cut moves law rather than prose — and
     the rows a reader needs least are the ones a checker needs most. The block cap still applies. -->

## The `.md` type system

**`UPPERCASE.md` is a type. `lowercase.md` is an instance.** A type means the same thing in every folder, so uppercase names are a **closed set** — inventing one is a deliberate act (one line added below), never an accident. Each type answers exactly one question; if you cannot say which, it does not get a type.

| Type | The one question it answers |
|------|------------------------------|
| `AGENTS.md` | What rules always apply, and where do I start? (root only) |
| `CONTEXT.md` | What is *this directory*, and where inside it do I go? |
| `ROADMAP.md` | What do we intend to do — and what did we reject, and why? |
| `SPECS.md` | What must be true of this thing, and *why*? (contract + rationale) |
| `ISSUES.md` | What is currently **untrue** that we know about? (hand-written issues + generated measurements) |
| `README.md` | I just cloned this. What is it and how do I run it? (repo root only) |
| `REFS.md` | What external material exists, and what did we conclude about it? |
| `SKILL.md` | What procedure does the agent follow when invoked? |
| `GOALS.md` | Which goals have wind right now? (dashboard + router) |
| `INBOX.md` | Raw capture, zero taxonomy, drained to empty |
| `SETUP.md` | How do I make this environment work? (toolchain install + config) |
| `PROJECTS.md` | Where does each internal project live — here, and outside? (root only) |
| `STATUS.md` | Is this craft chain still running, and where did it stop? (`.craft/<name>/` only) |
| `SCHEMA.md` | This file: the law about types. |

Anything else is rejected: *"add it to the allowlist if you mean it."* `STATUS.md` must stay one line of present-tense state. **There is no memory type**: what an agent learns goes to the norm, SPECS, list or CONTEXT.md that owns it (ruled 2026-09-15). **Where types nearly touch:** `SPECS.md` owns the contract and rationale. `CONTEXT.md` carries the local head and generated catalog. `ISSUES.md` owns the issue text and `ROADMAP.md` cites it by id. Inside `ISSUES.md` the hand-written issues come first and every measurement sits in its own block — **never hand-edit inside a block, never write a measured number outside one.**

### The one exception: transient initiative docs

A **cross-project rollout** is **not a new type** (ruled 2026-08-14, Lucas): it is intent, plan and what we rejected scoped to one initiative — the ROADMAP question — so it takes a **scope suffix**, not a name. A **session plan** the type system does not reach at all: a roadmap is structural, a session plan lives one sitting. Membership **only shrinks**; each survivor owes a death condition on line 3.

| File | Route | Why |
|---|---|---|
| `code/ROADMAP-spec-drive.md` | → ROADMAP-spec-drive.md | same shape, no anchor citations |
| `code/dobra/DECISIONS.md` | → that project's SPECS.md | **not a roadmap at all** — decisions are *what must be true and why*, the SPECS question |

**Every backticked `.md` name in this section is parsed as an exemption**, so naming a retired file here to explain its history puts it straight back on the list.

## Placement: level × read-frequency

The first test is **is it still true?** — against code, tests and `git log`, never memory; an untrue ESSENTIAL is the most expensive object here. Then level, per *section*: **ESSENTIAL** = work comes out wrong · **IMPORTANT** = work comes out slower · **DESIRABLE** = nothing changes, git holds it.
Read-frequency is **measured**, not guessed (`core/run tools/wos/session/reads`): **HOT** = top-served files on the reads ranking (`AGENTS.md`, the `CONTEXT.md` chain, `ROADMAP.md`, `ISSUES.md`, `GOALS.md`, plus whatever the instrument surfaces); **COLD** = everything else; **MACHINE-READ** = `SCHEMA.md`.
Where the axes meet: hot+essential **KEEP** · cold+essential **PROMOTE**, it is arriving too late to prevent the error · hot+important **REDIRECT** behind one pointer line · cold+important **KEEP** · desirable **CUT**. **A provider's own directory is not a placement, it is an escape** — no type owns it, no check reads it, and it dies with the harness; symlink it in and it is an instance again.

**REDIRECT:** Read the child head and the generated catalog before cutting. Drop stale claims and redundant enforcement prose. Move detailed contracts and data to their owning documents and leave one pointer.

### Micro-ICM for `CONTEXT.md`

**The catalog holds no books.** Keep the generated block between the `routing:start` and `routing:end` comments untouched on disk for explicit discovery. D3's head-only delivery omits that block. `type-gate.py` forbids hand-listed files in the head.

After the title, one-line blurb, and applicable header fields such as `> spec:` and `> goal:`, keep **1–3 dense lines**. Carry only mandatory invariants an agent cannot infer, failure modes that have actually occurred, and how to check the work. Give each fact one home. Link to a parent or child head or sibling `SPECS.md` instead of repeating it. Keep the file’s language and follow § Retired tokens. Follow [the text-write rule](hooks/CONTEXT.md).

WOS applies ICM's separation of contract and catalog without `01_`/`02_` stage numbering because it spans multiple code and research domains.

See [ICM Architect](https://github.com/RinDig/icm-architect), [Van Clief and McDermott](https://arxiv.org/abs/2603.16021), [Gloaguen et al.](https://arxiv.org/abs/2602.11988).

## No archive types

`ARCHIVE.md`, `HISTORY.md` and `.log/done.md` are **deleted, not renamed** — a file that is "never auto-loaded, ask explicitly" is doing git's job. The [`reduce`](norms/reduce.md) norm applies *inside* a file too; keep a finished line only when the next session needs it to *extend* the work, as present-tense state. The one thing git cannot hold is an approach *tried and rejected*: one line under `## Rejected` in the relevant `ROADMAP.md`, or `## Ditched` in `brain/GOALS.md`.

## Routing depth and locality (structural policy)

Four axes, **deliberately separate** — conflating them produced the wrong "flatten everything" call.

| Axis | Rule | Enforced by |
|---|---|---|
| **locality** | many small local `CONTEXT.md` = good, never consolidate to "reduce clutter" — granularity is what makes weak models navigate | judgement |
| **depth** | cap hops to content, not file count; **measure** before adding a routing level | judgement |
| **crowding** | `WARN_FILES` asks for a look, `BLOCK_FILES` is the cap | `entropy_crowding.py`, dashboard |
| **routing** | a subdirectory under `FOLD_FILES` is folded into its parent's table, not linked | `workspace_scanner.py` |
| **document size** | `BLOCK_LINES` and `BLOCK_CHARS` both cap one authored file; a root that sheds parts routes to them | `line_counts.py`, dashboard |

Splitting an over-full directory *adds a hop*, so crowding and depth trade directly: pay the hop only when the split removes more table than it adds — a directory in the dozens pays, one just over the signal does not. Numbers live in [`limits.env`](hooks/limits.env), never in a second copy — this table named four of them until 2026-09-06 and every one went stale the day they moved; offenders live in [`ISSUES.md`](../ISSUES.md). Prose is capped at the same number as code, but a part's readers are *sessions deciding whether to read it*, so the index must carry enough to decide without opening anything. Also: **no session reads the corpus, it reads a chain**, so a routing table costs row *count* per chain.

## When a document outgrows its type

Route off-allowlist names to lowercase or `SPECS.md`, and cut files over the cap rather than splitting without Lucas's OK.

### The four disposal routes

An off-allowlist `UPPERCASE.md` is *unclassified*, not wrong. **Ask *is this still true* before *what type is this*.** Route what survives: **generated** or **hand-authored content** → lowercase instance · **hand-authored constraint** → `SPECS.md` · **a question no type answers** → a new type, which only `SETUP.md` ever qualified for.

**A generated measurement goes where its question already has a type**, and lands in a tracked file —
**a ceiling that is not tracked cannot fall**. **A declaration table takes none of these routes:**
`features.txt`, `profile.txt`, `limits.env`, `deps.txt`, `vendored.txt`, `generated.txt` and `extensionless.txt` are hand-authored data read by exactly one law module, **never prose**. **The extension names the shape:**
`.tsv` for a table with a header row, `.txt` for one value per line, `.env` for `key=value`.

### A type that outgrows the cap is cut

**Cutting is the rule; a sibling file is the exception and needs Lucas's explicit OK** — enforced by `size-gate.py` / `line_counts.py`, stated once here for every type. Delete what repeats, what nobody reads, and what a generator already derives: a split preserves the mass across more files, which is how this workspace reached nine roadmaps. Two traps: a deleted file's row in the transient table keeps its exemption alive, and the document you are deleting can be the sole record of something live. **An approved sibling is `TYPE-<name>.md` with the unsuffixed file as the index**, name lowercase kebab-case — `type-gate.py`, `entropy_naming.TYPE_NAME` and `citation-gate.LIST_NAMES` each read that shape and none of them states it. The index keeps what is true of every sibling, any list the type's rule says lives in one place, and the generated routing table. The check that makes "as small as possible" checkable: **a reader who has read only the index names the sibling that answers their question, and is never wrong.**

### What a part publishes about itself

A part's header exists for one reader — the index's generated table — and every field answers *should I open this file?*, never *what does it say?* **The two errors are not symmetric:** skipping a part that held what the task needed is silent, opening one that was not is a visible read, so a field that only saves a read is cut. **The header is `>` lines under the H1, not YAML frontmatter**, and **a wrapped field is one field**: a `>` line that is not itself a `key:` continues the one above it, parsed for everyone by [`routing/header.py`](hooks/routing/header.py). Every part opens with two to three sentences and no key; then `priority` and `blocked-by` on ROADMAP, `answers` on SCHEMA, `governs` on SPECS (the same job as a `> spec:` line), `feature` on SETUP, `enforced-by` on both.

#### Every field that names our own code is verified

`enforced-by`, `blocked-by`, `governs` and `spec` name paths; `feature` names the registry.
[`entropy_fields.py`](hooks/entropy/entropy_fields.py) checks each against the tree — blocking on what a commit adds, reporting on everything. It never reaches prose, and inside `governs` reads only path-shaped tokens.

### What a description must say

Three rules: **name the question the file answers, not its topic** — a topic makes the open-or-skip decision a coin flip; **add the discriminator**, what is in here as opposed to the file next door;
**one line for `CONTEXT.md` and two to three sentences elsewhere**, bounded by `hoist.DESC_LIMIT`, prose first and `key:` fields after. **A truncated description is a finding, not a rendering** — fix the source, never the cut. **Everything countable is counted, never declared**, because a hand-kept count in `ROADMAP.md` went stale four times. And **the table names the marker in words, not the emoji.**

### Long Markdown (`>=150L` or `>=6 KB`)

Unbounded reads of long `.md` files serve a deterministic LOD outline (`core/hooks/read/md_lod.py`) before full text. Write so the outline answers *open or skip*: keep `##`/`###` sections under ~80 lines (avoid flat walls), put the verdict or scope in the first non-blank sentence under each heading (the line `md_lod.py` hoists), and use `> routing: summary` on homogeneous catalog `CONTEXT.md` directories. Checked advisory by `entropy_size.lod_outline_signals`.

## Vocabulary

**workspace-os** is also written `wos` · `WOS` · `w-os` · `W-OS`; **craft flow** means the `/craft` skill and `core/flows/craft/`; **Front** is a top-level workstream in `ROADMAP.md`. **Neither a Front number nor a bug number is a citable identifier** — closed items are deleted, so the number is a dead pointer the day the work lands. Numbering is legal only inside `ROADMAP.md` / `ROADMAP-<name>.md` and in commit messages; **a bug id is never reused** (ruled 2026-08-31), new ids are durable names `b<YYYYMMDD>-<name>`, and a bug cited outside its list is named by id.

### A leading underscore marks a shape, never an instance

`_template.md` for one file, `_templates/` for a directory of them — and the underscore is the marker four separate mechanisms read, not decoration: it is what keeps a `_template.md` out of the goal list (`brain_stats.py`), a template `README.md` from claiming its directory is a repo (`entropy_naming.py`), a `CONTEXT.md` under it from being held to the rules for a real one (`entropy_context.py`), and both out of routing and API extraction (`workspace_meta.py`).

Written here 2026-09-18 because it was folklore in those four files and stated in none, which is how a third spelling arrived without anyone noticing it was a third. A template directory that skips the underscore is read as a directory of instances, and every one of the four treats it wrong. **Lucas dislikes the underscore and ruled it stays** — the marker is cheap, and teaching the four a new one is its own session.

### Terms with one meaning

| Term | Definition |
|------|------------|
| **feature** | Something **this workspace authors** that can be switched off in-process, declared in [`features.txt`](features.txt) — one layer or a combination. Third-party machine state is not a feature; it is a `SETUP.md` step plus a `deps.txt` line. The test: if switching it off leaves nothing running to observe the difference, it is machine state |
| **layer** | One of `hooks · tools · skills · agents · flows · norms` — each names a directory under `core/`, except `norms` |
| **twin** | The sibling folder a PDF gets, `<stem>/<stem>.md` plus its figures: the document in text, with the hash that says when it went stale ([`tools/pdf/`](tools/pdf/CONTEXT.md)). A file written *beside* another for a different purpose is named for that purpose — a transcript, a provenance file |
| **norm** | A rule that exists only as written words and is obeyed rather than enforced — the INDUCED half of the line whose ENFORCED half is `file_law.py` / `schema_law.py` / `feature_law.py`. A norm that acquires a checker becomes a hook |

### Retired tokens

**A rename is finished when its old token appears nowhere.** This table *is* the assertion:
`entropy_list.py` fails if any token below survives in a tracked file, this file excepted. Add a row the moment a rename lands, and delete the prose that would otherwise explain it.

| Retired token | Replacement | Retired | Still spelled in: someone else's word |
|---------------|-------------|---------|------|
| `loop-engineering` | `craft` | 2026-07-23 |
| `--leave-dirty` | none: the close covers only the repos its session holds | 2026-11-19 |
| `--no-promote` | `--draft` | 2026-11-19 |
| `gitflow_gate` | `lock.check` (core/hooks/git/lock.py) | 2026-11-19 |
| `branch_marker` | `lock` (core/hooks/git/lock.py) | 2026-11-19 |
| `SPECS-git.md` | `core/hooks/git/SPECS.md` | 2026-11-19 |
| `panel/ask` | `delegate/ask` (core/tools/delegate/) | 2026-11-26 |
| `loop-router` | `route` | 2026-07-23 |
| `loop-architecture` | `architect` | 2026-07-23 |
| `KNOWN-BUGS` | `ISSUES.md` | 2026-07-30 |
| `linha de base sem IA` | `o jeito de hoje` (e `o competidor mais forte`) | 2026-10-30 |
| `/loops` | `/craft` | 2026-08-17 |
| `BUGS.md` | `ISSUES.md` | 2026-08-19 |
| `WATCHLIST.md` | `core/refs/REFS.md` | 2026-08-20 |
| `.loop` | `.craft` | 2026-08-20 |
| `parsed-by` | — retired unfilled | 2026-08-25 |
| `pre-read.sh` | `read/pre-read.py` | 2026-09-02 |
| `fanout` | `crowding` | 2026-09-14 |
| `shard` | `part` | 2026-09-14 |
| `ledger` | `list` | 2026-09-14 |
| `seam` | `boundary` | 2026-09-14 |
| `tier` | `level` | 2026-09-14 |
| `slug` | `name` | 2026-09-14 | `core/tools/workers.py`, `core/tools/test/delegate/test_delegate.py`: codex's JSON key |
| `probe` | `metadata` | 2026-09-14 |
| `column cap` | `document cap` | 2026-09-14 |
| `mail-triage` | `mail` | 2026-09-16 |
| `hatchet` | `cut` | 2026-09-17 |
| `telegram-capture` | `bot` | 2026-09-17 |
| `nudge` | `reminder` | 2026-09-20 |
| `scaffold` | `template` | 2026-09-20 |
| `ratchet` | `ceiling` | 2026-09-23 |
| `spine` | `routing` | 2026-09-23 |
| `corpse` | `finished work` | 2026-09-23 |
| `substrate` | `machine state` | 2026-09-23 |
| `ledge` | `step` | 2026-09-23 |
| `blacklist` | `forbidden list` | 2026-09-23 |
| `dial` | `criterion` | 2026-09-25 |
| `sidecar` | `twin` | 2026-09-25 |
| `prova do Waze` | `argumento do interesse próprio` | 2026-10-17 |
| `prova da regra simples` | `alternativa sem IA` | 2026-10-17 |

**One retired token can owe several replacements, and the cell holds only the commonest** — `slug`, `ratchet` and `spine` each owe two or more, and the sense decides.

**A row can aim at what the AGENT SAYS, not only at what the tree holds.** `hatchet` and `ledge` were heard in replies, not read in files. The row cannot reach a spoken reply, but it stops the word entering the tree, which is the half a check can hold.

**A rename whose old spelling is also a real word needs a shape, not a token** — a row that fails on correct prose trains people to ignore the check, so `/loops` and `.loop` are rows while `Frente`→ `Front` is a citation shape inside `citation-gate.py`. Not swept, so not listed: `SPEC.md`→`SPECS.md`, and `hop`, whose `multi-hop` is domain vocabulary in two files.

### A vendor's model name is data, never a directive

**Ruled 2026-08-17 (Lucas): *"nothing in WOS should be tied to a specific vendor/company/model."*** A list assigns a **level** — `low` · `medium` · `high` — and which KIND of work earns which level is [`levels.txt`](levels.txt). Which model FILLS a level is data, in two places and nowhere else:
[`tools/wos/levels`](tools/wos/levels) per harness, [`flows/craft/routing.md`](flows/craft/routing.md)
per provider. **A shape, not a token:**
`**model: opus**` is a directive and forbidden; `` `model: opus` `` in prose reporting a measurement is data. `entropy_vendor.py` matches the bolded assignment and nothing else.

<!-- routing:start -->
## Routing

| Part | Description | Answers | Enforced by |
|------|-------------|---------|-------------|
| [`SCHEMA-layers.md`](SCHEMA-layers.md) | Frontmatter and composition rules for skills, agents, norms, and flows (the runtime-parsed half of [`SCHEMA.md`](SCHEMA.md)). | what fields each layer requires, which layer may point at which | core/tools/wos/skills/validate.py |
<!-- routing:end -->
