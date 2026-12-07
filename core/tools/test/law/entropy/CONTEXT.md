# entropy
> What each entropy check counts, and where it must stay silent. **One file per check, not one per
> module** — so a name here answers to a question, and only sometimes to a file next door.

Tests check correctness/boundaries (backlog ceilings live in `core/tools/test/workspace/ceilings/`). **Never quote target glyphs in this head** — the checkers scan literally.

<!-- routing:start -->
## Routing

| Subdirectory | Description |
|--------------|-------------|
| `dashboard/` | The checks that are about the REPORT rather than about the tree: what a list may claim, and what the count was last time. |

| File | Description |
|------|-------------|
| `test_entropy_context.py` | T0 CONTEXT.md rules (Level 0, law in core/SCHEMA.md). Zero-token, runs in verify-fast. |
| `test_entropy_crowding.py` | T0 directory crowding (Level 0, law in core/SCHEMA.md). Zero-token, runs in verify-fast. |
| `test_entropy_fields.py` | T0 the header-field check (core/SCHEMA.md § Every field that names our own code is verified): a field naming our own code names something that is there. Zero-token, runs in verify-fast. |
| `test_entropy_inventory.py` | T0 no-hand-inventory rule (Level 0, law in core/SCHEMA.md). Zero-token, runs in verify-fast. |
| `test_entropy_list.py` | T0 list and vocabulary checks (Level 0, law in core/SCHEMA.md). Zero-token, runs in verify-fast. |
| `test_entropy_naming.py` | T0 naming and placement (Level 0, law in core/SCHEMA.md). Zero-token, runs in verify-fast. |
| `test_entropy_placeholders.py` | T0 unanswered placeholders (first-line-comment rule, core/hooks/SPECS.md). Zero-token, runs in verify-fast. |
| `test_entropy_retired.py` | T0 the retired-token check (core/SCHEMA.md § Retired tokens): a rename is finished only when its old spelling appears nowhere. Zero-token, runs in verify-fast. |
| `test_entropy_stores.py` | T0 the two doubt stores (core/SPECS.md § AD-16 band 1): an experiment states its own format, and a judged reference carries a source level. Zero-token, runs in verify-fast. |
| `test_entropy_vendor.py` | T0 the vendor-name guard (core/SCHEMA.md): a list assigns a LEVEL, never a model. Zero-token, runs in verify-fast. |
<!-- routing:end -->
