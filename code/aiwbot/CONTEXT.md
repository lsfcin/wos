# aiwbot
> Provider-agnostic bot: control swappable coding agents (claude·opencode·copilot) from chat.
> goal: [workspace-os](../../brain/goals/workspace-os.md)
> spec: none

One `AgentBackend` interface normalizes every coding-agent CLI into `AgentEvent`s so Telegram never knows the provider. Commands: `make test` (free fixtures), `make smoke` (~$0.20 live). Service/auth: `SETUP-telegram.md`. Governed by registry feature `bot` (checked at `main()` and INBOX write); only `code/` project crossing to public repo.

<!-- routing:start -->
## Routing

| Subdirectory | Description |
|--------------|-------------|
| `backend/` | Provider-agnostic boundary: each coding-agent CLI → normalized AgentEvent stream; one class per provider. |
| `frontend/` | Telegram frontend on the AgentBackend boundary — /new + reply-to-continue + INBOX capture. |
| `tests/` | Free unit tests — pure-logic fixtures/parsers/formatting, no network or cost. |

| File | Description |
|------|-------------|
| `ISSUES.md` | aiwbot — Issues |
| `REFS.md` | aiwbot — References |
| `ROADMAP-p2.md` | aiwbot — P2: backend + model + effort selection |
| `ROADMAP-p3.md` | aiwbot — P3: Telegram output fidelity + `/resume` stability |
| `ROADMAP.md` | aiwbot — Roadmap |
| `SPECS-boundary.md` | The one interface every coding-agent CLI becomes, and what it must pin. |
| `SPECS-capability.md` | What a backend declares it can do, and how mode, model and effort are offered. |
| `SPECS-questions.md` | An agent that asks: how the question is carried, positioned, and answered. |
| `SPECS-sessions.md` | Where a session lives, who can see it, and how a resume keeps one lineage. |
| `SPECS-streaming.md` | How an answer arrives bubble by bubble, what is sealed, and what spend means. |
| `SPECS-telegram.md` | Panels, buttons, tables and speech-to-text: what the chat client can render. |
| `SPECS.md` | aiwbot — Specs |
| `conftest.py` | pytest anchor: puts the project root on sys.path so `backend` imports resolve. |
| `proto.py` | live smoke: run one prompt through each backend + prove single-lineage resume. ~$0.10/run. |
| `requirements.txt` | aiwbot's extra runtime deps, installed into the shared workspace venv. |
<!-- routing:end -->
