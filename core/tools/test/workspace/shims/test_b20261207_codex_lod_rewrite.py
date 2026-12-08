# T0: Codex sliced reads (sed/head/tail) never block and unbounded cat rewrites cmd/command to LOD.
import json

from test_codex_shim import run_hook


def test_codex_sliced_reads_never_block_and_cat_rewrites_cmd_to_lod(tmp_path):
	src = tmp_path / 'mod.py'
	src.write_text('# mod\ndef f(x: int) -> int:\n    return x\n', encoding='utf-8', newline='\n')
	table = tmp_path / 'gates.txt'
	table.write_text('pre\tread\t10\tread/pre-read.py\tblocks\tinterface-first-reads\n', encoding='utf-8', newline='\n')
	for cmd in (f"sed -n '1,20p' {src}", f'head -n 20 {src}', f'tail -n 10 {src}'):
		res = run_hook({'tool_name': 'exec_command', 'tool_input': {'cmd': cmd}}, tmp_path, table)
		assert res.returncode == 0 and 'READ INTERFACE FIRST' not in res.stderr
	cat1 = run_hook({'tool_name': 'exec_command', 'tool_input': {'cmd': f'cat {src}'}}, tmp_path, table)
	assert cat1.returncode == 0 and cat1.stderr == ''
	hso = json.loads(cat1.stdout)['hookSpecificOutput']
	assert 'wos-lod/' in hso['updatedInput']['cmd'] and 'command' not in hso['updatedInput']
	cat2 = run_hook({'tool_name': 'exec_command', 'tool_input': {'cmd': f'cat {src}'}}, tmp_path, table)
	assert cat2.returncode == 0 and 'wos-lod/' not in cat2.stdout


def test_codex_long_markdown_cat_rewrites_to_outline_without_blocking(tmp_path):
	doc = tmp_path / 'LONG.md'
	doc.write_text('# Long\n\n## Section\n' + ('detail sentence about architecture and behavior.\n' * 150),
	               encoding='utf-8', newline='\n')
	table = tmp_path / 'gates.txt'
	table.write_text('pre\tread\t10\tread/md-read-lod.py\tblocks\tmd-surgical-reads\n', encoding='utf-8', newline='\n')
	res = run_hook({'tool_name': 'Bash', 'tool_input': {'command': f'cat {doc}'}}, tmp_path, table)
	assert res.returncode == 0 and 'READ OUTLINE FIRST' not in res.stderr
	hso = json.loads(res.stdout)['hookSpecificOutput']
	assert 'wos-lod/' in hso['updatedInput']['command']
