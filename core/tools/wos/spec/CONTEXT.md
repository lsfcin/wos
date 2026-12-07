# spec
> Whether a module under `code/` has a contract, and whether that contract is complete.

Instruments for `code/ROADMAP-spec-drive.md`: `scan` checks coverage; `contract-check` verifies filled contracts.

<!-- routing:start -->
## Routing

| File | Description |
|------|-------------|
| `contract-check` | verify every spec-locked module has a complete SPEC.md contract (Inputs/Outputs/Invariants filled); optionally type-check declared edges. Exit 1 on any gap. See code/ROADMAP-spec-drive.md. |
| `scan` | list of module SPEC.md status (locked|draft|optout|none) Spec-driven-development coverage ceiling. A module = a dir with a CONTEXT.md under code/. See code/ROADMAP-spec-drive.md. |
<!-- routing:end -->
