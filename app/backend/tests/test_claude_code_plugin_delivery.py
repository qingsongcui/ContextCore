"""Plugin delivery: with the Senrelay Claude Code plugin enabled, the app writes only
the credential and ownership manifest, never ~/.claude.json, hooks, or skills."""
import json
from pathlib import Path

import pytest

ALL = ['context_tools', 'continuation', 'lifecycle']


@pytest.fixture
def plans(tmp_path, monkeypatch):
    from app.database import create_schema, seed_data
    from app.services.connection_plans import ConnectionPlans
    create_schema(); seed_data()
    return ConnectionPlans(home=Path.home())


def settings_path(plans):
    return plans.home / '.claude' / 'settings.json'


def enable_plugin(plans, value=True, key='senrelay@senrelay'):
    path = settings_path(plans)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({'enabledPlugins': {key: value}, 'theme': 'dark'}, indent=2) + '\n')


def run(plans, operation, capabilities=ALL):
    plan = plans.create('claude-code', {'operation': operation, 'capabilities': capabilities, 'surface': 'cli'},
                        'http://127.0.0.1:8420')
    return plan, plans.apply('claude-code', plan['id'], plan['version'], True)


def test_plugin_install_writes_only_credential_and_manifest(plans):
    from app.services.connection_plans import public_plan
    from app.services.connection_service import get_connection, verify_agent_token
    enable_plugin(plans)
    settings_before = settings_path(plans).read_bytes()
    plan, applied = run(plans, 'install')
    assert applied['status'] == 'applied'
    assert public_plan(plan)['delivery'] == 'plugin'
    assert sorted(item['path'] for item in plan['payload']['files']) == sorted([
        str(plans.home / '.contextcore/credentials/claude-code.token'),
        str(plans.home / '.contextcore/manifests/claude-code.json'),
    ])
    assert not (plans.home / '.claude.json').exists()
    assert not (plans.home / '.claude/skills/contextcore').exists()
    assert not (plans.home / '.claude/rules').exists()
    assert settings_path(plans).read_bytes() == settings_before
    manifest = json.loads((plans.home / '.contextcore/manifests/claude-code.json').read_text())
    assert manifest['delivery'] == 'plugin'
    assert manifest['components'] == ['hooks', 'mcp', 'skill']
    assert not manifest['owned_hooks_commands'] and not manifest.get('owned_mcp_entry_sha256')
    token = (plans.home / '.contextcore/credentials/claude-code.token').read_text().strip()
    assert verify_agent_token(token) == 'claude-code'
    assert verify_agent_token(token, purpose='lifecycle') == 'claude-code'
    assert all(get_connection('claude-code')['authorizations'][c] for c in ALL)


def test_plugin_uninstall_removes_only_app_owned_files(plans):
    enable_plugin(plans)
    run(plans, 'install')
    settings_before = settings_path(plans).read_bytes()
    _, applied = run(plans, 'uninstall')
    assert applied['status'] == 'applied'
    assert not (plans.home / '.contextcore/credentials/claude-code.token').exists()
    assert not (plans.home / '.contextcore/manifests/claude-code.json').exists()
    assert settings_path(plans).read_bytes() == settings_before


def test_switching_from_file_install_to_plugin_requires_disconnect(plans):
    run(plans, 'install')
    assert 'contextcore' in json.loads((plans.home / '.claude.json').read_text())['mcpServers']
    settings = json.loads(settings_path(plans).read_text())
    settings['enabledPlugins'] = {'senrelay@senrelay': True}
    settings_path(plans).write_text(json.dumps(settings))
    with pytest.raises(ValueError, match='disconnect it before switching'):
        run(plans, 'install')
    run(plans, 'uninstall')
    _, applied = run(plans, 'install')
    assert applied['status'] == 'applied'
    assert 'contextcore' not in json.loads((plans.home / '.claude.json').read_text()).get('mcpServers', {})


def test_disabled_or_other_plugin_keeps_file_delivery(plans):
    enable_plugin(plans, value=False)
    plan, _ = run(plans, 'install')
    assert plan['payload']['metadata']['delivery'] == 'files'
    assert 'contextcore' in json.loads((plans.home / '.claude.json').read_text())['mcpServers']


@pytest.mark.parametrize(('content', 'expected'), [
    ({'enabledPlugins': {'senrelay@senrelay': True}}, True),
    ({'enabledPlugins': {'senrelay@other-market': True}}, True),
    ({'enabledPlugins': {'senrelay@senrelay': False}}, False),
    ({'enabledPlugins': {'senrelay-extra@x': True}}, False),
    ({'enabledPlugins': ['senrelay@senrelay']}, False),
    ('not json', False),
    (None, False),
])
def test_plugin_detection(tmp_path, content, expected):
    from app.services.connection_plans import claude_code_plugin_enabled
    if content is not None:
        (tmp_path / '.claude').mkdir()
        (tmp_path / '.claude/settings.json').write_text(content if isinstance(content, str) else json.dumps(content))
    assert claude_code_plugin_enabled(tmp_path.resolve()) is expected


def test_plugin_delivery_is_claude_code_only(tmp_path):
    from app.integrations.installer import apply_host_integration
    with pytest.raises(ValueError, match='only available for Claude Code'):
        apply_host_integration('cursor', token='t', confirmed=True, home=tmp_path, delivery='plugin',
                               prepare_only=True)
    with pytest.raises(ValueError, match='Unknown integration delivery'):
        apply_host_integration('claude-code', token='t', confirmed=True, home=tmp_path, delivery='zip',
                               prepare_only=True)
