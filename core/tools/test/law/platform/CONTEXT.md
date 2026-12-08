# platform
> Coverage for the platform boundary: OS detection and credential-tightness rulings.

Kept separate from `../` (file-shape law vs machine boundary); token-mode regression specs live here because the ruling belongs to the boundary, not Google.

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `test_b11_token_modes.py` | — | B11 regression — a credential file is written tight, by the writer, on every system. |
| `test_b20260901_a_git_symlink_is_a_text_file_on_windows.py` | — | b20260901 regression — no tracked file in this workspace is a git symlink. |
| `test_b20260901_a_second_shell_tool_walks_past_every_read_gate.py` | — | b20260901 regression — the gates fire on a capability, not on a tool's name. |
| `test_b20260901_a_source_file_is_crlf_in_a_tree_that_declares_lf.py` | `eol_rows`, `declared_lf`, `wrong_endings` | b20260901 regression — a file the tree declares LF is LF, in the index AND on this disk. |
| `test_b20260901_one_answers_file_is_shared_by_two_operating_systems.py` | — | b20260901 regression — this machine's answers override the shared ones and never travel. |
| `test_b20260902_nothing_forbids_a_test_from_dirtying_the_real_tree.py` | `fake_root` | b20260902 regression — the law that no test touches the real workspace is now checked. |
| `test_b20260922_a_marker_store_does_not_survive_a_reboot.py` | — | b20260922 regression — a session outlives a reboot, and its marker store has to outlive one too. |
| `test_b20261127_a_temp_leak_is_ram.py` | — | b20261127 regression — /tmp is tmpfs here, so leaks consume RAM: large caches live off /tmp, run temps vanish, stale runs sweep after a day. |
| `test_platform_law.py` | — | T0/T1 the platform boundary: the one module allowed to know what an operating system is, and until now the only law module with no test of its own. |
<!-- routing:end -->
