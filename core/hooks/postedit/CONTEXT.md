# postedit
> Sourced post-edit stages: regenerate interfaces, remind, sync, lint.

<!-- routing:start -->
## Routing

| File | Description |
|------|-------------|
| `lint.sh` | ESLint + Prettier for TypeScript under code/ (R1-R6). Sourced by core/hooks/post-edit.sh — a FRAGMENT, not a standalone script: it relies on $file, $dir, $RUN, and $PY from the caller. |
| `reminders.sh` | Reminders, never blocks: first-line description, facade boundary, CONTEXT.md line 2 and goal link. Sourced by core/hooks/post-edit.sh — a FRAGMENT, not a standalone script: it relies on $file, $dir, $RUN, and $PY from the caller. |
| `sync.sh` | Keep generated indexes fresh: the CONTEXT.md routing block and the codegraph. Sourced by core/hooks/post-edit.sh — a FRAGMENT, not a standalone script: it relies on $file, $dir, $TSC and find_tsconfig from the caller. |
<!-- routing:end -->
