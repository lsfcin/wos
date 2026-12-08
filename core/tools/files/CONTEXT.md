# files
> Remote file storage through Google Drive and OneDrive.

Use `gauth.home_alias()` (normally `personal`). Reads use `drive` and writes use `drive-write`. Reauth writes with `gdrive auth <alias> --write --reauth`. `put --sheet` uses account locale (pt-BR `414,36`). Downloads go to `Downloads/workspace-drive`. Run `drive_migrate.py` standalone for cin → personal.
On OneDrive, `put` returns a private web URL and `pdf` uses Office rendering. `rclone link --unlink` leaves personal public links alive. Delete the anonymous permission through Graph. Config lives in `~/.config/workspace-onedrive/`. Tests live in `core/tools/test/files/`.

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `drive_core.py` | `get_service`, `list_files`, `search_files`, `recent_files`, `download_file` | Google Drive read+write boundary (account-agnostic) for Core/tools/files/gdrive |
| `drive_migrate.py` | `migrate_recursive`, `run` | Migrate CIn Drive Disciplinas → personal Drive Academy/Teaching/ |
| `drive_migrate_core.py` | `get_cin_service`, `get_personal_service` | Auth, config, and low-level Drive ops shared by drive_migrate.py. |
| `drive_sync.py` | `load_config`, `save_config`, `load_cache`, `save_cache`, `is_debounce_active` | Google Drive hybrid sync engine with debounce and manifest caching |
| `gdrive` | — | Google Drive read+write CLI for workspace OS — commands: auth, recent, list, search, download, mkdir, put, copy, rename, perms, share, rm, sync |
| `onedrive` | — | OneDrive through rclone: upload, download, list, delete to the recycle bin, the web link that opens a .pptx in PowerPoint online, and Office's own PDF of it |
<!-- routing:end -->
