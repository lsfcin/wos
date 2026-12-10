# Orchestration Reference Ranking
> Prioritized synthesis of WOS measurements and external references for high-quality, low-quota-burn orchestration (<100k target / 130k hard).

**Ranking rubric (Lucas, 2026-12-10):** maximize **output quality & reliability** while minimizing **provider limit/quota burn**; wall-clock speed is desirable, not primary. Evidence markers follow [core/refs/SPECS.md](../../refs/SPECS.md) (`[A]` peer-reviewed top venue · `[P]` preprint · `[V]` vendor engineering · `[C]` community/practitioner · `[WOS]` measured in this workspace). Community `[C]` patterns are adopted only as **opt-in / to-measure** until validated locally.

## Essential — enforce now (high quality × high quota leverage)

| Pattern / Source | Evidence | Why it wins (quality × quota) | WOS home & next validation |
|---|---|---|---|
| Cost staircase & subagent peaks (`output-cost.md`, `context-window.md`) | `[WOS]` | 88% of spend happens >100k (+36%/turn bend at 100k); subagents hit 315k peak without slicing. Grounds `75k/95k/130k` orchestrator and `75k/100k` worker targets. | `limits.env`, `context-meter.py`, `/orchestrate` |
| Artifact-mode delegation & `<500` tok report (`delegation.md`, `produce.py`) | `[WOS]` `[V]` | Keeps orchestrator blind to code/logs (`ΔC_orch < 500 tok`) while wrapper enforces `write_paths` and checks; cuts the 88% `Read+Bash` bloat. | `core/tools/delegate/`, paired A/B in `delegation.md` |
| Orchestrator-never-reads-code recipe (`outputs/isoroll-orquestracao.md`) | `[WOS]` | Proven across 14 commits: narrow brief, `<=400`-word report, serial writes / parallel reads, exact oracle, extreme-cost alert (`astra`/`fable`). | `core/skills/orchestrate.md`, `core/workers.txt` |
| Executable enforcement beats prose (`harness-engineering-for-coding-tools.yaml`, `swe-agent.yaml`) | `[A]` | Hooks, sandboxes, and lint/test guards beat prose reminders and prevent error cascades (+3–8 pts on SWE-agent). | `produce.py`, `delegation.py`, `context-meter.py` |
| Deterministic checks & hard anchors (`orquestracao-pesquisa.md`, `[loop-anchors]`, `glitchcatclub-3-fixes`) | `[A]` `[V]` `[C]` | Self-correction without external signal degrades output (Huang 2310.01798); worker never edits its checks; split deterministic scripts from model calls. | `produce.py`, `/orchestrate` § 4 |
| Cross-vendor independent `critic` & no verbal confidence (`orquestracao-panel2.md`, Xiong 2024, Panickssery 2024) | `[A]` `[WOS]` | Verbal confidence is overconfident; LLMs favor own generations. Structured gaps (`Assumptions`/`Unverified`/`Left untouched`) + other-vendor critic caught 7 real bypasses in Run 9. | `delegation.py`, `ask --role critic --skip-vendor` |
| Code-before-model & flat inline packets (`code-execution-with-mcp.yaml`, `is-progressive-disclosure-all-you-need.yaml`) | `[V]` `[P]` | Filtering in code cuts 150k→2k (-98.7%); 1-level flat pack (~3k inline) beats multi-hop disclosure on accuracy/token. | `delegation.bundle()`, Python filters in `/orchestrate` |
| Dynamic per-task budget & narrow slicing (`token-budget-aware-reasoning.yaml`, Cognition, `lost-in-the-middle.yaml`) | `[A]` `[V]` | Fixed tight caps hurt reasoning — slice contracts narrow (`<=3–5` files) instead of truncating thought; never parallelize coupled writes; put structure at head+tail. | `delegation.py` (`budget_tokens`, `split`), `/orchestrate` |
| Trust boundaries & secret filtering (`red-teaming-multi-agent-systems.yaml`, `defeating-prompt-injections-by-design-camel.yaml`, `astra-wrote-its-own-jailbreak-into-a-compaction.yaml`) | `[A]` `[P]` `[C]` | Multi-agent prompts and compaction summaries are untrusted channels; screen outbound prompts with `secret_law.py` and keep confidential data off external/free routes. | `workers.py` / `produce.py`, `[cnpq-ai-compliance]` |

## Important — test next (1–2 sessions, high upside if proven)

| Pattern / Source | Evidence | Hypothesis to test | Where tracked |
|---|---|---|---|
| Three-lane briefing (`[level-briefing]`, `craft-flows.md`) | `[C]` | Cheap worker reads bulk (docs/mail/search) and emits short brief; strong model touches only the brief. Already worked on `/inbox` (18 items). | Paired A/B T3 in `delegation.md` |
| HydraFusion modes (`SINGLE` / `CASCADE` / `CRITIQUE`) & Aider architect/editor | `[C]` `[V]` | Explicit per-step mode cuts quota vs uniform strong model, while preserving quality on hard steps; test where `CASCADE` loses quality. | `/orchestrate` plan map, `ROADMAP-workers.md` |
| Elephant–Goldfish fresh plan review (`elephant-goldfish-plan-review.yaml`) | `[C]` | Zero-context cross-vendor plan critic before coding. First WOS trial (2026-12-10, `sol`) caught 9 concrete defects before coding; measure ROI on 3+ plans. | `/orchestrate` § 2 (opt-in) |
| State-file compaction & aggressive ~28k / `floor+28k` (`glitchcatclub-state-file-compaction.yaml`, `how-memory-management-impacts-llm-agents.yaml`) | `[A]` `[C]` | Explicit live state file vs native harness summaries; attacks long-session context rot and re-grounding cost. | `ROADMAP.md` `[session-carry]` |
| Intent restatement gate (`glitchcatclub-intent-restate-alignment.yaml`) & Magentic-One `stall=2` reset | `[P]` `[C]` | 2–3 line restatement prevents building the wrong thing; resetting/replanning after 2 stalled tries avoids runaway retries. | `/orchestrate` § 1, `produce.py` |
| Harness² held-out checks & judge bias (`REFS.md` `[harness2]`) | `[P]` | Held-out verification catches spec gaming when a worker overfits visible tests. | `ROADMAP-workers.md` § v2 |

## Desirable — evaluate in v2 / v3 (needs data volume or lower priority)

| Pattern / Source | Evidence | Condition to open | Where tracked |
|---|---|---|---|
| Reversible compression & cross-session pruning (`headroom-context-compression.yaml`, `tokeneconomizer.yaml`) | `[C]` | Verify primary papers/repos and test on top of LOD + `/orchestrate` baseline in `[wos-diet]`. | `ROADMAP-workers.md` `[wos-diet]` |
| System-1 local routers/selectors (`layagrep`, `kev`, `kem-glitchcatclub-jev-vs-laya`) | `[C]` | Measure VRAM/RAM + RLCD calibration vs `CONTEXT.md` + `rg` + LOD after `[context-inject-ablation]`. | `ROADMAP.md` (`[context-inject-ablation]`) |
| Learned routing & uncertainty cascades (`a-unified-approach-to-routing-and-cascading.yaml`, `ucci-calibrated-uncertainty-for-cascade-routing.yaml`, RouteLLM) | `[P]` `[A]` | Only after `workers.tsv` / `delegations.tsv` holds hundreds of labeled outcomes per `work` (RouteLLM is near chance <1,500 labels). | `ROADMAP-workers.md` § v3 |
| Playbook deltas & workflow memory (`agentic-context-engineering-ace.yaml`, Reflexion, Ralph "signs", AWM, DSPy) | `[A]` `[P]` `[C]` | Turn repeated logged failures into one-line role pre-prompt signs in `roles.txt`, gated on regression cases. | `ROADMAP-workers.md` § v2–v3 |
| Claude Advisor (`REFS.md` `[advisor]`) & Omega loop (`REFS.md` `[omega-loop]`) | `[V]` `[C]` | Measure whether mid-task strong-model consults cut or increase total tokens vs `CASCADE`. | `ROADMAP-workers.md` § v3 |

## Caution / Rejected — do not adopt blindly

- **Invented "100–200k quality cliff" chart** (`REFS.md` `[context-evidence]`): Instagram post admitted a fabricated source. Our `100k/130k` rule stands on **WOS's own measured cost staircase** (`output-cost.md`), never on social-media charts.
- **Self-rated worker confidence** (Xiong 2024, `orquestracao-panel2.md`): overconfident and uncalibrated — permanently banned from `delegation.py`.
- **LoopForge platform & worker heartbeats** (rejected in `ROADMAP.md`, 2026-11-21): heavy Docker/MySQL stack rejected; only its `[Agent | Script | Human-gate]` SOP taxonomy is borrowed.
- **Parallel code writers on shared files** (Cognition) & **unverified free/community benchmarks** (Omega, TokenEconomizer, Headroom): never adopt without matched local A/B.
