# Copilot PreToolUse hook: enforce workspace read/edit/terminal policy via canonical core/hooks.
#
# The gates are located relative to THIS file, never from the workspace root: pointing at a
# spelled-out directory left this shim calling a dead `.hooks/` after the hooks moved into core/.

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent))
from copilot_shared import (
    COMMAND_KEYS,
    PATH_KEYS,
    build_payload,
    collect_paths,
    first_string,
    forward_block,
    load_input,
    run_script,
    session_id,
)
import json


def emit_allow(message: str = "", modified_args: dict[str, Any] | None = None) -> None:
    output: dict[str, Any] = {"continue": True}
    if message:
        output["systemMessage"] = message
    if modified_args is not None:
        output["modifiedArgs"] = modified_args
    print(json.dumps(output, ensure_ascii=False))


DISPATCH = Path(__file__).resolve().parents[1] / "dispatch.py"
COMPACT = Path(__file__).resolve().parents[1] / "compact/bash-compact-rewrite.py"


def gate(payload: dict[str, Any], tool: str, root: Path, messages: list[str],
         rewritten_reads: list[str] | None = None) -> bool:
    """One dispatcher run over one canonical payload. True when it blocked."""
    result = run_script(DISPATCH, payload, tool, root)
    out = result.stdout.strip()
    if out:
        try:
            hso = json.loads(out).get("hookSpecificOutput")
            if isinstance(hso, dict):
                if isinstance(hso.get("additionalContext"), str) and hso["additionalContext"].strip():
                    messages.append(hso["additionalContext"].strip())
                fp = (hso.get("updatedInput") or {}).get("file_path")
                if rewritten_reads is not None and isinstance(fp, str) and fp and fp != payload.get("file_path"):
                    rewritten_reads.append(fp)
            else:
                messages.append(out)
        except ValueError:
            messages.append(out)
    if result.returncode == 2:
        forward_block(result)
        return True
    return False


# WHICH GATES RUN IS NO LONGER THIS FILE'S QUESTION, and the three hint sets that used to answer it
# (READ_HINTS / EDIT_HINTS / TERMINAL_HINTS) are gone with the branches they fed. They were a
# whitelist of tool names — the shape b20260901 retired when the question moved to the payload —
# and every gate order they encoded was a hand-copy of core/hooks/gates.txt. This shim now does
# only what a shim is for: turn Copilot's schema into a canonical payload, once per target.
def main() -> int:
    data = load_input()
    workspace_root = Path(data.get("cwd") or os.getcwd()).resolve()
    tool_name = str(data.get("tool_name") or "")
    tool_input = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {}
    messages: list[str] = []

    command = first_string(tool_input, COMMAND_KEYS)
    rewritten_reads: list[str] = []
    if command:
        payloads = [{"command": command, "session_id": session_id()}]
    else:
        payloads = [build_payload(p, tool_input) for p in collect_paths(workspace_root, tool_input)]

    for payload in payloads:
        if gate(payload, tool_name, workspace_root, messages, None if command else rewritten_reads):
            return 2

    modified_args: dict[str, Any] | None = None
    if command:
        compact = run_script(COMPACT, {"command": command, "session_id": session_id()}, "Bash", workspace_root)
        if compact.returncode == 0 and compact.stdout.strip():
            try:
                rewritten = json.loads(compact.stdout)["hookSpecificOutput"]["updatedInput"]["command"]
            except (ValueError, KeyError, TypeError):
                rewritten = ""
            if isinstance(rewritten, str) and rewritten and rewritten != command:
                cmd_key = next((k for k in COMMAND_KEYS if isinstance(tool_input.get(k), str)), "command")
                modified_args = {**tool_input, cmd_key: rewritten}
    elif len(rewritten_reads) == 1 and len(payloads) == 1:
        path_key = next((k for k in PATH_KEYS if isinstance(tool_input.get(k), str)), "file_path")
        modified_args = {**tool_input, path_key: rewritten_reads[0]}

    emit_allow("\n\n".join(messages), modified_args=modified_args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
