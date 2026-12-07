# T0 interface invariants: no generated stubs tracked in git; jsconfig.json never carries emit keys.
import json
import subprocess
from pathlib import Path

from conftest import WORKSPACE_ROOT
from platform_law import rel

EMIT_KEYS = {"declaration", "emitDeclarationOnly", "outDir", "declarationDir"}


def _tracked(*patterns: str) -> list[Path]:
    out = subprocess.run(
        ["git", "ls-files", "-z", *patterns],
        cwd=WORKSPACE_ROOT, capture_output=True, text=True, check=True, encoding='utf-8'
    ).stdout
    return [WORKSPACE_ROOT / p for p in out.split("\0") if p]


def test_tracked_jsconfigs_carry_no_emit_keys() -> None:
    for cfg in _tracked("*jsconfig.json"):
        opts = json.loads(cfg.read_text(encoding="utf-8")).get("compilerOptions", {})
        offenders = EMIT_KEYS & set(opts)
        assert not offenders, (
            f"{cfg.relative_to(WORKSPACE_ROOT)} declares {sorted(offenders)} — silently ignored by tsc"
        )


def test_no_generated_stub_is_tracked() -> None:
    """Generated interface stubs are ephemeral wos-lod/ caches, never tracked in git."""
    tracked = _tracked("*.pyi", "*.d.ts", "*.dart.api", "*.texif")
    assert not tracked, "\n".join(rel(p) for p in tracked)
