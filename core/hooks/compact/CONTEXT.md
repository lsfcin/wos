# compact
> Shrink tool output before it reaches the context — the input-side twin of caveman.

Wires [rtk](https://github.com/rtk-ai/rtk) (`SETUP-compaction.md` § RTK) onto Bash payloads, splitting multi-line commands (e.g. leading `cd`) that rtk otherwise skips. Rules & harness caveats: `SPECS.md`.

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `SPECS.md` | — | What the rtk shim may rewrite, what it must leave alone, and the two harness facts it rests on. |
| `bash-compact-rewrite.py` | `has_git_commit`, `ask_rtk`, `rewritten_command`, `rtk_rewrite`, `delegate` | PreToolUse: Bash — send every line of a multi-line command through rtk, not just the first. |
<!-- routing:end -->
