"""Human-like memory strength, reinforcement and forgetting.

Design: docs/dynamic-memory-design.md (owner decision 2027-01-01).

Strength decides *survival and injection eligibility only* — never retrieval
relevance ranking. Forgetting is dormancy, not deletion (D010/D032): every
memory stays in the database and remains searchable regardless of state.

Reinforcement inputs, in order of deliberateness:
* `cited` usage events — an agent explicitly declared the memory guided its
  work. Strongest signal: resets the decay clock and lengthens the half-life
  (spacing effect, capped).
* content updates/corrections (`updated_at`) — someone re-engaged with the
  memory; resets the clock.
* `provided` events are deliberately NOT reinforcement: passive injection of
  the whole constraint set is not selective retrieval, and counting it would
  make every constraint immortal regardless of usefulness. They remain honest
  observational receipts in telemetry.
"""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator
from urllib.parse import quote

from app.config import settings
from app.database import db

CATEGORY_IMPORTANCE = {
    "decision": 1.0,
    "preference": 0.9,
    "lesson": 0.7,
    "knowledge": 0.6,
    "background": 0.5,
}
DEFAULT_IMPORTANCE = 0.5
USER_EXPLICIT_BOOST = 0.15
IMPORTANCE_CAP = 1.2

CATEGORY_HALF_LIFE_DAYS = {
    "decision": 90.0,
    "preference": 90.0,
    "lesson": 60.0,
    "knowledge": 45.0,
    "background": 45.0,
}
DEFAULT_HALF_LIFE_DAYS = 45.0
PINNED_HALF_LIFE_FACTOR = 3.0
CITATION_SPACING_BONUS = 0.5
CITATION_SPACING_CAP = 4

DORMANT_THRESHOLD = 0.15
DEEP_THRESHOLD = 0.05
PIN_REVIEW_STRENGTH = 0.5

_MEMORY_STATES = ("active", "dormant", "deep")


def _parse_ts(value: Any) -> datetime | None:
    if not value or not isinstance(value, str):
        return None
    text = value.strip()
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def importance_for(item: dict[str, Any]) -> float:
    base = CATEGORY_IMPORTANCE.get(str(item.get("category") or ""), DEFAULT_IMPORTANCE)
    if str(item.get("origin_authority") or "") == "user_explicit":
        base += USER_EXPLICIT_BOOST
    return min(base, IMPORTANCE_CAP)


def half_life_days_for(item: dict[str, Any], *, cited_count: int = 0) -> float:
    base = CATEGORY_HALF_LIFE_DAYS.get(str(item.get("category") or ""), DEFAULT_HALF_LIFE_DAYS)
    if item.get("pinned"):
        base *= PINNED_HALF_LIFE_FACTOR
    spacing = 1.0 + CITATION_SPACING_BONUS * min(max(0, int(cited_count)), CITATION_SPACING_CAP)
    return base * spacing


def compute_strength(
    item: dict[str, Any],
    *,
    last_cited_at: str | None = None,
    cited_count: int = 0,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Pure strength computation for one memory.

    Returns strength, lifecycle state, and the explanatory inputs. `deep` is
    only a candidate marker for an explicit audited sweep; nothing here ever
    mutates or deletes the memory.
    """
    moment = now or _utcnow()
    clock_ts = _parse_ts(last_cited_at) or _parse_ts(item.get("updated_at")) or _parse_ts(item.get("created_at"))
    if clock_ts is None:
        age_days = 0.0
    else:
        age_days = max(0.0, (moment - clock_ts).total_seconds() / 86400.0)
    half_life = half_life_days_for(item, cited_count=cited_count)
    importance = importance_for(item)
    strength = importance * (0.5 ** (age_days / half_life)) if half_life > 0 else importance
    if strength >= DORMANT_THRESHOLD:
        state = "active"
    elif strength >= DEEP_THRESHOLD:
        state = "dormant"
    else:
        state = "deep"
    return {
        "strength": round(strength, 4),
        "state": state,
        "age_days": round(age_days, 1),
        "half_life_days": round(half_life, 1),
        "importance": round(importance, 3),
        "cited_count": int(cited_count),
        "last_cited_at": last_cited_at,
    }


def compute_strength_batch(
    items: list[dict[str, Any]],
    *,
    conn: sqlite3.Connection | None = None,
    now: datetime | None = None,
) -> dict[str, dict[str, Any]]:
    """Batch strength computation keyed by memory id.

    One grouped query for the latest/per-count citation rows instead of per-item
    lookups. Missing ids simply get no citation input.
    """
    ids = [str(item.get("id")) for item in items if item.get("id")]
    if not ids:
        return {}
    citations: dict[str, tuple[int, str | None]] = {}

    def _load(active_conn) -> None:
        for idx in range(0, len(ids), 400):
            chunk = ids[idx : idx + 400]
            placeholders = ",".join("?" for _ in chunk)
            rows = active_conn.execute(
                f"""
                SELECT content_id, COUNT(*) AS n, MAX(created_at) AS last_at
                FROM memory_usage_events
                WHERE event_type = 'cited' AND content_id IN ({placeholders})
                GROUP BY content_id
                """,
                tuple(chunk),
            ).fetchall()
            for row in rows:
                citations[str(row["content_id"])] = (int(row["n"] or 0), row["last_at"])

    if conn is not None:
        try:
            _load(conn)
        except sqlite3.OperationalError:
            pass
    else:
        with db() as active_conn:
            try:
                _load(active_conn)
            except sqlite3.OperationalError:
                pass

    moment = now or _utcnow()
    result: dict[str, dict[str, Any]] = {}
    for item in items:
        cid = item.get("id")
        if not cid:
            continue
        cited_count, last_cited_at = citations.get(str(cid), (0, None))
        result[str(cid)] = compute_strength(
            item, last_cited_at=last_cited_at, cited_count=cited_count, now=moment
        )
    return result


def injection_eligible(item: dict[str, Any], dynamics: dict[str, Any]) -> bool:
    """Injection gate: dormant memories sleep unless the user pinned them.

    A pin is an explicit user instruction to keep the memory in the injection
    pool; it does not exempt the memory from budget-pressure omission ordering.
    """
    if item.get("pinned"):
        return True
    return dynamics.get("state") == "active"


def annotate_with_strength(
    items: list[dict[str, Any]],
    strengths: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    """Attach `memory_strength`/`memory_state` to copies of the given entries."""
    annotated: list[dict[str, Any]] = []
    for item in items:
        entry = dict(item)
        dyn = strengths.get(str(item.get("id")) or "")
        if dyn:
            entry["memory_strength"] = dyn["strength"]
            entry["memory_state"] = dyn["state"]
        annotated.append(entry)
    return annotated


def _connect_readonly(db_path: Path) -> sqlite3.Connection:
    """Open an existing SQLite database in pure read-only mode (no WAL/migration writes)."""
    path = Path(db_path).expanduser().absolute()
    uri = f"file:{quote(path.as_posix(), safe='/')}?mode=ro"
    conn = sqlite3.connect(uri, uri=True, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA query_only = ON")
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def _sweep_connection(*, dry_run: bool) -> Iterator[sqlite3.Connection]:
    """Read-only snapshot for previews; audited write transaction only for real runs."""
    if dry_run:
        conn = _connect_readonly(settings.db_path)
        try:
            conn.execute("BEGIN")
            yield conn
        finally:
            conn.rollback()
            conn.close()
    else:
        with db() as conn:
            conn.execute("BEGIN IMMEDIATE")
            yield conn


def sweep_memory_lifecycle(
    project_id: str | None = None,
    *,
    dry_run: bool = True,
    apply: bool | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Explicit, audited lifecycle sweep: deep-dormant memories become `historical`.

    Human-like forgetting materialized — but never deletion (D010/D032):
    archived rows keep every byte and version, and nothing here touches
    `dormant` entries (they are already excluded from injection dynamically)
    or pinned entries (explicit user immunity). The default `dry_run=True` is a
    zero-write read-only preview returning the archive candidate list and
    statistics. Pass `dry_run=False` (or legacy `apply=True`) to materialize
    transitions with a version snapshot plus an audit row per change.
    """
    from app.database import log_audit, new_id, now_iso, row_to_dict

    if type(dry_run) is not bool:
        raise ValueError("dry_run must be a boolean")
    if apply is not None and type(apply) is not bool:
        raise ValueError("apply must be a boolean or None")
    # Legacy callers pass apply=True/False; explicit dry_run governs otherwise.
    is_dry_run = (not apply) if apply is not None else dry_run

    moment = now or _utcnow()
    report: dict[str, Any] = {
        "dry_run": is_dry_run,
        "applied": not is_dry_run,
        "project_id": project_id,
        "scanned": 0,
        "active_count": 0,
        "dormant_count": 0,
        "deep_count": 0,
        "pinned_deep_skipped": 0,
        "archived": [],
        "pin_review_candidates": [],
    }
    with _sweep_connection(dry_run=is_dry_run) as conn:
        clauses = ["kind = 'memory'", "status = 'active'", "category != 'task'"]
        params: list[Any] = []
        if project_id:
            clauses.append("project_id = ?")
            params.append(project_id)
        rows = conn.execute(
            f"SELECT * FROM contents WHERE {' AND '.join(clauses)}",
            tuple(params),
        ).fetchall()
        items = [row_to_dict(r) for r in rows]
        report["scanned"] = len(items)
        # Raw rows carry the pin as a JSON tag string, not the enriched boolean
        # the strength model expects — normalize before computing so pinned
        # memories get their half-life multiplier inside the sweep as well.
        import json as _json

        for item in items:
            raw_tags = item.get("tags") or []
            if isinstance(raw_tags, str):
                try:
                    raw_tags = _json.loads(raw_tags)
                except ValueError:
                    raw_tags = []
            item["tags"] = raw_tags if isinstance(raw_tags, list) else []
            item["pinned"] = "pinned" in item["tags"]
        strengths = compute_strength_batch(items, conn=conn, now=moment)
        now_iso_str = now_iso() if not is_dry_run else ""
        for item in items:
            dyn = strengths.get(str(item["id"]))
            if not dyn:
                continue
            state = dyn["state"]
            if state == "active":
                report["active_count"] += 1
                continue
            if state == "dormant":
                report["dormant_count"] += 1
                continue
            report["deep_count"] += 1
            is_pinned = bool(item.get("pinned"))
            if is_pinned:
                report["pinned_deep_skipped"] += 1
                continue
            report["archived"].append(
                {
                    "id": item["id"],
                    "title": item.get("title"),
                    "category": item.get("category"),
                    "strength": dyn["strength"],
                    "age_days": dyn["age_days"],
                    "target_status": "historical",
                }
            )
            if is_dry_run:
                continue
            cur_ver = int(item["version"] or 1)
            new_ver = cur_ver + 1
            conn.execute(
                "UPDATE contents SET status = 'historical', version = ?, updated_at = ? WHERE id = ?",
                (new_ver, now_iso_str, item["id"]),
            )
            conn.execute(
                """
                INSERT INTO content_versions (id, content_id, version, title, content, actor, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (new_id("ver"), item["id"], new_ver, item.get("title") or "", item.get("content") or "", "memory_sweep", now_iso_str),
            )
            log_audit(
                actor="memory_sweep",
                action="content.lifecycle_archive_deep_dormant",
                target=item["id"],
                conn=conn,
            )
        # Noise reconnaissance: a pin is explicit user intent, so the system never
        # unpins silently — but a pinned memory that has decayed despite its 3x
        # half-life AND has never once been cited is very likely noise that still
        # consumes budget on every injection. Surface those as review candidates
        # so the owner can unpin/retire them in one deliberate action.
        for item in items:
            if not item.get("pinned"):
                continue
            dyn = strengths.get(str(item.get("id") or "")) or {}
            cid = item.get("id")
            citations = conn.execute(
                "SELECT COUNT(*) FROM memory_usage_events WHERE content_id = ? AND event_type = 'cited'",
                (cid,),
            ).fetchone()[0]
            provided = conn.execute(
                "SELECT COUNT(*) FROM memory_usage_events WHERE content_id = ? AND event_type = 'provided'",
                (cid,),
            ).fetchone()[0]
            # Candidate when: visibly decayed (strength below the fading
            # threshold despite pin protection) or never reinforced at all
            # while being repeatedly injected.
            if dyn.get("strength", 1.0) < PIN_REVIEW_STRENGTH or (citations == 0 and provided >= 3):
                report["pin_review_candidates"].append({
                    "id": cid,
                    "title": item.get("title"),
                    "category": item.get("category"),
                    "strength": round(float(dyn.get("strength") or 0.0), 4),
                    "citations": citations,
                    "provided_count": provided,
                    "reason": "decayed" if dyn.get("strength", 1.0) < PIN_REVIEW_STRENGTH else "never_cited",
                })

    return report
