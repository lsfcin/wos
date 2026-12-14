# Codex lifecycle adapter: translate tool payloads and reuse the canonical WOS dispatcher.
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent / 'read')]
import dispatch
import hook_input
from chain import EXEMPT_NAMES
from patch import changes

SHELL_SYNTAX = re.compile(
    r"""'[^']*'|"(?:\\.|[^"\\])*"|\\."""
    r"""|(?P<discard>(?<![^\s;&|])\#[^\n]*|(?:(?<![^\s;&|])\d+)?"""
    r"""(?:>[ \t]*/dev/null|[<>]&[ \t]*\d+)(?=$|[\s;&|]))"""
    r"""|(?P<split>&&|\|\||[;|]|$)|(?P<unsafe>[&<>()>])""",
)


def _shell_segments(command: str) -> list[tuple[list[str], str]]:
    """Split unquoted operators and retain them for working-directory tracking."""
    if any(token in command for token in ('$(', '`', '\n')):
        return []
    segments, parts, start = [], [], 0
    try:
        for match in SHELL_SYNTAX.finditer(command):
            if match.lastgroup == 'unsafe':
                return []
            if not match.lastgroup:
                continue
            parts.append(command[start:match.start()])
            start = match.end()
            if match.lastgroup == 'split':
                if words := shlex.split(' '.join(parts)):
                    segments.append((words, match.group()))
                parts.clear()
    except ValueError:
        return []
    return segments


def shell_commands(command: str) -> list[list[str]]:
    return [words for words, _ in _shell_segments(command)]


def rewritable(command: str) -> bool:
    return not re.search(r'[|;<>#$*?\[~{}]', command) and bool(segments := shell_commands(command)) and all(
        (parts := read_command(seg)) and Path(parts[0]).name == 'cat' for seg in segments
    )


def read_command(parts: list[str]) -> list[str]:
    if parts[:2] == ['rtk', 'read']:
        parts = ['cat', *parts[2:]]
    elif parts[:2] == ['rtk', 'proxy']:
        parts = parts[2:]
    name = Path(parts[0]).name if parts else ''
    if name == 'sed' and any(p.startswith(('-i', '--in-place')) for p in parts[1:]):
        return []
    return parts if name in ('cat', 'head', 'tail', 'sed') else []


def shell_reads(command: str, cwd: str) -> list[dict]:
    result, previous = [], ''
    for parts, separator in _shell_segments(command):
        if (parts[0] == 'cd' and len(parts) == 2 and separator in ('&&', ';')
                and previous != '|' and (Path(cwd) / parts[1]).is_dir()):
            cwd = str(Path(cwd) / parts[1])
        previous = separator
        parts = read_command(parts)
        if not parts:
            continue
        bounded = Path(parts[0]).name in ('head', 'tail', 'sed')
        for token in parts[1:]:
            path = (Path(cwd) / token).resolve()
            if token.startswith('-') or not path.is_file():
                continue
            item = {'file_path': str(path), 'offset': 1} if bounded else {'file_path': str(path)}
            if item not in result:
                result.append(item)
    return result


def rewrite_shell_reads(command: str, cwd: str, rewrites: dict[str, str]) -> str | None:
    """Replace unbounded cat/rtk-read file tokens with their LOD paths, or None if unchanged."""
    if not rewrites or not rewritable(command):
        return None
    changed, out_segments = False, []
    for seg in shell_commands(command):
        first_arg = len(seg) - len(read_command(seg)) + 1
        new_seg = seg[:first_arg]
        for tok in seg[first_arg:]:
            key = str((Path(cwd) / tok).resolve()) if not tok.startswith('-') else ''
            changed |= key in rewrites
            new_seg.append(rewrites.get(key, tok))
        out_segments.append(shlex.join(new_seg))
    return ' && '.join(out_segments) if changed else None


def _response_status(response) -> bool | None:
    if isinstance(response, dict):
        return not (response.get('isError') or response.get('error')) and response.get('exit_code', response.get('exitCode')) == 0
    if not isinstance(response, str):
        return False
    m = re.search(r'^Process exited with code (\d+)(?:\s|$)', response, re.MULTILINE)
    return m.group(1) == '0' if m else None


def succeeded(raw: dict) -> bool:
    """Accept an exit status, or prove a stdout-only native cat returned the whole file."""
    response = raw.get('tool_response')
    if (explicit := _response_status(response)) is not None:
        return explicit
    data = raw.get('tool_input') or {}
    command = str(data.get('command') or data.get('cmd') or '')
    if any(op in command for op in '|;'):
        return False
    commands, expected = shell_commands(command), []
    cwd = Path(raw.get('cwd') or os.getcwd())
    lines = [ln for ln in response.splitlines()[:3] if ln.strip()]
    try:
        for parts in commands:
            parts = read_command(parts)
            cmd = Path(parts[0]).name if parts else ''
            if cmd in ('head', 'tail', 'sed'):
                files = [cwd / t for t in parts[1:] if not t.startswith('-') and (cwd / t).is_file()]
                if not files or any(p.name in EXEMPT_NAMES for p in files) or not any(ln in p.read_text(encoding='utf-8') for p in files for ln in lines):
                    return False
            elif cmd == 'cat' and len(parts) >= 2 and not any(t.startswith('-') for t in parts[1:]):
                expected.extend((cwd / t).read_text(encoding='utf-8') for t in parts[1:])
            else:
                return False
    except (OSError, UnicodeError):
        return False
    return bool(commands) and (not expected or response == ''.join(expected))


def invoke(raw: dict, rel: str, messages: list[str], updated_input: dict | None = None) -> int:
    os.environ['CLAUDE_TOOL_INPUT'] = json.dumps(raw)
    os.environ['CLAUDE_TOOL_NAME'] = str(raw.get('tool_name', ''))
    code, out, err = dispatch.run_gate(rel)
    sys.stderr.write(err)
    if code == 0:
        dispatch.collect(out, messages, updated_input)
    return code


def main() -> int:
    raw = json.load(sys.stdin)
    if not isinstance(raw, dict) or not raw.get('session_id'):
        print('WOS: Codex hook requires a session-stable session_id', file=sys.stderr)
        return 1
    event, tool = raw.get('hook_event_name', 'PreToolUse'), str(raw.get('tool_name', ''))
    data = raw.get('tool_input') or {}
    messages, notices, failed = [], [], False
    lifecycle = {
        'SessionStart': ['session/session-prune.py', 'session/mirror-heal.py', 'session/reminders.py'],
        'PreCompact': ['session/precompact-wipe.py'],
        'UserPromptSubmit': ['session/context-meter.py', 'session/downloads.py', 'session/turn.py'],
    }
    if scripts := lifecycle.get(event):
        for rel in scripts:
            failed |= invoke(raw, rel, messages) != 0
        dispatch.emit(messages, event)
        return int(failed)
    if event not in ('PreToolUse', 'PostToolUse') or not isinstance(data, dict):
        return 0
    post = event == 'PostToolUse'
    raw['cwd'] = cwd = str((Path(raw.get('cwd') or os.getcwd()) / (data.get('workdir') or '.')).resolve())
    response = raw.get('tool_response')
    if post and isinstance(response, dict) and (
            response.get('isError') or response.get('error') or response.get('exit_code') not in (None, 0)):
        return 0
    command = str(data.get('command') or data.get('cmd') or '')
    if post and command and tool != 'apply_patch' and _response_status(response) is False:
        return 0
    is_patch = tool == 'apply_patch' or command.lstrip().startswith('*** Begin Patch')
    if is_patch:
        try:
            items = [(tool, item) for item in changes(command, cwd, after=post)]
        except (ValueError, OSError) as error:
            print(f'WOS PATCH: {error}', file=sys.stderr)
            return 1 if post else 2
    elif command:
        reads = shell_reads(command, cwd) if not post or succeeded(raw) else []
        if not post and not rewritable(command):
            for item in reads:
                item.setdefault('offset', 1)
        items = [('Read', item) for item in reads]
        if not (reads and all(Path(i['file_path']).name in EXEMPT_NAMES for i in reads)
                and all(read_command(p) for p in shell_commands(command))):
            items.insert(0 if post else len(items), ('Bash', {**data, 'command': command}))
    else:
        data = dict(data)
        if path := data.get('file_path') or data.get('path'):
            data['file_path'] = str((Path(cwd) / path).resolve())
        items = [(tool, data)]
    updated_input, read_rewrites, is_shell = {}, {}, bool(command) and not is_patch
    for name, item in items:
        payload = {**raw, 'tool_name': name, 'tool_input': item}
        item_update: dict | None = None if post else ({} if is_shell and name == 'Read' else (None if is_shell else updated_input))
        code = invoke(payload, 'dispatch.py', messages, item_update)
        if code == 2:
            return 2
        failed |= code != 0
        if item_update and is_shell and name == 'Read' and item_update.get('file_path'):
            read_rewrites[item['file_path']] = item_update['file_path']
        if post and hook_input.capability(name, item) == 'write' and Path(item.get('file_path', '')).is_file():
            done = subprocess.run(['bash', str(HERE.parent / 'post-edit.sh')], input=json.dumps(payload), capture_output=True, text=True, encoding='utf-8')
            sys.stderr.write(done.stderr)
            try:
                json.loads(done.stdout)
                dispatch.collect(done.stdout, messages)
            except ValueError:
                if done.stdout.strip():
                    notices.append(done.stdout.strip())
            failed |= done.returncode != 0
    hso = {'hookEventName': event}
    if not post and is_shell:
        rewritten = rewrite_shell_reads(command, cwd, read_rewrites)
        if not rewritten and (not reads or rewritable(command)):
            compact = {}
            invoke({**raw, 'tool_name': 'Bash', 'tool_input': {**data, 'command': command}}, 'compact/bash-compact-rewrite.py', [], compact)
            rewritten = compact.get('command')
        if rewritten:
            updated_input = {'command' if 'command' in data or 'cmd' not in data else 'cmd': rewritten}
            hso['permissionDecision'] = 'allow'
    if messages:
        hso['additionalContext'] = '\n'.join(dict.fromkeys(messages))
    if updated_input:
        hso['updatedInput'] = {**data, **updated_input}
    result = {'hookSpecificOutput': hso} if messages or updated_input else {}
    if notices:
        result['systemMessage'] = '\n'.join(dict.fromkeys(notices))
    if result:
        print(json.dumps(result))
    return int(failed)

if __name__ == '__main__':
    sys.exit(main())
