# Dynamic memory design: long/short-term tiers and human-like forgetting

**Status: design accepted by the product owner 2027-01-01, implementation in progress.**

Direct user decision (2027-01-01, verbatim direction): 改成一个动态的记忆系统，有长期记忆、短期记忆，有遗忘的过程，像人类一样。 This document is the public design derivative; it takes precedence over the older all-or-nothing injection invariant for `bootstrap_working_memory`.

## 1. Why the old model broke

The previous injection contract treated every active `decision`/`preference`/`pinned` memory as an undroppable safety rule: deliver all of them intact or refuse the entire payload (`insufficient_budget`, empty memory, `must_not_execute=true`). Production measurements on 2027-01-01:

- The shared global constraint set alone serialized to ≈17k UTF-8 bytes, above the former default 12,000 budget, so **all 77 active projects failed every default bootstrap call**. (As of `v1.0.0-beta.9` the default budget is **32,000**, with explicit values from `1` to `64,000` accepted for backward compatibility.)
- The largest project required ≈39k bytes, above the 32,000 hard cap — no legal parameter value could ever return its memory.
- `decision`/`preference` memories grow monotonically (≈40 new entries in 30 days, zero ever retired), so every project was guaranteed to brick over time.

## 2. Memory tiers

| Tier | Store | Lifetime |
|---|---|---|
| Short-term working memory | `working_tasks` (goal/state/blockers/next_steps/temp_constraints) | Bound to the task. Ends when the task closes; temp_constraints die with it. |
| Episodic reinforcement record | `memory_usage_events` (provided/cited receipts) | Permanent observational log. |
| Long-term memory | `contents` (decision/preference/lesson/background/knowledge) | Retained until explicit deletion (D010/D032). Forgetting never deletes. |

## 3. Strength model (human-like, ACT-R/Ebbinghaus inspired)

Each long-term memory has a dynamically computed strength:

```
age_days     = days since max(last_use_at, updated_at)
               last_use_at = latest provided/cited usage event; memories never used age from updated_at
half_life    = base_half_life(category) × (3 if pinned else 1) × (1 + 0.5 × min(cited_count, 4))
strength     = importance(category, is_user_correction) × 0.5 ** (age_days / half_life)
```

- importance: decision 1.0, preference 0.9, lesson 0.7, knowledge 0.6, background 0.5; user corrections +0.15 (cap 1.2).
- base half-life: decision/preference 90 days, lesson 60 days, knowledge/background 45 days.
- Retrieval practice: being *used* (injected/cited) resets the decay clock; citations additionally lengthen the half-life (spacing effect, capped).

**Deliberate separation**: strength decides *survival and injection eligibility only*. Retrieval relevance ranking never uses usage counts — the rich-get-richer popularity loop is confined to forgetting resistance, which is the human-like property the owner asked for, while answer quality stays relevance-driven.

## 4. Forgetting as dormancy, never deletion

D010/D032 unchanged: nothing is ever automatically deleted. Forgetting is a visibility gradient computed dynamically at read time:

| State | Condition | Effect |
|---|---|---|
| active | strength ≥ 0.15 | eligible for bootstrap injection and normal search |
| dormant | strength < 0.15 | excluded from bootstrap; still returned by explicit `search_memory`, annotated with its strength/state |
| deep | strength < 0.05 | candidate for `historical` archival via an explicit sweep; remains recoverable |

Lifecycle materialization (`status` transitions) happens only through the explicit, audited `sweep_memory_lifecycle` service — never silently on read paths, never as a scheduled deletion. Since `v1.0.0-beta.9`, both the service and the MCP tool `sweep_memory_lifecycle` default to `dry_run=True`: a pure read-only preview over a `mode=ro`, `query_only` SQLite snapshot that performs **zero database writes** and returns the archive candidate list plus state counts. Passing `dry_run=False` (or legacy `apply=True`) materializes the transitions with version snapshots and audit rows. The CLI exposes the same safety default as `contextcore sweep-memory-lifecycle [--project-id ID] [--data-dir DIR] [--json]` and requires `--apply` to write.

## 5. Injection: bounded greedy filling instead of all-or-nothing refusal

`bootstrap_working_memory` no longer refuses service when content exceeds budget:

1. Dormant memories are excluded up front (count disclosed).
2. Protected floor: working-task identity + every `temp_constraints` entry stays whole — they are execution safety and measure in hundreds of bytes. If even that floor cannot fit, the explicit `insufficient_budget` refusal still applies (practically unreachable).
3. Everything else is filled greedily by priority within budget: pinned/user-correction constraints first, then constraints by strength density (strength per serialized byte), then lessons by relevance score, then conflicts. Omissions are disclosed per category with counts, plus the strongest omitted entry id for transparency.
4. `must_not_execute` semantics are unchanged; degradation never silently drops task temp_constraints.

Budget semantics stay the conservative UTF-8 byte upper bound; the validation ceiling rises from 32,000 to 64,000 to reflect real context windows while remaining conservative for Chinese text.

## 6. Reinforcement wiring

The existing honest receipts pipeline already records `provided` (injection) and `cited` (deliberate agent citation) events. Strength computation reads those events directly — no duplicated state, no write amplification on read paths. Because usage events drive the decay clock, memory hygiene emerges from normal use: frequently useful memories stay young; noise written once and never used falls asleep within one to three half-lives.

## 7. Noise hygiene: pinned-memory review loop

Unpinned noise needs no human attention at all — disuse alone puts it to
sleep. The one remaining noise source is pinned memories: the pin is explicit
user intent, so the system never unpins silently, but a stale pin keeps
injecting into every bootstrap forever. The resolution loop:

1. **Reconnaissance** — `sweep_memory_lifecycle` reports
   `pin_review_candidates`: pinned entries whose strength has visibly decayed
   despite their tripled half-life, or that have been injected repeatedly
   (≥3 `provided` events) without a single citation. Injection counts come
   from existing telemetry, so the report works on historical data.
2. **Human judgment** — citation count is deliberately only a weak signal:
   compliance-type rules are often followed without ever being cited. The
   report is advisory; the owner decides each candidate.
3. **Audited action** — `edit_memory` removes the `pinned` tag, or
   `mark_memory_outdated` retires the entry outright. Both go through the
   normal versioned/audited APIs; the memory itself is never deleted.

## 8. What stays out of scope

- No automatic deletion of any memory, ever.
- No model calls: strength, dormancy and injection are deterministic arithmetic.
- Retrieval relevance ranking remains usage-blind.
- The web workbench lifecycle display is a follow-up; the service layer exposes strength/state in API payloads first.
