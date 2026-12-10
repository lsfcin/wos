#!/usr/bin/env python3
# UserPromptSubmit — say what the next turn costs, once per threshold crossed.
#
# The session cannot see its own size, so the decision to hand off is made blind and
# usually made late. This reads the size the API already reported on the last assistant
# turn (input + cache read + cache write) and announces the two thresholds in limits.env.
# Zero model tokens until a threshold is crossed, and it never blocks a prompt.
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))  # notify.py and transcript.py, beside this

import feature_law  # noqa: E402
import notify  # noqa: E402
import transcript  # noqa: E402
from file_law import load_limits  # noqa: E402
from hook_input import parse_stdin  # noqa: E402
from platform_law import session_state  # noqa: E402

# The meter names /roundup and nothing else. Where the resume prompt lands is the skill's
# business (core/skills/handoff.md → session-owned output); repeating the path here would put
# the same fact in two files and hand the agent a second thing to decide about.


def state_file(session_id: str) -> str:
	return str(session_state(f'claude_ctx_meter_{session_id}.txt'))


def announced(session_id: str) -> int:
	try:
		with open(state_file(session_id), encoding='utf-8') as f:
			return int(f.read().strip() or 0)
	except (OSError, ValueError):
		return 0


def mark(session_id: str, threshold: int) -> None:
	try:
		with open(state_file(session_id), 'w', encoding='utf-8', newline='\n') as f:
			f.write(str(threshold))
	except OSError:
		pass


def compacted_state_file(session_id: str) -> str:
	return str(session_state(f'claude_ctx_compacted_{session_id}.txt'))


def announced_compaction(session_id: str) -> bool:
	try:
		with open(compacted_state_file(session_id), encoding='utf-8') as f:
			return f.read().strip() == '1'
	except (OSError, ValueError):
		return False


def mark_compaction(session_id: str) -> None:
	try:
		with open(compacted_state_file(session_id), 'w', encoding='utf-8', newline='\n') as f:
			f.write('1')
	except OSError:
		pass


def orchestrate_state_file(session_id: str) -> Path:
	return session_state(f'claude_orch_remind_{session_id}.txt')


def maybe_remind_orchestrate(session_id: str, ctx: int) -> str:
	if ctx != 0 or not feature_law.is_enabled('orchestrate-reminder'):
		return ''
	marker = orchestrate_state_file(session_id)
	if marker.exists():
		return ''
	try:
		marker.write_text('1', encoding='utf-8', newline='\n')
	except OSError:
		return ''
	return ('[orchestrate] Multi-file edit, >10 tool calls, heavy search/logs, or >1 '
	        'independent subtask? Load /orchestrate (target <=100k, worker <=75k) '
	        'before reading code; skip for <=2-step tasks.')


def message(ctx: int, crossed: int, loud: int, hard: int = 0) -> str:
	size = f'{ctx // 1000}k'
	if hard and crossed >= hard:
		return (f'CONTEXT WINDOW: {size} used — 130k hard limit reached (~2x turn cost). '
		        'Stop new work and run /roundup now.')
	if crossed >= loud:
		return (f'CONTEXT WINDOW: {size} used — 100k healthy target, 130k hard limit. '
		        'Pass 100k only to close a solid stopping point, then run /roundup.')
	return (f'CONTEXT WINDOW: {size} used — healthy target is 100k. Delegate heavy work or '
	        'plan a stopping point to run /roundup; if nearly done, ignore this.')


def main() -> None:
	raw, _tool, _tool_input, session_id, cwd = parse_stdin()
	path = transcript.find(raw, session_id, cwd)
	ctx = transcript.last_context(path) if path else 0
	if reminder := maybe_remind_orchestrate(session_id, ctx):
		print(reminder)
	if not feature_law.is_enabled('context-meter') or not path:
		return  # switched off or no transcript: nothing to measure
	if transcript.is_compacted(path) and not announced_compaction(session_id):
		mark_compaction(session_id)
		print('⚠️ CONTEXTO AUTOCOMPACTADO PELO HARNESS: O histórico anterior foi sumarizado. '
		      'Recomenda-se rodar /roundup e abrir nova sessão para manter a precisão.')
		notify.tell(f'{Path(cwd).name or "workspace"}: sessão foi autocompactada pelo harness. '
		            f'Hora de fechar com /roundup.')
	limits = load_limits()
	warn, loud, hard = limits.get('CTX_WARN', 0), limits.get('CTX_LOUD', 0), limits.get('CTX_HARD', 0)
	crossed = max((t for t in (warn, loud, hard) if t and ctx >= t), default=0)
	if not crossed or crossed <= announced(session_id):
		return
	mark(session_id, crossed)
	window = transcript.context_limit(path)
	native = str(raw.get('model', '')).startswith('gpt-') or bool(window) or Path(path).name.startswith('rollout-')
	if native:
		limit = f'{window:,}' if window else 'não disponível'
		if hard and crossed >= hard:
			print(f'CONTEXT WINDOW: última entrada {ctx:,} (limite 130k); janela {limit}. '
			      'Pare trabalho novo e execute /roundup agora.')
		elif crossed >= loud:
			print(f'CONTEXT WINDOW: última entrada {ctx:,} (meta saudável 100k, limite 130k); janela {limit}. '
			      'Só passe de 100k para fechar um ponto de parada e execute /roundup.')
		else:
			print(f'CONTEXT WINDOW: última entrada {ctx:,} (meta saudável 100k); janela {limit}. '
			      'Em um ponto de parada, execute /roundup; se estiver quase pronto, termine.')
	else:
		print(message(ctx, crossed, loud, hard))
	# The close offer is one of the five things that only ever reached agent-facing writing
	# (/ROADMAP.md § Cost). It is already once-per-threshold here, so it needs no moment of its
	# own — and a hook at the end of every response would have to invent a reason to stay quiet.
	# The two wordings differ because the two readers do: the line above is an instruction to an
	# agent mid-thread, this one is a fact for Lucas wherever he is.
	if not native:
		notify.tell(f'{Path(cwd).name or "workspace"}: contexto em {ctx // 1000}k — daqui pra frente '
		            f'cada turno custa mais e não volta a baratear. Hora de fechar com /roundup.')



if __name__ == '__main__':
	try:
		main()
	except Exception:
		pass  # a meter must never cost a prompt
	sys.exit(0)
