# Antigravity provider shim: translates Antigravity lifecycle events to canonical WOS gates.

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import feature_law
from platform_law import WORKSPACE_ROOT, interpreter, session_state

HOOKS = Path(__file__).resolve().parents[1]


def run_gate(script: str, payload: dict[str, Any], tool: str, extra_args: list[str] | None = None) -> tuple[int, str]:
    full_path = HOOKS / script
    cmd = [interpreter(), str(full_path)] if full_path.suffix == ".py" else ["bash", str(full_path)]
    if extra_args:
        cmd.extend(extra_args)
    env = {**os.environ, "CLAUDE_TOOL_NAME": tool}
    data = json.dumps(payload)
    env["CLAUDE_TOOL_INPUT"] = data
    proc = subprocess.run(cmd, input=data, text=True, capture_output=True, cwd=str(WORKSPACE_ROOT), env=env, check=False, encoding='utf-8')
    msg = (proc.stderr or proc.stdout).strip()
    return proc.returncode, msg


def said(msg: str) -> str:
    """A dispatcher's exit-0 stdout is a hookSpecificOutput document; Antigravity wants prose."""
    try:
        hso = json.loads(msg)["hookSpecificOutput"]
        if isinstance(hso, dict):
            return str(hso.get("additionalContext") or "").strip()
    except (ValueError, KeyError, TypeError):
        pass
    return msg


def _read_rewrite(msg: str) -> str:
    try:
        fp = json.loads(msg)["hookSpecificOutput"]["updatedInput"]["file_path"]
        return fp if isinstance(fp, str) else ""
    except (ValueError, KeyError, TypeError):
        return ""


def _file_payload(name: str, args: dict[str, Any]) -> tuple[dict[str, Any] | None, str]:
    """Translate IDE (`view_file`, `write_to_file`, `replace_file_content`) and CLI
    (`read_file`, `write_file`, `edit_file`) file tool calls to canonical payloads."""
    if name in ("view_file", "read_file"):
        path = args.get("AbsolutePath" if name == "view_file" else "Path", "")
        payload: dict[str, Any] = {"file_path": path}
        if args.get("StartLine") is not None:
            payload["offset"] = args["StartLine"]
            if args.get("EndLine") is not None:
                payload["limit"] = max(1, int(args["EndLine"]) - int(args["StartLine"]) + 1)
        elif args.get("EndLine") is not None:
            payload["limit"] = args["EndLine"]
        elif args.get("ByteOffset") is not None:
            payload["offset"] = args["ByteOffset"]
        return payload, "Read"
    if name in ("replace_file_content", "edit_file"):
        if name == "replace_file_content":
            return {"file_path": args.get("TargetFile", ""),
                    "old_string": args.get("TargetContent", ""),
                    "new_string": args.get("ReplacementContent", "")}, "Edit"
        return {"file_path": args.get("Path", ""),
                "old_string": args.get("Target", ""),
                "new_string": args.get("Replacement", "")}, "Edit"
    if name in ("write_to_file", "write_file"):
        if name == "write_to_file":
            return {"file_path": args.get("TargetFile", ""),
                    "content": args.get("CodeContent", "")}, "Write"
        return {"file_path": args.get("Path", ""),
                "content": args.get("Content", "")}, "Write"
    return None, ""


# ARGUMENT NAMES ARE THIS SHIM'S JOB; THE GATE LIST IS NOT. Antigravity spells paths four
# ways; the branches produce one canonical payload for dispatch.py (gates.txt).
def _compact_command(cmd: str, sid: str) -> str:
    """Rewrite via bash-compact-rewrite.py unless AGY's ~90-char overwrite notice exceeds gain."""
    if '\n' not in cmd and cmd.strip().startswith('git ') and ' status' in cmd and not any(
            op in cmd for op in ('&&', '||', ';', '|')):
        return ''
    c_rc, c_out = run_gate("compact/bash-compact-rewrite.py", {"command": cmd, "session_id": sid}, "Bash")
    try:
        got = json.loads(c_out)["hookSpecificOutput"]["updatedInput"]["command"] if c_rc == 0 and c_out else ''
    except (ValueError, KeyError, TypeError):
        return ''
    return got if isinstance(got, str) and got != cmd else ''


def pre_tool(call: dict[str, Any], sid: str) -> dict[str, Any]:
    name = call.get("name", "")
    args = call.get("args") or {}
    payload, tool = _file_payload(name, args)

    if payload is not None:
        pass
    elif name == "run_command":
        payload, tool = {"command": args.get("CommandLine", "")}, "Bash"
    elif name == "grep_search":
        payload, tool = {"path": args.get("SearchPath", "")}, "Grep"
    elif name == "find_by_name":
        payload, tool = {"path": args.get("SearchDirectory", "")}, "Glob"
    elif name == "invoke_subagent":
        subs = args.get("Subagents", [])
        txt = "\n".join(s.get("Prompt", "") for s in subs if isinstance(s, dict))
        _, msg = run_gate("read/agent-context.py",
                          {"prompt": txt, "session_id": sid, "prompt_id": sid}, "Agent")
        return {"decision": "allow", "reason": msg} if msg else {"decision": "allow"}

    if payload is None:
        return {"decision": "allow"}

    rc, msg = run_gate("dispatch.py", {**payload, "session_id": sid}, tool)
    if rc == 2:
        return {"decision": "deny", "reason": msg or "Blocked by a workspace gate"}
    res: dict[str, Any] = {"decision": "allow"}
    if msg:
        if prose := said(msg):
            res["reason"] = prose
        if tool == "Read" and (rewritten_path := _read_rewrite(msg)):
            if rewritten_path != str(payload.get("file_path") or ""):
                res["overwrite"] = {"AbsolutePath" if name == "view_file" else "Path": rewritten_path}
    if name == "run_command":
        if rewritten := _compact_command(str(payload.get("command") or ""), sid):
            res["overwrite"] = {"CommandLine": rewritten}
    return res


# THE SAME RULE ON THE WAY BACK OUT (2026-09-06, b20260905). `post_tool` delegates to dispatch.py
# + post-edit.sh rather than naming tracker scripts directly.
def post_tool(call: dict[str, Any], sid: str) -> dict[str, Any]:
    name = call.get("name", "")
    args = call.get("args") or {}
    payload, tool = _file_payload(name, args)
    if tool == "Read" and payload is not None:
        run_gate("dispatch.py", {**payload, "session_id": sid,
                                 "hook_event_name": "PostToolUse"}, "Read")
    elif tool in ("Write", "Edit") and payload is not None:
        p = {**payload, "session_id": sid}
        run_gate("post-edit.sh", p, tool)
        run_gate("dispatch.py", {**p, "hook_event_name": "PostToolUse"}, tool)
    elif name == "run_command":
        run_gate("dispatch.py", {"command": args.get("CommandLine", ""), "session_id": sid,
                                 "hook_event_name": "PostToolUse"}, "Bash")
    return {}


def _first_turn_of_session(sid: str, inv_num: int) -> bool:
    """Antigravity resets invocationNum to 1 on every user turn, so track SessionStart per sid."""
    if not sid:
        return inv_num == 1
    marker = session_state(f"agy_session_start_{sid}")
    if marker.exists():
        return False
    try:
        marker.touch()
    except OSError:
        pass
    return True


def pre_invocation(data: dict[str, Any]) -> dict[str, Any]:
    msgs: list[str] = []
    sid = str(data.get("conversationId", ""))
    inv_num = data.get("invocationNum", 0)
    if _first_turn_of_session(sid, inv_num):
        run_gate("session/session-prune.py", {}, "SessionStart")
        for script in ("session/mirror-heal.py", "session/reminders.py"):
            _, msg = run_gate(script, {}, "SessionStart")
            if msg:
                msgs.append(msg)
    _, meter = run_gate("session/context-meter.py",
                        {"session_id": sid, "conversationId": sid, "cwd": str(WORKSPACE_ROOT)},
                        "PreInvocation")
    if meter:
        msgs.append(meter)
    combined = "\n\n".join(m for m in msgs if m.strip())
    return {"injectSteps": [{"ephemeralMessage": combined}]} if combined else {}


def main() -> int:
    event = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        data = json.load(sys.stdin)
    except Exception:
        data = {}

    if not feature_law.is_enabled("antigravity-hooks"):
        empty: dict[str, Any] = {"decision": "allow"} if event == "PreToolUse" else {}
        print(json.dumps(empty))
        return 0

    sid = str(data.get("conversationId") or os.getppid())
    res: dict[str, Any] = {}
    try:
        if event == "PreToolUse":
            # Its shell carries no session id: git (core/hooks/git/git) finds this host among its ancestors.
            sys.path.insert(0, str(HOOKS / "git"))
            import wrapper
            wrapper.register(sid, os.getppid())
            res = pre_tool(data.get("toolCall") or {}, sid)
        elif event == "PostToolUse":
            res = post_tool(data.get("toolCall") or {}, sid)
        elif event == "PreInvocation":
            res = pre_invocation(data)
    except Exception as exc:
        sys.stderr.write(f"Antigravity shim error ({event}): {exc}\n")
        res = {"decision": "allow"} if event == "PreToolUse" else {}

    print(json.dumps(res, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
