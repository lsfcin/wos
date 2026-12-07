# close
> Coverage for the session-close ritual: what the script really does, and what the skills claim.

Zero-token, no network; every test uses throwaway repos/origins (never touches the real workspace).

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `test_agora.py` | `git`, `repo` | T1 agora: the ROADMAP's "now" is pointers only, and every entry and close point shows or checks it. |
| `test_b20261110_verify_not_merge_result.py` | — | b20261110-verify-not-merge-result regression: the close's suite judges the feature merged with origin/develop, and that commit is what lands. |
| `test_b20261120_handoff_no_amend.py` | — | b20261120-handoff-no-amend regression: a session amends its own handoff section by writing it again, and no other session's section moves. |
| `test_handoff.py` | `repo`, `log`, `patch` | One handoff per repository: sections accumulate until a session takes them, and taking deletes. |
| `test_roundup.py` | `held`, `close` | T1 roundup tool (core/hooks/git/SPECS.md § Close): every repo this session holds merges back to develop. |
| `test_roundup_skills.py` | — | T0 the session-close skills (core/SPECS.md § AD-09): what bash cannot assert about the other layer. Zero-token, no network. |
| `test_size.py` | — | T1 size tool (ROADMAP.md § Cost): whether the workspace got smaller this session, and where. Zero-token, no network — every case builds its own throwaway repo. |
<!-- routing:end -->
