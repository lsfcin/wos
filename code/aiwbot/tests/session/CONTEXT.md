# session
> Which session a message belongs to, and everything the bot remembers about it.
> spec: none

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `__init__.py` | — | **facade** — marks tests/session as a package. |
| `test_registry.py` | `store` | free unit test: scopes (session vs NEW), last-used defaults, message maps. |
| `test_resume.py` | — | free unit test: /resume picker list/label/pagination assembly. |
| `test_sessions.py` | `two_backends`, `list_sessions`, `session_detail` | free unit test: cross-backend /resume aggregation + registry adopt/mode. |
<!-- routing:end -->
