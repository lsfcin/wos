# T0: Antigravity provider shim unit test suite.
import json
import os
import subprocess
import uuid

import pytest

from conftest import WORKSPACE_ROOT
from platform_law import interpreter
from test_context_chain_scope import context_chain_scope, full_context_chain  # noqa: F401 — registers the fixture

SHIM = WORKSPACE_ROOT / "core/hooks/antigravity/antigravity_policy.py"


def _run_shim(event: str, payload: dict, env: dict | None = None) -> dict:
    env = dict(os.environ if env is None else env)
    # Git installation is outside the shim contract. Branch lock has its own tests.
    env['WOS_FEATURES_OFF'] = ','.join(filter(None, (env.get('WOS_FEATURES_OFF'), 'branch-lock')))
    proc = subprocess.run(
        [interpreter(), str(SHIM), event],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        cwd=str(WORKSPACE_ROOT),
        env=env, encoding='utf-8'
    )
    assert proc.returncode == 0, f"Shim failed: {proc.stderr}"
    return json.loads(proc.stdout) if proc.stdout.strip() else {}


def test_feature_toggle_disabled(monkeypatch):
    monkeypatch.setenv("WOS_FEATURES_OFF", "antigravity-hooks")
    res = _run_shim("PreToolUse", {
        "conversationId": str(uuid.uuid4()),
        "toolCall": {"name": "run_command", "args": {"CommandLine": "ls"}},
    })
    assert res == {"decision": "allow"}


def test_pre_tool_run_command_allowed():
    sid = str(uuid.uuid4())
    res = _run_shim("PreToolUse", {
        "conversationId": sid,
        "toolCall": {"name": "run_command", "args": {"CommandLine": "echo 'hello world'"}},
    })
    assert res.get("decision") == "allow"


@pytest.mark.usefixtures('full_context_chain')
def test_pre_tool_run_command_blocked_context_gate():
    sid = str(uuid.uuid4())
    cmd = "wc -l core/hooks/brain/brain_attention.py"
    res = _run_shim("PreToolUse", {
        "conversationId": sid,
        "toolCall": {"name": "run_command", "args": {"CommandLine": cmd}},
    })
    assert res.get("decision") == "deny"
    assert "CONTEXT GATE" in res.get("reason", "")


@pytest.mark.usefixtures('full_context_chain')
def test_pre_tool_run_command_warns_heredoc():
    sid = str(uuid.uuid4())
    cmd = "cat << 'EOF' > outputs/notes.md\nsome content\nEOF"
    res = _run_shim("PreToolUse", {
        "conversationId": sid,
        "toolCall": {"name": "run_command", "args": {"CommandLine": cmd}},
    })
    assert res.get("decision") == "allow"
    assert "UNGATED WRITE" in res.get("reason", "")


@pytest.mark.usefixtures('full_context_chain')
def test_pre_tool_view_file_unseen_subtree_blocked():
    sid = str(uuid.uuid4())
    target = WORKSPACE_ROOT / "core/hooks/brain/brain_attention.py"
    res = _run_shim("PreToolUse", {
        "conversationId": sid,
        "toolCall": {"name": "view_file", "args": {"AbsolutePath": str(target)}},
    })
    assert res.get("decision") == "deny"
    assert "CONTEXT GATE" in res.get("reason", "") or "READ INTERFACE FIRST" in res.get("reason", "")


@pytest.mark.usefixtures('full_context_chain')
def test_pre_tool_grep_search_unseen_subtree_blocked():
    sid = str(uuid.uuid4())
    target = WORKSPACE_ROOT / "core/hooks/brain"
    res = _run_shim("PreToolUse", {
        "conversationId": sid,
        "toolCall": {"name": "grep_search", "args": {"SearchPath": str(target), "Query": "test"}},
    })
    assert res.get("decision") == "deny"
    assert "CONTEXT GATE" in res.get("reason", "")


def test_pre_tool_write_to_file_size_gate_blocked():
    sid = str(uuid.uuid4())
    target = WORKSPACE_ROOT / "core/hooks/test_large_file.py"
    long_content = "# Description\n" + "\n".join(f"x_{i} = {i}" for i in range(250))
    res = _run_shim("PreToolUse", {
        "conversationId": sid,
        "toolCall": {"name": "write_to_file", "args": {"TargetFile": str(target), "CodeContent": long_content}},
    })
    assert res.get("decision") == "deny"
    assert "SIZE GATE" in res.get("reason", "") or "CONTEXT GATE" in res.get("reason", "")


def test_post_tool_view_file_records_tracker():
    sid = str(uuid.uuid4())
    target = WORKSPACE_ROOT / "core/hooks/antigravity/CONTEXT.md"
    res = _run_shim("PostToolUse", {
        "conversationId": sid,
        "toolCall": {"name": "view_file", "args": {"AbsolutePath": str(target)}},
    })
    assert res == {}


def test_pre_invocation_injects_agy_context_meter_once(tmp_path):
    (tmp_path / 'agy_session_start_test-agy').touch()
    env = {**os.environ, 'HOME': str(tmp_path), 'USERPROFILE': str(tmp_path),
           'WOS_SESSION_STATE': str(tmp_path), 'WOS_FEATURES_OFF': 'notify,orchestrate-reminder'}
    payload = {'conversationId': 'test-agy', 'invocationNum': 2, 'transcriptPath': '~/custom.jsonl'}
    turn = {'step_index': 340, 'type': 'PLANNER_RESPONSE', 'input_tokens': 2772, 'cache_read_tokens': 72228}
    (tmp_path / 'custom.jsonl').write_text(json.dumps(turn) + '\n', encoding='utf-8', newline='\n')
    first = _run_shim('PreInvocation', payload, env=env)
    assert first['injectSteps'][0]['ephemeralMessage'].startswith('CONTEXT WINDOW: 75k used')
    assert _run_shim('PreInvocation', payload, env=env) == {}


def test_pre_invocation_runs_session_start_once_per_conversation(tmp_path):
    sid = str(uuid.uuid4())
    env = {**os.environ, "WOS_SESSION_STATE": str(tmp_path)}
    first = _run_shim("PreInvocation", {"conversationId": sid, "invocationNum": 1}, env=env)
    second = _run_shim("PreInvocation", {"conversationId": sid, "invocationNum": 1}, env=env)
    assert (tmp_path / f"agy_session_start_{sid}").exists()
    # First turn may inject SessionStart reminders; second turn with invocationNum=1 must not repeat them.
    second_text = "\n".join(s.get("ephemeralMessage", "") for s in second.get("injectSteps", []))
    assert "REMINDER —" not in second_text
    assert isinstance(first, dict)


@pytest.mark.usefixtures('full_context_chain')
def test_pre_tool_find_by_name_unseen_subtree_blocked():
    sid = str(uuid.uuid4())
    target = WORKSPACE_ROOT / "core/hooks/brain"
    res = _run_shim("PreToolUse", {
        "conversationId": sid,
        "toolCall": {"name": "find_by_name", "args": {"SearchDirectory": str(target), "Pattern": "*"}},
    })
    assert res.get("decision") == "deny"
    assert "CONTEXT GATE" in res.get("reason", "")


def test_agents_hooks_json_schema_valid():
    hooks_file = WORKSPACE_ROOT / ".agents/hooks.json"
    assert hooks_file.exists()
    data = json.loads(hooks_file.read_text(encoding="utf-8"))
    assert "workspace-policy" in data
    policy = data["workspace-policy"]

    for event in ("PreToolUse", "PostToolUse"):
        if event in policy:
            assert isinstance(policy[event], list)
            for item in policy[event]:
                assert "matcher" in item, f"{event} item missing matcher"
                assert "hooks" in item, f"{event} item missing hooks list"
                for h in item["hooks"]:
                    assert "command" in h, f"{event} handler missing command"

    for event in ("PreInvocation", "PostInvocation", "Stop"):
        if event in policy:
            assert isinstance(policy[event], list)
            for item in policy[event]:
                assert "command" in item, f"{event} flat handler must specify command"
                assert "hooks" not in item, f"{event} must not nest hooks list"
                assert "matcher" not in item, f"{event} must not specify matcher"


@pytest.mark.usefixtures('full_context_chain')
def test_cli_read_file_and_bash_context_gate_integration():
    sid = str(uuid.uuid4())
    target = WORKSPACE_ROOT / "core/hooks/brain/brain_attention.py"
    blocked = _run_shim("PreToolUse", {
        "conversationId": sid,
        "toolCall": {"name": "read_file", "args": {"Path": str(target)}},
    })
    assert blocked.get("decision") == "deny"
    assert "CONTEXT GATE" in blocked.get("reason", "")

    for rel_ctx in ("core/CONTEXT.md", "core/hooks/CONTEXT.md", "core/hooks/brain/CONTEXT.md"):
        ctx = WORKSPACE_ROOT / rel_ctx
        assert _run_shim("PostToolUse", {
            "conversationId": sid,
            "toolCall": {"name": "read_file", "args": {"Path": str(ctx)}},
        }) == {}

    bash_ok = _run_shim("PreToolUse", {
        "conversationId": sid,
        "toolCall": {"name": "run_command", "args": {"CommandLine": "wc -l core/hooks/brain/brain_attention.py"}},
    })
    assert bash_ok.get("decision") == "allow"


def test_cli_write_file_and_edit_file_reach_gates():
    sid = str(uuid.uuid4())
    target = WORKSPACE_ROOT / "core/hooks/test_large_cli_file.py"
    long_content = "# Description\n" + "\n".join(f"x_{i} = {i}" for i in range(250))
    write_res = _run_shim("PreToolUse", {
        "conversationId": sid,
        "toolCall": {"name": "write_file", "args": {"Path": str(target), "Content": long_content}},
    })
    assert write_res.get("decision") == "deny"
    assert "SIZE GATE" in write_res.get("reason", "") or "CONTEXT GATE" in write_res.get("reason", "")

    edit_res = _run_shim("PreToolUse", {
        "conversationId": sid,
        "toolCall": {"name": "edit_file", "args": {
            "Path": str(WORKSPACE_ROOT / "core/hooks/brain/brain_attention.py"),
            "Target": "a", "Replacement": "b",
        }},
    })
    assert edit_res.get("decision") == "deny"
    assert "CONTEXT GATE" in edit_res.get("reason", "")
    assert _run_shim("PostToolUse", {
        "conversationId": sid,
        "toolCall": {"name": "edit_file", "args": {
            "Path": str(WORKSPACE_ROOT / "outputs/scratch_nonexistent.txt"),
            "Target": "a", "Replacement": "b",
        }},
    }) == {}


def test_post_tool_run_command_spools_context_until_next_invocation(context_chain_scope):
    context_chain_scope('nearest')
    sid = str(uuid.uuid4())
    assert _run_shim("PostToolUse", {
        "conversationId": sid,
        "toolCall": {"name": "run_command", "args": {
            "CommandLine": "cat brain_attention.py", "Cwd": str(WORKSPACE_ROOT / "core/hooks/brain"),
        }},
    }) == {}
    payload = {"conversationId": sid, "invocationNum": 2}
    first = _run_shim("PreInvocation", payload)
    text = "\n".join(step["ephemeralMessage"] for step in first["injectSteps"])
    assert "[WOS context — core/hooks/brain/CONTEXT.md" in text
    second = _run_shim("PreInvocation", {**payload, "invocationNum": 3})
    assert "[WOS context —" not in json.dumps(second, ensure_ascii=False)
