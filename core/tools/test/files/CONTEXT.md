# files
> T1 coverage for files and drive sync tooling.

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `test_drive_sync.py` | — | T1 drive_sync: manifest config, cache with debounce, query diffing, and 4 pillars handling |
| `test_gdrive_home.py` | `load` | T1 home account: a one-account Google command without --account lands on the workspace's own account (the first configured), never asks. |
<!-- routing:end -->
