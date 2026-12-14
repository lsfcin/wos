---
name: prepare
disable-model-invocation: true
description: >
  Turn a raw task into an optimized agent prompt: interviews for intent, classifies the task, recommends model and effort.
---

# /prepare

## Protocol

### Step 1 — Interview (Intention)

Analyze the user's raw prompt for **ambiguity intents**.
If the prompt is ambiguous or high-stakes, interview the user **before** classifying.

Ask at most **3 short, contextualized questions** based on the user's prompt.

Stop the interview once the intent is clear. Do **not** ask about implementation details (the coding agent will handle that).

### Step 2 — Classification & Recommendation

With clarified intent, classify the task:
- **Task type**: coding, research, writing, debugging, etc.
- **Complexity**: single-file vs multi-file, architectural, security, etc.
- **Ambiguity**: well-defined vs open-ended

Produce the final structured response:
- `optimized_prompt`: rewritten, specific, contextualized prompt (incorporating the interview answers) and asking for a plan
- `level`: recommended model level (`low`/`medium`/`high`/`max` — concrete models live in `core/levels.txt`)
- `effort`: recommended effort level (`low`/`medium`/`high`/`max`)
- `rationale`: one-sentence justification
- `interview`: leave space open for follow-up questions if the agent needs them

### Flow routing
If the task is a multi-file coding feature (new behavior, not a trivial fix), recommend running it through `/craft` (the craft flow, `core/flows/craft/craft.md`) instead of a single optimized prompt — it handles clarify/plan/TDD/ship with per-task model routing.

### Level guide (see `core/levels.txt`)
- `low`: trivial fixes, one-liners, simple searches
- `medium`: standard coding, debug, refactor
- `high`: complex architecture, multi-file, deep reasoning
- `max`: mission-critical, high-stakes, highly ambiguous

### Effort guide
- `low`: fast, terse, single-step, minimal tool use
- `medium`: balanced, some exploration, default
- `high`: thorough, multi-step, tests, edge cases
- `max`: exhaustive, full analysis, alternatives
