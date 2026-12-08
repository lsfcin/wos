# checks
> Coverage for `core/hooks/checks/`: standalone blocking commit and edit gates.

Heredoc tests share one runner; the issues-gate trio shares `issues_gate_harness.py` (required by the duplication gate — never inline duplicate throwaway repos).

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `issues_gate_harness.py` | `repo_with`, `edit_issue`, `spec_file` | Shared harness for the issues-gate tests: a throwaway repo with an ISSUES.md, and the gate run over an Edit payload the way the hook protocol delivers it. One copy, two consumers — the duplication gate refused the second inline duplicate. |
| `test_b20260904_an_interpreter_heredoc_writes_any_file_past_every_edit_gate.py` | — | b20260904 regression — a write performed inside an interpreted heredoc body is seen. |
| `test_b20260913_the_line_gate_weighs_the_blob_the_commit_carries.py` | — | b20260913 regression — the line gate weighs what git will COMMIT, not what sits on disk. |
| `test_b4_gate_messages.py` | — | T0: a hook must speak on the channel its class is read on. Two mirrored rules, one subject. |
| `test_b7_durable_bug_ids.py` | — | B7 regression — a bug id is a durable id, and never borrowed. |
| `test_heredoc_gate.py` | `run` | T0 the heredoc gate: a shell write to a workspace file must not walk past the file gates. |
| `test_issues_gate_removal.py` | — | Regression — the issues gate reads removals, not only FIXED flips. |
| `test_web_retry_gate.py` | `run` | T0 the web-retry gate: a curl/wget that failed hands the agent the next things to try. |
<!-- routing:end -->
