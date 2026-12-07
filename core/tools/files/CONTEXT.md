# files
> Remote file storage: list, search, download, upload. Provider leaves: `gdrive`, `onedrive` (rclone).

- **Google:** default account is `personal` (`gauth.home_alias()` — never ask). Two tokens: `drive` (read) and `drive-write` (`mkdir`/`put`; reauth separately via `gdrive auth <alias> --write --reauth`). Downloads → `Downloads/workspace-drive`. `put --sheet` uses account locale (`personal` is pt-BR: `"414,36"`, not `414.36`). `drive_migrate.py` is standalone (`cin` → `personal`).
- **OneDrive:** `onedrive put deck.pptx --to slides` (private web link), `onedrive pdf slides/deck.pptx --out d.pdf` (Office render). `rclone link --unlink` does NOT revoke personal public links (delete anonymous permission via Graph). Config: `~/.config/workspace-onedrive/`.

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
