"""Contracts for beta.9: bootstrap default max_tokens=32000 and zero-write sweep dry_run.

Synthetic temporary databases only; never touches a real service data directory.
"""
from __future__ import annotations

import inspect
import json
import sqlite3

import pytest

import app.database as database_module
from app import cli, mcp_server
from app.database import create_schema, db
from app.services import content_service, memory_dynamics, project_service, retrieval_service


@pytest.fixture
def lifecycle_env(tmp_path, monkeypatch):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    db_path = data_dir / "contextcore.db"
    monkeypatch.setenv("CONTEXTCORE_DB", str(db_path))
    create_schema(db_path)
    repo = tmp_path / "repo"
    repo.mkdir()
    project = project_service.create_project(
        name="Lifecycle Repo", description="dry-run sweep contract", directories=[str(repo)]
    )
    return {"data_dir": data_dir, "db_path": db_path, "project": project}


def _seed_lifecycle_memories(project_id: str) -> dict:
    deep_old = content_service.create_content(
        title="远古背景", content="远古内容。" * 20, category="background", project_id=project_id, agent="user"
    )
    pinned_old = content_service.create_content(
        title="远古钉住", content="铁律。" * 20, category="decision", project_id=project_id, agent="user", pinned=True
    )
    fresh = content_service.create_content(
        title="新记忆", content="新内容。", category="knowledge", project_id=project_id, agent="user"
    )
    with db() as conn:
        conn.execute(
            "UPDATE contents SET updated_at = datetime('now', '-400 days'), created_at = datetime('now', '-400 days') WHERE id = ?",
            (deep_old["id"],),
        )
        conn.execute(
            "UPDATE contents SET updated_at = datetime('now', '-1200 days'), created_at = datetime('now', '-1200 days') WHERE id = ?",
            (pinned_old["id"],),
        )
    return {"deep_old": deep_old, "pinned_old": pinned_old, "fresh": fresh}


def _table_snapshot(db_path) -> dict[str, list[tuple]]:
    conn = sqlite3.connect(db_path)
    try:
        result = {}
        for table in ("contents", "content_versions", "audit_logs"):
            result[table] = sorted(conn.execute(f"SELECT * FROM {table}").fetchall(), key=repr)
        return result
    finally:
        conn.close()


def _forbid_writes(monkeypatch):
    write_attempts: list[tuple] = []
    write_actions = {
        sqlite3.SQLITE_INSERT,
        sqlite3.SQLITE_UPDATE,
        sqlite3.SQLITE_DELETE,
        sqlite3.SQLITE_CREATE_INDEX,
        sqlite3.SQLITE_CREATE_TABLE,
        sqlite3.SQLITE_CREATE_TRIGGER,
        sqlite3.SQLITE_CREATE_VIEW,
        sqlite3.SQLITE_DROP_INDEX,
        sqlite3.SQLITE_DROP_TABLE,
        sqlite3.SQLITE_DROP_TRIGGER,
        sqlite3.SQLITE_DROP_VIEW,
        sqlite3.SQLITE_ALTER_TABLE,
    }

    real_connect_readonly = memory_dynamics._connect_readonly

    def guarded_connect(path):
        conn = real_connect_readonly(path)

        def authorizer(action, arg1, arg2, dbname, source):
            if action in write_actions:
                write_attempts.append((action, arg1, arg2))
                return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK

        conn.set_authorizer(authorizer)
        return conn

    def forbidden_db(*args, **kwargs):
        raise AssertionError("dry_run must not open the write-capable db() context manager")

    def forbidden_audit(*args, **kwargs):
        raise AssertionError("dry_run must not write audit rows")

    monkeypatch.setattr(memory_dynamics, "_connect_readonly", guarded_connect)
    monkeypatch.setattr(memory_dynamics, "db", forbidden_db)
    monkeypatch.setattr(database_module, "log_audit", forbidden_audit)
    return write_attempts


def test_bootstrap_default_max_tokens_is_32000_and_explicit_values_supported(lifecycle_env):
    pid = lifecycle_env["project"]["id"]
    assert inspect.signature(mcp_server.bootstrap_working_memory).parameters["max_tokens"].default == 32000
    assert inspect.signature(mcp_server._fallback_bootstrap_working_memory).parameters["max_tokens"].default == 32000
    assert inspect.signature(retrieval_service.bootstrap_working_memory).parameters["max_tokens"].default == 32000

    tools = {tool.name: tool for tool in mcp_server.contextcore_mcp._tool_manager.list_tools()}
    assert tools["bootstrap_working_memory"].parameters["properties"]["max_tokens"]["default"] == 32000

    default_res = mcp_server.bootstrap_working_memory(project_id=pid)
    assert default_res["budget_tokens"] == 32000
    small_res = mcp_server.bootstrap_working_memory(project_id=pid, max_tokens=12000)
    assert small_res["budget_tokens"] == 12000
    large_res = mcp_server.bootstrap_working_memory(project_id=pid, max_tokens=64000)
    assert large_res["budget_tokens"] == 64000
    with pytest.raises(ValueError):
        mcp_server.bootstrap_working_memory(project_id=pid, max_tokens=64001)


def test_sweep_dry_run_default_returns_candidates_with_zero_db_writes(lifecycle_env, monkeypatch):
    pid = lifecycle_env["project"]["id"]
    seeded = _seed_lifecycle_memories(pid)
    before = _table_snapshot(lifecycle_env["db_path"])
    with monkeypatch.context() as m:
        write_attempts = _forbid_writes(m)
        preview = memory_dynamics.sweep_memory_lifecycle(project_id=pid)
        assert preview["dry_run"] is True
        assert preview["applied"] is False
        assert write_attempts == []
        assert any(row["id"] == seeded["deep_old"]["id"] for row in preview["archived"])
        assert all(row["target_status"] == "historical" for row in preview["archived"])
        assert preview["pinned_deep_skipped"] == 1
        assert _table_snapshot(lifecycle_env["db_path"]) == before

        # Legacy apply=False stays a dry run.
        legacy_preview = memory_dynamics.sweep_memory_lifecycle(project_id=pid, apply=False)
        assert legacy_preview["dry_run"] is True and legacy_preview["applied"] is False

    # apply=True overrides default dry_run=True outside the write guard.
    applied = memory_dynamics.sweep_memory_lifecycle(project_id=pid, apply=True)
    assert applied["dry_run"] is False and applied["applied"] is True
    assert content_service.get_content(seeded["deep_old"]["id"])["status"] == "historical"
    assert content_service.get_content(seeded["pinned_old"]["id"])["status"] == "active"
    assert content_service.get_content(seeded["fresh"]["id"])["status"] == "active"


def test_mcp_sweep_tool_exposes_safe_default_and_validates_bool(lifecycle_env, monkeypatch):
    pid = lifecycle_env["project"]["id"]
    seeded = _seed_lifecycle_memories(pid)
    before = _table_snapshot(lifecycle_env["db_path"])
    write_attempts = _forbid_writes(monkeypatch)

    tools = {tool.name: tool for tool in mcp_server.contextcore_mcp._tool_manager.list_tools()}
    assert tools["sweep_memory_lifecycle"].parameters["properties"]["dry_run"]["default"] is True

    res = mcp_server.sweep_memory_lifecycle(project_id=pid)
    assert res["dry_run"] is True and res["applied"] is False
    assert [row["id"] for row in res["archived"]] == [seeded["deep_old"]["id"]]
    assert write_attempts == []
    assert _table_snapshot(lifecycle_env["db_path"]) == before

    with pytest.raises(ValueError):
        mcp_server.sweep_memory_lifecycle(project_id=pid, dry_run="yes")


def test_cli_sweep_defaults_to_read_only_and_apply_is_explicit(lifecycle_env, capsys, monkeypatch):
    pid = lifecycle_env["project"]["id"]
    seeded = _seed_lifecycle_memories(pid)
    monkeypatch.delenv("CONTEXTCORE_DB", raising=False)
    monkeypatch.delenv("CONTEXTCORE_DATA_DIR", raising=False)
    before = _table_snapshot(lifecycle_env["db_path"])

    assert cli.main(["sweep-memory-lifecycle", "--data-dir", str(lifecycle_env["data_dir"]), "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["dry_run"] is True and payload["applied"] is False
    assert [row["id"] for row in payload["archived"]] == [seeded["deep_old"]["id"]]
    assert _table_snapshot(lifecycle_env["db_path"]) == before

    assert cli.main(["sweep-memory-lifecycle", "--data-dir", str(lifecycle_env["data_dir"])]) == 0
    text_out = capsys.readouterr().out
    assert "0 database writes" in text_out

    assert cli.main(["sweep-memory-lifecycle", "--data-dir", str(lifecycle_env["data_dir"]), "--apply", "--json"]) == 0
    applied_payload = json.loads(capsys.readouterr().out)
    assert applied_payload["dry_run"] is False and applied_payload["applied"] is True
    with sqlite3.connect(lifecycle_env["db_path"]) as check_conn:
        status = check_conn.execute(
            "SELECT status FROM contents WHERE id = ?", (seeded["deep_old"]["id"],)
        ).fetchone()[0]
    assert status == "historical"
