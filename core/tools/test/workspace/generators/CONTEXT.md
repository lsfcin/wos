# generators
> What the generators must produce, and what they must never produce. Mirrors `core/hooks/generators/`.

A generator writes an artifact and stages it, so its failures are **silent by construction** — it exits 0 having written nothing, or having written the right thing in the wrong place. That is why these tests ask *"what does this produce, and is it there?"* rather than watching for an exception.

Every case here is a bug that shipped. The JS declaration path emitted nothing **for years**, and stubgen wrote into a mirror of its own path; neither ever failed loudly. Silent failure is the failure mode this workspace actually has: [/ROADMAP.md](../../../../../ROADMAP.md).

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `test_api_column.py` | — | What the routing table's API column may name (core/hooks/SPECS.md). Zero-token, runs in verify-fast. |
| `test_b20260901_a_generator_writes_the_hosts_path_separator.py` | — | b20260901-a-generator-writes-the-hosts-path-separator regression — a markdown link target is |
| `test_b20260901_a_tracked_json_cannot_be_routed_to.py` | — | b20260901 regression — a tracked file with no comment syntax still earns its routing row. |
| `test_interface_generators.py` | — | T0 interface invariants: no generated stubs tracked in git; jsconfig.json never carries emit keys. |
| `test_part_table.py` | — | A cut type's index table (core/SCHEMA.md § What a part publishes about itself). |
| `test_routing_sync_bugs.py` | — | T0 routing-generator invariants (ROADMAP Batch B item 1): four ways the CONTEXT.md routing table used to corrupt itself. Each bug here was found by eye in a live file, never by a check. |
| `test_routing_table.py` | — | The routing table's generated columns (core/hooks/SPECS.md). Zero-token, runs in verify-fast. |
| `test_skill_mirrors.py` | `mirror` | Skill mirrors retain dependencies, resolve relocated links, and remove stale generated files. |
<!-- routing:end -->
