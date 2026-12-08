# mail
> Read a mailbox and triage it. Provider leaf: `gmail`. Auth: `core/tools/auth/gauth.py`.

Fetch caches to `~/.config/workspace-gmail/fetch_cache.json` (`triage` re-runs offline). `attachments` uses `../attachments_util.py` (shared with `video/`, keep at tools root).

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `gmail` | — | read-only Gmail integration for workspace OS Commands: auth <alias> [--reauth], fetch [--since N] [--account A], search <q> [--account A] [--n N], read <id> [--account A], triage, sync, attachments [--id ID] |
| `gmail_attachments.py` | `download` | download and summarize Gmail attachments for Core/tools/mail/gmail |
| `gmail_fetch.py` | `get_service`, `message`, `search`, `read`, `fetch` | Gmail API auth, fetch, and MIME parse for Core/tools/mail/gmail |
| `gmail_triage.py` | `classify` | Claude API email classification for Core/tools/mail/gmail |
<!-- routing:end -->
