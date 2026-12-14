#!/usr/bin/env python3
# PreToolUse: Read + Write + Bash — a handoff is opened by taking it. Every other way in is refused with the one command that does it.
#
# Taking prints every pending section and deletes the file under the lock writers share
# (core/tools/wos/close/handoff.py), so the session that opens a handoff owns its threads and no
# parallel session can append into a file already handed out. A plain read would leave it pending
# for the next session too, and a direct write would skip the append that keeps another session's
# section. The shell arm checks explicit file operands and redirects against pending handoffs.
import ast
import re
import shlex
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import feature_law  # noqa: E402
from hook_input import capability, normalise, parse_stdin  # noqa: E402
from platform_law import WORKSPACE_ROOT  # noqa: E402

OUTPUTS = WORKSPACE_ROOT / 'outputs'
NAME = re.compile(r'\bhandoff-([a-z0-9-]+)\.md\b')
FILE_COMMANDS = set('cat head tail nl less more bat wc cut sort uniq jq rm mv cp tee touch truncate diff'.split())
PROGRAM_COMMANDS = {'grep', 'rg', 'sed', 'awk'}
PROGRAM_VALUES = {'-A', '-B', '-C', '-m', '--after-context', '--before-context', '--context',
                  '--max-count', '--include', '--exclude', '--exclude-dir', '-g', '--glob'}
COMMAND_PREFIXES = {'command', 'env', 'sudo', 'rtk', 'proxy', 'if', 'then', 'elif', 'else', 'do', '{', '!'}
SHELLS = {'sh', 'bash', 'zsh'}
PYTHON = re.compile(r'python(?:\d+(?:\.\d+)*)?')
TOKEN = re.compile(r'''(?P<comment>(?<![^\s;&|()])\#[^\n]*)|\\\n
    |(?P<redirect>&>>?|\d*(?:<<<|<<-?|<>|>>|>[|&]?|<&?))
    |(?P<separator>[\n;&|()])
    |(?P<word>(?:'[^']*'|"(?:\\.|[^"\\])*"|\\[^\n]|[^\s'"\\;&|<>()])+)''', re.X)


def command_parts(words: list[str]) -> tuple[str, list[str]]:
    for index, word in enumerate(words):
        if Path(word).name in COMMAND_PREFIXES or re.match(r'[A-Za-z_]\w*=', word):
            continue
        name = 'cat' if word == 'read' and words[:index] == ['rtk'] else Path(word).name
        return name, words[index + 1:]
    return '', []


def program_files(words: list[str]) -> list[str]:
    """grep, rg, sed and awk take a pattern or program before their file operands."""
    files, positional, explicit = [], [], False
    args = iter(words)
    for arg in args:
        if arg == '--':
            positional.extend(args)
            break
        option, equals, value = arg.partition('=')
        if option in ('-e', '--regexp', '--expression', '--source', '-f', '--file'):
            value = value if equals else next(args, '')
        elif arg.startswith(('-e', '-f')):
            option, value = arg[:2], arg[2:]
        elif re.fullmatch(r'-[^-]*[ef]', arg):
            option, value = '-' + arg[-1], next(args, '')
        elif option in PROGRAM_VALUES:
            if not equals:
                next(args, '')
            continue
        elif arg.startswith('-'):
            continue
        else:
            positional.append(arg)
            continue
        explicit = True
        if option in ('-f', '--file'):
            files.append(value)
    return files + (positional if explicit else positional[1:])


def commit_message_files(words: list[str]):
    args = iter(words)
    for arg in args:
        if arg == '--':
            break
        if arg == '--message' or re.fullmatch(r'-[aenqsv]*m', arg):
            next(args, '')
        elif arg in ('-F', '--file'):
            yield next(args, '')
        elif arg.startswith(('-F', '--file=')):
            yield arg[2:] if arg.startswith('-F') else arg.removeprefix('--file=')


def python_files(source: str):
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return
    for call in ast.walk(tree):
        if not isinstance(call, ast.Call):
            continue
        func = call.func
        if (isinstance(func, ast.Attribute) and isinstance(func.value, ast.Call)
                and func.attr in ('open', 'read_text', 'read_bytes', 'write_text', 'write_bytes', 'unlink')):
            call, func = func.value, func.value.func
            if not (isinstance(func, ast.Name) and func.id == 'Path'
                    or isinstance(func, ast.Attribute) and func.attr == 'Path'):
                continue
        elif not (isinstance(func, ast.Name) and func.id == 'open'
                  or isinstance(func, ast.Attribute) and func.attr == 'open'):
            continue
        file = call.args[0] if call.args else next((kw.value for kw in call.keywords if kw.arg == 'file'), None)
        if isinstance(file, ast.Constant) and isinstance(file.value, str):
            yield file.value


def shell_files(command: str, cwd: Path):
    words, heredocs, subshells = [], [], []
    redirect, position = '', 0
    # The last separator flushes a command with no trailing newline.
    command += '\n'
    while match := TOKEN.search(command, position):
        position = match.end()
        kind, raw = match.lastgroup, match.group()
        if kind == 'redirect':
            redirect = raw.lstrip('0123456789')
        elif kind == 'word':
            word, = shlex.split(raw)
            if redirect in ('<<', '<<-'):
                heredocs.append((redirect, word, words, cwd))
            elif redirect and redirect not in ('<<<', '<&'):
                yield cwd / word
            elif not redirect:
                words.append(word)
            redirect = ''
        elif kind == 'separator':
            name, args = command_parts(words)
            if name in FILE_COMMANDS:
                yield from (cwd / arg for arg in args)
            elif name in PROGRAM_COMMANDS:
                yield from (cwd / arg for arg in program_files(args))
            elif name == 'git' and args[:1] == ['commit']:
                yield from (cwd / arg for arg in commit_message_files(args[1:]))
            elif PYTHON.fullmatch(name):
                if '-c' in args and args.index('-c') + 1 < len(args):
                    index = args.index('-c')
                    args = [*python_files(args[index + 1]), *args[index + 2:]]
                yield from (cwd / arg for arg in args)
            elif name in SHELLS and args[:1] == ['-c'] and len(args) > 1:
                yield from shell_files(args[1], cwd)
            elif name == 'cd' and len(args) == 1 and raw in (';', '&', '\n') and (cwd / args[0]).is_dir():
                cwd /= args[0]
            words, redirect = [], ''
            if raw == '(':
                subshells.append(cwd)
            elif raw == ')' and subshells:
                cwd = subshells.pop()
            elif raw == '\n':
                for operator, delimiter, parts, folder in heredocs:
                    indent = r'\t*' if operator == '<<-' else ''
                    end = re.compile(rf'^{indent}{re.escape(delimiter)}\n', re.M).search(command, position)
                    if end:
                        reader, args = command_parts(parts)
                        source = command[position:end.start()]
                        script = next((arg for arg in args if arg == '-' or not arg.startswith('-')), '-')
                        if script == '-' and '-c' not in args and PYTHON.fullmatch(reader) and '-m' not in args:
                            yield from (folder / arg for arg in python_files(source))
                        elif script == '-' and '-c' not in args and reader in SHELLS:
                            yield from shell_files(source, folder)
                    position = end.end() if end else len(command)
                heredocs.clear()


def handoffs_in(command: str, cwd: str):
    """Keys of pending handoffs opened by a shell command with an explicit path."""
    if 'handoff-' not in command:
        return
    for target in shell_files(command, Path(cwd)):
        if (match := NAME.fullmatch(target.name)) and target.is_file() and target.resolve().parent == OUTPUTS:
            yield match.group(1)


def refuse(key: str) -> int:
    print(f'⛔ HANDOFF IS TAKEN, NOT READ — core/run tools/wos/handoff --take {key}', file=sys.stderr)
    return 2


def main() -> int:
    if not feature_law.is_enabled('handoff-gate'):
        return 0
    _, tool, tool_input, _, cwd = parse_stdin()
    kind = capability(tool, tool_input)
    if kind in ('read', 'write'):
        target = Path(normalise(str(tool_input.get('file_path', ''))))
        match = NAME.fullmatch(target.name)
        return refuse(match.group(1)) if match and target.parent == OUTPUTS else 0
    if kind == 'shell':
        command = str(tool_input.get('command', ''))
        key = next(handoffs_in(command, cwd), None)
        return refuse(key) if key else 0
    return 0


sys.exit(main())
