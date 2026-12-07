# T0 spec-read-gate and spec/scan (inline `status: locked` + `parents[3]`): locked specs arm the gate.
import os
import subprocess
import sys
from pathlib import Path

from conftest import WORKSPACE_ROOT
from platform_law import interpreter

GATE = WORKSPACE_ROOT / 'core/hooks/read/spec-read-gate.py'


def _load_spec_gate():
    import importlib.util
    spec = importlib.util.spec_from_file_location('spec_read_gate', GATE)
    mod = importlib.util.module_from_spec(spec)
    # Prevent sys.exit(main()) at module bottom from running on import
    orig_exit = sys.exit
    sys.exit = lambda *a, **kw: None
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.exit = orig_exit
    return mod


def test_find_spec_module_recognizes_standalone_and_inline_status(tmp_path):
    mod = _load_spec_gate()
    for name, header in (
        ('standalone', '# SPEC\nstatus: locked\n## Inputs\n'),
        ('inline', '# SPEC\nspec-version: 0 status: locked verify: none\n## Inputs\n'),
    ):
        d = tmp_path / name
        d.mkdir()
        (d / 'CONTEXT.md').write_text('# m\n> d\n> spec: SPECS.md\n', encoding='utf-8', newline='\n')
        (d / 'SPECS.md').write_text(header, encoding='utf-8', newline='\n')
        _, _, status = mod.find_spec_module(d / 'app.py')
        assert status == 'locked', name


def test_find_spec_module_ignores_status_inside_body_sections(tmp_path):
    mod = _load_spec_gate()
    d = tmp_path / 'body_only'
    d.mkdir()
    (d / 'CONTEXT.md').write_text('# m\n> d\n> spec: SPECS.md\n', encoding='utf-8', newline='\n')
    (d / 'SPECS.md').write_text('# SPEC\n\n## Notes\nstatus: locked in prose\n', encoding='utf-8', newline='\n')
    _, _, status = mod.find_spec_module(d / 'app.py')
    assert status == 'draft'


def test_wos_spec_scan_runs_and_reports_aiwbot_frontend_locked():
    proc = subprocess.run(
        [interpreter(), str(WORKSPACE_ROOT / 'core/tools/wos/spec/scan')],
        capture_output=True, text=True, cwd=str(WORKSPACE_ROOT), encoding='utf-8', check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert any(line.startswith('locked') and 'code/aiwbot/frontend' in line
               for line in proc.stdout.splitlines()), proc.stdout
