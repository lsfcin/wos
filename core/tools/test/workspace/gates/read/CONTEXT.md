# read
> Coverage for `core/hooks/read/`: who must read what before touching a folder, and who gets handed
> it instead.

A gate here and the tracker that clears it are one subject and are tested together on purpose —
b20260901 was a race between exactly those two, and a suite that filed them apart could not have seen it. The bash arm belongs here for the same reason: the command is a way of reaching a file, so what it must have read first is this directory's question, not the shell's.

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `test_b20260901_a_read_gate_races_the_tracker_that_clears_it.py` | — | b20260901-a-read-gate-races-the-tracker-that-clears-it regression — a parallel batch of reads loses none of its marks. |
| `test_b20260922_a_read_is_counted_only_where_one_vendor_writes.py` | — | b20260922 regression — what a file costs in reads was measurable on one harness and no other. |
| `test_bash_context_gate.py` | — | T0 the bash context gate reads the COMMAND, never the text the command carries. Zero-token, runs in verify-fast. |
| `test_code_read_lod.py` | — | T0: unified 2-level rich interface LOD across all 6 families, cache hit, PostToolUse guard, scoreboard, and prune. |
| `test_context_chain_scope.py` | `context_chain_scope`, `full_context_chain`, `session` | T0 the context-chain scope gates writes at the closest CONTEXT.md and preserves full reads. |
| `test_handoff_gate.py` | `pending` | T0 the handoff gate: a handoff is opened by taking it, so Read, Write and a shell reader are each sent to `--take`. |
| `test_md_read_lod.py` | — | T0: deterministic Markdown LOD outline, transparent Read rewrite, and 4-shim Read routing. |
| `test_pdf_gate.py` | `session` | T0 the PDF read gate: a PDF is read through its twin, by Read and by a raw reader in the shell alike, and reading the twin is what unlocks the PDF. Zero-token, runs in verify-fast. |
| `test_read_gate_prerequisites.py` | `subject_file` | T0: a blocking read gate names every prerequisite of the read, not the one it happens to own. |
| `test_shell_context_inject.py` | — | T0: PostToolUse shell reads deliver the same D3 context as direct reads. |
| `test_spec_read_gate.py` | — | T0 spec-read-gate and spec/scan (inline `status: locked` + `parents[3]`): locked specs arm the gate. |
| `test_subagent_gate.py` | — | T0 the subagent exemption (core/hooks/SPECS.md): a worker is not made to read the routing chain. |
| `test_transparent_context_inject.py` | — | T0: transparent CONTEXT.md injection (D1 on PostToolUse:Read + D2 on cold write), dedup, and 5-harness delivery. |
<!-- routing:end -->
