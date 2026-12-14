# Antigravity provider shim: translates Antigravity lifecycle events to canonical WOS gates.

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import feature_law
from hook_input import mark_seen, store
from platform_law import WORKSPACE_ROOT, interpreter, session_state

HOOKS = Path(__file__).resolve().parents[1]


def run_gate(script: str, payload: dict[str, Any], tool: str, extra_args: list[str] | None = None,
             extra_env: dict[str, str] | None = None) -> tuple[int, str]:
    full_path = HOOKS / script
    cmd = [interpreter(), str(full_path)] if full_path.suffix == ".py" else ["bash", str(full_path)]
    if extra_args:
        cmd.extend(extra_args)
    data = json.dumps(payload)
    env = {**os.environ, "CLAUDE_TOOL_NAME": tool, "CLAUDE_TOOL_INPUT": data, **(extra_env or {})}
    proc = subprocess.run(cmd, input=data, text=True, capture_output=True, cwd=str(WORKSPACE_ROOT),
                          env=env, check=False, encoding="utf-8")
    if proc.returncode == 0 and (payload.get("hook_event_name") == "PostToolUse"
                                 or script == "session/context-meter.py"):
        sys.stderr.write(proc.stderr)
        return 0, proc.stdout.strip()
    return proc.returncode, (proc.stderr or proc.stdout).strip()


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


def _tool_payload(name: str, args: dict[str, Any]) -> tuple[dict[str, Any] | None, str]:
    """Translate IDE (`view_file`, `write_to_file`, `replace_file_content`) and CLI
    (`read_file`, `write_file`, `edit_file`) file tool calls to canonical payloads."""
    if name in ("view_file", "read_file"):
        payload: dict[str, Any] = {"file_path": args.get("AbsolutePath" if name == "view_file" else "Path", "")}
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
        k = ("TargetFile", "TargetContent", "ReplacementContent") if name == "replace_file_content" else ("Path", "Target", "Replacement")
        return {"file_path": args.get(k[0], ""), "old_string": args.get(k[1], ""), "new_string": args.get(k[2], "")}, "Edit"
    if name in ("write_to_file", "write_file"):
        k = ("TargetFile", "CodeContent") if name == "write_to_file" else ("Path", "Content")
        return {"file_path": args.get(k[0], ""), "content": args.get(k[1], "")}, "Write"
    if name == "run_command":
        return {"command": args.get("CommandLine", ""), "cwd": args.get("Cwd")}, "Bash"
    return None, ""


# ARGUMENT NAMES ARE THIS SHIM'S JOB; THE GATE LIST IS NOT. Antigravity spells paths four
# ways; the branches produce one canonical payload for dispatch.py (gates.txt).
def _compact_command(cmd: str, sid: str) -> str:
    """Rewrite via bash-compact-rewrite.py unless AGY's ~90-char overwrite notice exceeds gain."""
    if "\n" not in cmd and cmd.strip().startswith("git ") and " status" in cmd and not any(
            op in cmd for op in ("&&", "||", ";", "|")):
        return ""
    c_rc, c_out = run_gate("compact/bash-compact-rewrite.py", {"command": cmd, "session_id": sid}, "Bash")
    try:
        got = json.loads(c_out)["hookSpecificOutput"]["updatedInput"]["command"] if c_rc == 0 and c_out else ""
    except (ValueError, KeyError, TypeError):
        return ""
    return got if isinstance(got, str) and got != cmd else ""


def pre_tool(call: dict[str, Any], sid: str) -> dict[str, Any]:
    name, args = call.get("name", ""), call.get("args") or {}
    payload, tool = _tool_payload(name, args)
    if payload is None:
        if name == "grep_search":
            payload, tool = {"path": args.get("SearchPath", "")}, "Grep"
        elif name == "find_by_name":
            payload, tool = {"path": args.get("SearchDirectory", "")}, "Glob"
        else:
            return {"decision": "allow"}
    rc, msg = run_gate("dispatch.py", {**payload, "session_id": sid}, tool)
    if rc == 2:
        return {"decision": "deny", "reason": msg or "Blocked by a workspace gate"}
    res: dict[str, Any] = {"decision": "allow"}
    if msg:
        if prose := said(msg):
            res["reason"] = prose
        if tool == "Read" and (rw := _read_rewrite(msg)) and rw != str(payload.get("file_path") or ""):
            res["overwrite"] = {"AbsolutePath" if name == "view_file" else "Path": rw}
    if name == "run_command" and (rw := _compact_command(str(payload.get("command") or ""), sid)):
        res["overwrite"] = {"CommandLine": rw}
    return res


def _spool_post_ctx(sid: str, text: str) -> None:
    folder = store(sid, "agy_post_ctx")
    entry = folder / hashlib.sha1(text.encode("utf-8")).hexdigest()[:16]
    pending = entry.with_suffix(f".{os.getpid()}")
    try:
        folder.mkdir(parents=True, exist_ok=True)
        pending.write_text(text, encoding="utf-8", newline="\n")
        os.replace(pending, entry)
    except OSError:
        pass


def _drain_post_ctx(sid: str) -> list[str]:
    drained: list[str] = []
    for kind, is_seen in (("agy_post_ctx", False), ("agy_post_seen", True)):
        try:
            entries = sorted(e for e in store(sid, kind).iterdir() if not e.suffix.startswith("."))
        except OSError:
            continue
        for entry in entries:
            claimed = entry.with_suffix(f".drain.{os.getpid()}")
            try:
                os.replace(entry, claimed)
                body = claimed.read_text(encoding="utf-8").strip()
                claimed.unlink(missing_ok=True)
            except OSError:
                continue
            if not body:
                continue
            if is_seen:
                mark_seen(sid, body)
                sys.path.insert(0, str(HOOKS / "read"))
                from chain import clear_inject_grace
                clear_inject_grace(sid, body)
            else:
                drained.append(body)
    return drained


# THE SAME RULE ON THE WAY BACK OUT (2026-09-06, b20260905). `post_tool` delegates to dispatch.py
# + post-edit.sh rather than naming tracker scripts directly.
def post_tool(call: dict[str, Any], sid: str) -> dict[str, Any]:
    name, args = call.get("name", ""), call.get("args") or {}
    payload, tool = _tool_payload(name, args)
    if tool in ("Read", "Bash") and payload is not None:
        rc, msg = run_gate("dispatch.py", {**payload, "session_id": sid, "hook_event_name": "PostToolUse"},
                           tool, extra_env={"WOS_DEFER_INJECT_SEEN": "1"})
        if rc == 0 and msg and (prose := said(msg)):
            _spool_post_ctx(sid, prose)
    elif tool in ("Write", "Edit") and payload is not None:
        p = {**payload, "session_id": sid}
        run_gate("post-edit.sh", p, tool)
        run_gate("dispatch.py", {**p, "hook_event_name": "PostToolUse"}, tool)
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
    if _first_turn_of_session(sid, data.get("invocationNum", 0)):
        run_gate("session/session-prune.py", {}, "SessionStart")
        for script in ("session/mirror-heal.py", "session/reminders.py"):
            if msg := run_gate(script, {}, "SessionStart")[1]:
                msgs.append(msg)
    rc, meter = run_gate("session/context-meter.py", {
        "session_id": sid, "transcript_path": data.get("transcriptPath"),
        "cwd": data.get("cwd") or str(WORKSPACE_ROOT),
    }, "PreInvocation")
    if rc == 0 and meter:
        msgs.append(meter)
    msgs.extend(_drain_post_ctx(sid))
    combined = "\n\n".join(m for m in msgs if m.strip())
    return {"injectSteps": [{"ephemeralMessage": combined}]} if combined else {}


def main() -> int:
    event = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        data = json.load(sys.stdin)
    except Exception:
        data = {}
    if not feature_law.is_enabled("antigravity-hooks"):
        print(json.dumps({"decision": "allow"} if event == "PreToolUse" else {}))
        return 0
    sid, res = str(data.get("conversationId") or os.getppid()), {}
    try:
        if event == "PreToolUse":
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
