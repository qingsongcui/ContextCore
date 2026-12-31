"""Dynamic memory: strength decay, dormancy, reinforcement and greedy degradation.

Synthetic data only. Covers the owner-directed dynamic memory contract
(docs/dynamic-memory-design.md, 2027-01-01):

* strength decays with time since last deliberate use (citation) or update;
* dormant memories leave the injection pool but are never deleted;
* pinned memories are immune to dormancy exclusion but still decay in strength;
* citation resurrects a dormant memory (use it or lose it);
* under budget pressure, omissions pick the weakest value density first while
  pinned/user-explicit rules survive longest;
* `provided` injection receipts never reinforce — passive exposure is not use.
"""
import json
import os

import pytest

from app.database import create_schema, db
from app.services import (
    content_service,
    memory_dynamics,
    project_service,
    retrieval_service,
    telemetry_service,
    working_memory_service,
)


@pytest.fixture
def dyn_env(tmp_path, monkeypatch):
    db_path = tmp_path / "dynamics.sqlite"
    monkeypatch.setenv("CONTEXTCORE_DB", str(db_path))
    create_schema(db_path)
    repo = tmp_path / "dyn-repo"
    repo.mkdir()
    project = project_service.create_project(
        name="Dynamics Repo",
        description="dynamic memory contract",
        directories=[str(repo)],
    )
    return {"project": project, "repo": repo, "db_path": db_path}


def _age_content(content_id: str, days: int) -> None:
    with db() as conn:
        conn.execute(
            "UPDATE contents SET updated_at = datetime('now', ?), created_at = datetime('now', ?) WHERE id = ?",
            (f"-{days} days", f"-{days} days", content_id),
        )
        conn.commit()


def _constraints(res):
    return {item["id"]: item for item in res.get("applicable_constraints") or []}


def test_strength_decays_with_age_and_category_half_lives():
    fresh_decision = {"category": "decision", "pinned": False, "origin_authority": "manual"}
    aged = memory_dynamics.compute_strength(
        {**fresh_decision, "id": "x", "updated_at": "2020-01-01T00:00:00+00:00"}
    )
    assert aged["state"] in {"dormant", "deep"}
    assert aged["strength"] < memory_dynamics.DORMANT_THRESHOLD

    now_lesson = memory_dynamics.compute_strength({**fresh_decision, "id": "y", "category": "lesson"})
    assert now_lesson["strength"] == pytest.approx(0.7, abs=0.001)
    assert now_lesson["state"] == "active"


def test_user_explicit_and_pinned_raise_importance_and_half_life():
    plain = memory_dynamics.compute_strength({"id": "a", "category": "decision", "pinned": False, "origin_authority": "manual"})
    explicit = memory_dynamics.compute_strength({"id": "b", "category": "decision", "pinned": False, "origin_authority": "user_explicit"})
    assert explicit["importance"] > plain["importance"]

    pinned_hl = memory_dynamics.half_life_days_for({"category": "decision", "pinned": True}, cited_count=0)
    plain_hl = memory_dynamics.half_life_days_for({"category": "decision", "pinned": False}, cited_count=0)
    assert pinned_hl == pytest.approx(plain_hl * memory_dynamics.PINNED_HALF_LIFE_FACTOR)

    cited_hl = memory_dynamics.half_life_days_for({"category": "decision", "pinned": False}, cited_count=2)
    assert cited_hl > plain_hl
    capped = memory_dynamics.half_life_days_for({"category": "decision", "pinned": False}, cited_count=99)
    assert capped <= plain_hl * (1 + memory_dynamics.CITATION_SPACING_BONUS * memory_dynamics.CITATION_SPACING_CAP) + 0.01


def test_dormant_memory_leaves_injection_but_survives_and_citation_revives(dyn_env):
    project_id = dyn_env["project"]["id"]
    old_rule = content_service.create_content(
        title="过期大决策", content="过去的决定。" * 30, category="decision", project_id=project_id, agent="user"
    )
    _age_content(old_rule["id"], 300)

    res = retrieval_service.bootstrap_working_memory(project_id=project_id, consumer_id="codex", max_tokens=64000)
    assert res["status"] == "ready"
    assert old_rule["id"] not in _constraints(res)
    assert res["dormant_constraints_count"] == 1

    # Dormancy is not deletion: the memory is still active-status in storage
    # and discoverable through explicit search.
    stored = content_service.get_content(old_rule["id"])
    assert stored["status"] == "active"
    found = retrieval_service.search(query="过期大决策", project_id=project_id, language="zh")
    assert any(item["id"] == old_rule["id"] for item in found.get("items", []))

    telemetry_service.record_cited([old_rule["id"]], agent="codex", project_id=project_id, surface="test")
    revived = retrieval_service.bootstrap_working_memory(project_id=project_id, consumer_id="codex", max_tokens=64000)
    assert old_rule["id"] in _constraints(revived)
    assert revived["dormant_constraints_count"] == 0


def test_pinned_memory_is_dormancy_immune_but_still_decays(dyn_env):
    project_id = dyn_env["project"]["id"]
    pinned = content_service.create_content(
        title="钉住铁律", content="禁止重写宿主配置。", category="decision", project_id=project_id, agent="user", pinned=True
    )
    _age_content(pinned["id"], 300)

    res = retrieval_service.bootstrap_working_memory(project_id=project_id, consumer_id="codex", max_tokens=64000)
    entry = _constraints(res)[pinned["id"]]
    # 90-day base half-life ×3 for the pin: 300 days ≈ 1.1 half-lives.
    assert entry["memory_strength"] < 0.6
    assert res["dormant_constraints_count"] == 0


def test_provided_receipts_do_not_reinforce(dyn_env):
    project_id = dyn_env["project"]["id"]
    rule = content_service.create_content(
        title="被动曝光规则", content="禁止跳过审计。" * 10, category="decision", project_id=project_id, agent="user"
    )
    _age_content(rule["id"], 300)
    # Passive injection receipts accumulate but must not reset the decay clock.
    telemetry_service.record_provided([rule["id"]], agent="codex", project_id=project_id, surface="test")
    res = retrieval_service.bootstrap_working_memory(project_id=project_id, consumer_id="codex", max_tokens=64000)
    assert rule["id"] not in _constraints(res)
    assert res["dormant_constraints_count"] == 1


def test_budget_pressure_omits_weakest_density_first_and_pinned_survives(dyn_env):
    project_id = dyn_env["project"]["id"]
    big_noise = content_service.create_content(
        title="巨大的噪音规则", content=("背景噪音。" * 300), category="decision", project_id=project_id, agent="user"
    )
    small_signal = content_service.create_content(
        title="小偏好", content="报告用中文写。", category="preference", project_id=project_id, agent="user"
    )
    pinned = content_service.create_content(
        title="钉住铁律", content="禁止重写宿主配置。", category="decision", project_id=project_id, agent="user", pinned=True
    )
    task = working_memory_service.upsert_working_task(
        project_id=project_id, title="主任务", execution_mode="approved",
        temp_constraints=["只读排查"],
    )

    res = retrieval_service.bootstrap_working_memory(
        project_id=project_id, task_id=task["id"], consumer_id="codex", max_tokens=3000
    )
    encoded = json.dumps(res, ensure_ascii=False)
    assert res["status"] == "ready", encoded
    assert res["estimated_tokens"] <= 3000
    ids = _constraints(res)
    # The giant low-density rule goes first; small and pinned rules survive.
    assert big_noise["id"] not in ids
    assert small_signal["id"] in ids
    assert pinned["id"] in ids
    assert res["omitted_constraints_count"] == 1
    assert res["omitted_constraint_ids"] == [big_noise["id"]]
    # Whole-or-nothing: no truncated noise fragment leaks into the payload.
    assert "背景噪音" not in encoded
    # temp_constraints remain intact throughout.
    assert res["selected_task"]["temp_constraints"] == ["只读排查"]


def test_user_explicit_correction_outlives_plain_memory_under_pressure(dyn_env):
    project_id = dyn_env["project"]["id"]
    plain = content_service.create_content(
        title="普通规则", content="普通内容。" * 30, category="decision", project_id=project_id, agent="user"
    )
    corrected = content_service.create_content(
        title="纠偏规则", content="纠偏内容。" * 30, category="decision", project_id=project_id, agent="user",
    )
    with db() as conn:
        conn.execute("UPDATE contents SET origin_authority='user_explicit' WHERE id=?", (corrected["id"],))
        conn.commit()

    tight = retrieval_service.bootstrap_working_memory(project_id=project_id, consumer_id="codex", max_tokens=1600)
    assert tight["status"] == "ready"
    ids = _constraints(tight)
    if len(ids) == 1:
        # When only one fits, the user-explicit correction must be the survivor.
        assert corrected["id"] in ids


def test_floor_refusal_only_when_temp_constraints_alone_cannot_fit(dyn_env):
    project_id = dyn_env["project"]["id"]
    rule = content_service.create_content(
        title="规则", content="内容。" * 200, category="decision", project_id=project_id, agent="user"
    )
    working_memory_service.upsert_working_task(
        project_id=project_id, title="地板任务", execution_mode="approved",
        temp_constraints=["不要重写原生 Agent 配置"],
    )
    res = retrieval_service.bootstrap_working_memory(project_id=project_id, consumer_id="codex", max_tokens=64)
    assert res["status"] == "insufficient_budget"
    assert res["must_not_execute"] is True
    assert res["applicable_constraints"] == []
    encoded = json.dumps(res, ensure_ascii=False)
    assert "不要重写原生 Agent 配置" not in encoded
    assert "内容。" not in encoded


def test_sweep_archives_only_deep_dormant_unpinned_and_never_deletes(dyn_env):
    project_id = dyn_env["project"]["id"]
    deep_old = content_service.create_content(
        title="远古背景", content="远古内容。" * 20, category="background", project_id=project_id, agent="user"
    )
    pinned_old = content_service.create_content(
        title="远古钉住", content="铁律。" * 20, category="decision", project_id=project_id, agent="user", pinned=True
    )
    fresh = content_service.create_content(
        title="新记忆", content="新内容。", category="knowledge", project_id=project_id, agent="user"
    )
    # background half-life 45d: 400 days ≈ 8.9 half-lives -> deep.
    # pinned decision half-life 90×3=270d: 1200 days ≈ 4.4 half-lives -> deep,
    # but the pin must still exempt it from archival.
    _age_content(deep_old["id"], 400)
    _age_content(pinned_old["id"], 1200)

    preview = memory_dynamics.sweep_memory_lifecycle(project_id, apply=False)
    assert preview["applied"] is False
    assert preview["deep_count"] >= 2
    assert preview["pinned_deep_skipped"] == 1
    assert any(row["id"] == deep_old["id"] for row in preview["archived"])
    # Preview mutates nothing.
    assert content_service.get_content(deep_old["id"])["status"] == "active"

    applied = memory_dynamics.sweep_memory_lifecycle(project_id, apply=True)
    assert applied["applied"] is True
    # Deep + unpinned -> historical; deep + pinned -> untouched; fresh -> untouched.
    assert content_service.get_content(deep_old["id"])["status"] == "historical"
    assert content_service.get_content(pinned_old["id"])["status"] == "active"
    assert content_service.get_content(fresh["id"])["status"] == "active"
    # Nothing is deleted: the archived memory keeps its full content and versions.
    archived = content_service.get_content(deep_old["id"])
    assert "远古内容" in archived["content"]
