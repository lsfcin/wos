# vcs
> Coverage for `core/hooks/git/`: branch shape, push diagnosis, and the mirror a pull leaves stale.

**Import traps:** named `vcs/` (not `git/`) so PEP 420 doesn't shadow `import git`; shared fixtures live in `vcs_repos.py` (not `conftest.py`) so bare `from conftest import WORKSPACE_ROOT` isn't shadowed on `sys.path`.

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `test_auto_push.py` | — | T0 the auto-push hook's diagnosis. core/hooks/post-commit is the only place most sessions ever learn that pushing failed, so what it names as the cause is the whole of what the operator knows. |
| `test_b20260901_a_mirror_never_reaches_the_machine_that_pulled_it.py` | — | b20260901-a-mirror-never-reaches-the-machine-that-pulled-it regression. |
| `test_b20261120_lock_blocks_readonly.py` | — | b20261120-lock-blocks-readonly regression: a git command that only reads passes the branch lock, whoever holds the repo. Since 2026-11-24 git is judged by its wrapper (conftest puts it on PATH), never by the command's text. |
| `test_b20261121_branch_name_not_feature.py` | — | b20261121-branch-name-not-feature regression: a branch is named for its work, by whoever takes the repo. |
| `test_b20261121_script_write_free_repo.py` | — | b20261121-script-write-free-repo regression: a script write into a free repo is refused when its text shows it, and owned by its session when it does not. |
| `test_b20261124_take_readonly.py` | `readonly` | b20261124-take-readonly regression: a git dir the session cannot write is named as such, by take and by the close, and nobody is made its owner. A Codex sandbox mounted .git read-only and take called it a divergence. |
| `test_branch_debt.py` | — | T0 the branch-debt signals: a repo is a finding when work lives in only one place, and never otherwise. Zero-token, runs in verify-fast. |
| `test_git_wrapper.py` | `held`, `git`, `staged` | T1 git wrapper (core/hooks/git/SPECS.md): agent git calls on unheld repos are refused; humans pass. |
| `test_lock.py` | — | T1 branch lock (core/hooks/git/SPECS.md): one agent session per repo, people never gated. |
| `test_move.py` | — | T1 wos/move: a governed repo moves with its lock and its dirt, and a raw `mv` of one is refused. |
| `test_outbox.py` | — | b20261121-drive-by-lock regression: a note for another repo's ISSUES.md or ROADMAP.md waits in its outbox, and a session holds one repo unless it says --multi. |
| `vcs_repos.py` | `git`, `commit`, `repo`, `cloned` | The git repos every vcs case needs, built once instead of per file. |
<!-- routing:end -->
