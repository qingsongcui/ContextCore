"""Contract tests for the Claude Code plugin package in plugins/senrelay."""
import json
import os
import stat
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
PLUGIN = REPO / "plugins" / "senrelay"
SKILL_SOURCE = REPO / "app" / "backend" / "app" / "integrations" / "skills" / "claude_code_skill.md"


def test_marketplace_points_at_plugin():
    market = json.loads((REPO / ".claude-plugin" / "marketplace.json").read_text())
    entry = next(p for p in market["plugins"] if p["name"] == "senrelay")
    assert (REPO / entry["source"]).resolve() == PLUGIN.resolve()


def test_plugin_skill_matches_app_installed_skill():
    assert (PLUGIN / "skills" / "contextcore" / "SKILL.md").read_bytes() == SKILL_SOURCE.read_bytes()


def test_mcp_uses_header_helper_and_no_literal_token():
    server = json.loads((PLUGIN / ".mcp.json").read_text())["mcpServers"]["contextcore"]
    assert server["type"] == "http"
    assert "127.0.0.1:8420/mcp/" in server["url"]
    assert "headers" not in server
    assert server["headersHelper"].endswith("/scripts/mcp-headers.sh")


def test_hooks_cover_app_lifecycle_events():
    hooks = json.loads((PLUGIN / "hooks" / "hooks.json").read_text())["hooks"]
    commands = {event: entries[0]["hooks"][0]["command"] for event, entries in hooks.items()}
    assert commands == {
        "SessionStart": '"${CLAUDE_PLUGIN_ROOT}"/scripts/hook.sh session-start',
        "UserPromptSubmit": '"${CLAUDE_PLUGIN_ROOT}"/scripts/hook.sh prompt',
        "Stop": '"${CLAUDE_PLUGIN_ROOT}"/scripts/hook.sh stop',
    }


def test_scripts_are_executable():
    for name in ("hook.sh", "mcp-headers.sh"):
        assert os.stat(PLUGIN / "scripts" / name).st_mode & stat.S_IXUSR


def _run(script, args, home, **env):
    full_env = {"PATH": "/usr/bin:/bin", "HOME": str(home), **env}
    return subprocess.run([str(PLUGIN / "scripts" / script), *args], env=full_env,
                          capture_output=True, text=True, timeout=10)


def _token(home, value="abc_DEF-123.x~"):
    cred = home / ".contextcore" / "credentials"
    cred.mkdir(parents=True)
    (cred / "claude-code.token").write_text(value + "\n")
    os.chmod(cred / "claude-code.token", 0o600)


def test_header_helper_prints_bearer_json(tmp_path):
    _token(tmp_path)
    result = _run("mcp-headers.sh", [], tmp_path)
    assert result.returncode == 0
    assert json.loads(result.stdout) == {"Authorization": "Bearer abc_DEF-123.x~"}


def test_header_helper_fails_without_or_with_malformed_token(tmp_path):
    assert _run("mcp-headers.sh", [], tmp_path).returncode == 1
    _token(tmp_path, 'bad"token')
    result = _run("mcp-headers.sh", [], tmp_path)
    assert result.returncode == 1 and result.stdout == ""


def _fake_service(tmp_path):
    service = tmp_path / "senrelay-service"
    log = tmp_path / "calls.log"
    service.write_text(f'#!/bin/sh\necho "$@" >> "{log}"\n')
    service.chmod(0o755)
    return service, log


def test_hook_forwards_event_when_connected(tmp_path):
    _token(tmp_path)
    service, log = _fake_service(tmp_path)
    assert _run("hook.sh", ["prompt"], tmp_path, SENRELAY_SERVICE=str(service)).returncode == 0
    assert log.read_text().strip() == "--hook claude-code prompt"


def test_hook_is_silent_noop_without_app_token_or_with_global_hooks(tmp_path):
    service, log = _fake_service(tmp_path)
    # No token yet.
    assert _run("hook.sh", ["stop"], tmp_path, SENRELAY_SERVICE=str(service)).returncode == 0
    # App missing.
    _token(tmp_path)
    assert _run("hook.sh", ["stop"], tmp_path, SENRELAY_SERVICE=str(tmp_path / "missing")).returncode == 0
    # Unknown event.
    assert _run("hook.sh", ["rm"], tmp_path, SENRELAY_SERVICE=str(service)).returncode == 0
    # App already installed global hooks: avoid double capture.
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude" / "settings.json").write_text(
        json.dumps({"hooks": {"Stop": [{"hooks": [{"command": "/x/senrelay-service --hook claude-code stop"}]}]}}))
    assert _run("hook.sh", ["stop"], tmp_path, SENRELAY_SERVICE=str(service)).returncode == 0
    assert not log.exists()
