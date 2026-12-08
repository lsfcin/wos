# entropy
> The Level 0 checks that count what the tree has drifted into. One question each.

Pure checkers (no print/block/render). `core/hooks/checks/type-gate.py` blocks on staged adds; `dashboard/` reports on the whole repo. `entropy_corpus.py` defines the file scope every check shares; laws come from `../file_law.py` / `../schema_law.py` / `../limits.env`. Tests: `core/tools/test/law/entropy/`. Not split by shape vs text (costed and rejected 2026-08-24).

<!-- routing:start -->
## Routing

| Subdirectory | Description |
|--------------|-------------|
| `dashboard/` | The entropy report: running every check over one repo, and what the findings look like. |

| File | API | Description |
|------|-----|-------------|
| `entropy_context.py` | `check_inventory`, `context_head`, `check_misplaced_answer`, `check_head_cap`, `check_description` | Level 0 CONTEXT.md rules, parsed from core/SCHEMA.md. Zero-token, deterministic. |
| `entropy_corpus.py` | `staged_added_files`, `tracked_files`, `tracked_paths`, `owning_repo`, `ignored_here` | Which files the Level 0 checks look at, and which of them are allowed to name what the checks forbid. Split from entropy_list.py 2026-07-30 at the 150-line warn: enumerating the corpus is a different job from asserting things about it. |
| `entropy_crowding.py` | `crowding_counts`, `crowding_signals` | Directory crowding: how many files one directory asks a reader to hold at once. |
| `entropy_fields.py` | `field_hits` | Does a header field that names our own code name something that exists? Zero-token, deterministic. |
| `entropy_list.py` | `retired_hits`, `item_ids`, `duplicate_ids`, `finished_work_hits`, `unanswered_placeholders` | Level 0 list and vocabulary checks, parsed from core/SCHEMA.md. Zero-token, deterministic. |
| `entropy_naming.py` | `check_shape`, `untracked_routing_targets`, `check_dirs`, `check_placement` | Level 0 naming and placement, parsed from core/SCHEMA.md. Zero-token, deterministic. |
| `entropy_size.py` | `size_signals`, `lod_outline_signals` | How big a file got. Zero-token, deterministic. |
| `entropy_stores.py` | `experiment_hits`, `ref_level_hits` | Level 0 for the two stores that record what we know and how sure we are: core/experiments/ and core/refs/REFS.md. Zero-token, deterministic. |
| `entropy_vendor.py` | `is_list`, `vendor_directive_hits` | Does a list assign a vendor's model where it should assign a level? Zero-token, deterministic. |
<!-- routing:end -->
