# Changelog

All notable changes to ContextCore will be documented in this file.

## [Unreleased]

## [1.0.0-beta.9] - 2027-01-01

### Dynamic memory: human-like strength, forgetting and graceful injection (owner decision 2027-01-01)

- Long-term memories now carry a strength that decays with time since their last deliberate use or update, and is reinforced by citations (spacing effect). Design: `docs/dynamic-memory-design.md`.
- Forgetting is dormancy, never deletion: memories below the activity threshold leave automatic injection but stay fully searchable, citation wakes them, and an explicit audited sweep (`memory_dynamics.sweep_memory_lifecycle`) can retire deep-dormant entries to `historical` with version snapshots. Pinned memories are immune to dormancy exclusion and archival.
- `sweep_memory_lifecycle` now defaults to `dry_run=True` — a zero-write read-only preview over a `mode=ro`, `query_only` SQLite snapshot returning archive candidates and state counts — and is exposed as the MCP tool `sweep_memory_lifecycle` (`dry_run=True` default) and the CLI `contextcore sweep-memory-lifecycle` (`--apply` required to write; legacy `apply=False`/`True` still works).
- `bootstrap_working_memory` no longer refuses all memory when content exceeds budget. Task `temp_constraints` remain the irreducible protected floor; long-term constraints now fill the budget greedily — pinned and user-explicit entries last to go, weakest value density first — each memory whole-or-omitted with disclosed counts and ids, never truncated. `insufficient_budget` remains only when even the task floor cannot fit.
- Strength and lifecycle state are exposed on bootstrap entries and search hits; dormant omissions are disclosed in the payload and feedback summary.
- The serialized-budget ceiling rises from 32,000 to 64,000 (still the conservative UTF-8 byte upper bound) across bootstrap, assemble and relay budgets, and `bootstrap_working_memory`'s default `max_tokens` rises from 12,000 to 32,000 (explicit `max_tokens` from 1 to 64,000 remain supported).
- Production incidence fixed: every active project exceeded the former default 12,000 budget through accumulated constraints alone, and the largest project exceeded even the 32,000 ceiling, so bootstrap returned no memory at all.

### Release, CI and first-run experience

- Upgrade GitHub Actions in CI, Pages and Release workflows to Node 24-based versions (`actions/checkout@v5`, `actions/setup-python@v6`, `actions/setup-node@v6`, `astral-sh/setup-uv@v7`, `actions/upload-artifact@v6`, `actions/configure-pages@v6`, `actions/upload-pages-artifact@v5` with hidden files included, `actions/deploy-pages@v5`) to eliminate Node 20 deprecation warnings.
- The tag-triggered Release workflow now also builds the deterministic `.mcpb` MCP Bundle (versioned via `app/frontend/package.json` and SHA-pinned in `server.json`), stages canonical `Senrelay-macOS.zip` alongside the versioned archive, and publishes a gated GitHub Release from verified workflow artifacts on tag pushes.
- Clarify macOS first-launch `xattr -cr /Applications/Senrelay.app` instructions in README (EN/ZH) and website guide with copy-ready one-line commands and plain-language explanation that clearing the app quarantine flag is local to `Senrelay.app`, needs no `sudo`, and does not disable Gatekeeper globally.
- Strengthen long-tail SEO metadata and scenario guides around cross-agent conversation handoff (`跨 Agent 对话接力` / `cross-agent handoff`) on `relay-workflow.html`, keeping the existing visual layout and FAQ schema counts.

## [1.0.0-beta.8] - 2026-12-06

- Add a Claude Code plugin (`/plugin marketplace add qingsongcui/ContextCore`, then `/plugin install senrelay@senrelay`). It supplies the Senrelay MCP tools, the `/senrelay:contextcore` relay skill, and the lifecycle hooks, and reads the app's local credential at connect time instead of storing it in Claude Code settings.
- When that plugin is enabled, connecting Claude Code in the app writes only the local credential and leaves `~/.claude.json`, `~/.claude/settings.json`, and `~/.claude/skills` untouched, so the MCP server and skill are not loaded twice. Disconnecting removes only the credential. Switching between plugin and file-based connection asks you to disconnect first.
- The plugin's hooks do nothing when the app is missing or not connected, or when the app already installed its own global hooks, so a conversation is never recorded twice.
- Upgrade the frontend to ESLint 9 to clear npm audit advisories.

## [1.0.0-beta.7] - 2026-11-24

- Senrelay now supports exactly six Agents: Codex, Oh My Pi, Cursor, Antigravity, Claude Code and OpenCode. Each product has one entry; its desktop app and CLI share that entry and its configuration.
- Remove the nine extra configuration targets (Pi, Grok Build, Kimi Code, MiniMax Code, Hermes, OpenClaw, Claude Desktop, Gemini CLI, agy). Files Senrelay previously wrote for them are left in place; manage them in those tools.
- On first start, saved settings that referred to a separate Codex Desktop or Antigravity CLI entry move to Codex or Antigravity, and references to removed tools are dropped so older resources stay editable.
- Keep sibling sessions in shared Cursor and OpenCode databases apart: an import no longer overwrites another session, and a deleted session is not re-imported.

## [1.0.0-beta.6] - 2026-11-22

- Stop the local service from waiting forever when a Git checkout's `HEAD` is not a regular file, such as a named pipe. That checkout is reported without a branch instead of blocking memory startup.
- The previous production hang still has no recorded file path. Replaying memory startup against a copy of that database did not reproduce it, so this release does not claim to have identified that incident.

## [1.0.0-beta.5] - 2026-11-22

- Reorganize the local workbench around projects, personal memory, Agent profiles, collaboration drafts, and a shared resource library.
- Manage and distribute shared Skills and MCP configurations across Agents with previews, receipts, and cross-process protection for host configuration writes.
- Support Agent-led working memory with scoped rules, task state, source-linked recall, and explicit cross-Agent conversation relay.
- Localize memory workflows, retrieval feedback, and relay responses in Chinese and English.
- Refine navigation, settings, conflict review, and responsive controls throughout the workbench.

## [1.0.0-beta.4] - 2026-11-19

- Organize Agent management around six assistants and combine entries that use the same native configuration.
- Manage provider switching, native configuration imports, shared resources, backups, and recovery from the Senrelay workbench.
- Add request-level usage, retry details, pricing, CSV export, and supported account quotas.

## [1.0.0-beta.3] - 2026-11-17

- Harden execution gates for stale and discussion-only handoffs, memory corrections, and mirrored tasks.
- Correct host attribution and Claude Code hook handling; preserve authorized source identity during conversation refresh and relay.
- Protect user-owned configuration during provider activation and hook removal; strengthen project/conflict provenance and migration retry behavior.
- Recover failed management plans and semantic setup in the workbench without treating failures as successful applications.
- Verify frozen backend integrity, recursive release resources, and wheel template contents as well as frontend hashes.
- Publish a new matched Apple Silicon macOS App and Python wheel instead of replacing the existing beta.2 assets. Native builds remain ad-hoc signed, with macOS 14.0+ as the target; clean-Mac and 24-hour stability acceptance remain separate.
- Include the bilingual website keyword guides and partial-relay recovery documentation added since beta.2. Existing launch-film and MCP connector assets remain available from beta.2.

## [1.0.0-beta.2] - 2026-11-15

- Keep `/contextcore` candidate lists as short recognizable briefs without calling a model; upon concrete selection, avoid handoff-card clutter and return `transcript_paging` so the receiving Agent reads the full transcript sequentially via `read_conversation_messages` (bounded per page to stay within MCP response budgets) and compacts the entire conversation directly in context.
- Preserve native session IDs in conversation APIs, search, and relay candidates; resolve bare native UUIDs without guessing when multiple sessions match.
- Disambiguate same-repository Git worktrees across relay discovery and loaded context: preserve per-session working directories, recorded `git_branch` / `git_head`, and `worktree_code_state`, while keeping distinct same-title sessions and explicitly labeled unassigned sessions visible in newest-first, counted relay pages.
- Refresh a selected authorized native source independently of unrelated tasks and history backlogs. Selection-only reads do not create or confirm handoffs; stale, unavailable, or changing sources are reported explicitly.
- Pack long selected conversations against the serialized response budget, preserving the newest user request and timestamped latest-answer excerpts with explicit coverage. Keep protected constraints intact and defer execution confirmation until the payload fits.
- Follow Antigravity's native transcript companions and committed dialogue positions, prioritize recently changed sources, and wake background reconciliation for authorized hidden/generated history directories.
- Stop silently refreshing installed host skills during service startup or local configuration import. Explicit host installation, update, and model-management operations remain available.
- Add dual-tier working memory (`working_tasks` + governed long-term `contents` with `outdated` lifecycle, supersession version guards, Gate-0 admission checks, and `saved`/`provided`/`cited` usage receipts), project merge task migration, and frozen numbered relay selection snapshots while preserving manually created projects across startup and repair.
- Reject expired, missing, deleted, or other-consumer numbered relay selections instead of loading a different conversation. Exact native/internal IDs remain usable without a list.
- Preserve complete safety rules and task restrictions in bootstrap responses; insufficient budgets fail closed without emitting a provided-memory receipt.
- Require same-project source dialogue and a matching, relevant quote before promoting lessons. Agent promotions are labeled source-backed, not independently verified; conflict results do not complete tasks.
- Page active, historical, and combined task lists with exact totals; deep links locate the correct page beyond 200 records, and shrinking lists recover their last valid page.
- Public website (`website/`): fix hero visual layout, apply a hairline dark-olive editorial declutter across landing, guide, and comparison pages, publish the bilingual 5-way multi-agent context comparison & stack picker (`/compare.html`, `/en/compare.html`), and ship GEO/SEO round 2 updates (6-host coverage, local MCP `contextcore` / `127.0.0.1:8420/mcp/` configuration clarity, enriched JSON-LD graphs, expanded `llms-full.txt`, `Baiduspider` rules, and troubleshooting FAQ schema).
- Bump package and release baseline across backend (`1.0.0b2`), frontend (`1.0.0-beta.2`), native candidate (`build_number: 2`), `CITATION.cff`, and public documentation.

## [1.0.0-beta.1] - 2026-11-11

### Public Beta (`v1.0.0-beta.1` · macOS 14.0+ `arm64`)

- Unified in-chat `/contextcore` cross-host conversation relay inside the Agent (selection-only loads context and summarizes with `must_not_execute=true`; attaching a task continues immediately) and streamlined the workbench around three primary navigation entries (`projects`, `agents`, `usage`, plus conditional `conflicts`) with global project search and Settings-embedded change log & semantic indexing controls.
- Added whole-database SQLite online backup via `contextcore backup` and `POST /api/settings/backup` (`0600` permissions under `<data_dir>/backups/`).
- Hardened loopback security, cross-port `Same-Site` origin checks, SSRF / DNS-rebinding guards across provider/routing/OAuth/Skill endpoints, Antigravity & Cursor transcript adapters, Codex `app-server` incremental sync, and memory quote/conflict/tombstone governance.
- Added full Chinese/English parity and language switcher (`中 / EN`) to `website/guide.html`, native macOS `macOS 14.0` (`arm64`) `minos` enforcement, atomic `/Applications` installer staging, and multi-conflict host sync previews.

- Keep optional semantic retrieval and source relations disabled until explicit consent; revocation during indexing or search does not commit derived results.
- Carry indexed source quotes through automatic memory writes and reject unquoted or acknowledgement-only claims as user decisions.
- Write supported OMP, Cursor, Antigravity, and Codex Desktop Skills/prompts through preview, confirmation, and readback. Cursor and Antigravity provider changes stay in their own settings.
- Reserve the source service port before opening the database, and refuse a damaged native update before stopping the running service.

- Fixed default source startup to serve the current `dist-staging` build rather than a stale `dist` directory.
- Include all required host evidence, TypeScript extensions, six Skill templates and semantic runtime plans in wheels; missing templates now fail explicitly.
- Align pinned runtime requirements with `pyproject.toml` and `uv.lock`; remediate reported frontend and Python dependency advisories without blanket exceptions.
- Add fail-closed source/history, dependency and artifact gates. Scanner failures and incomplete/shallow history are unknown failures, not successful clean reports.
- Add reproducible candidate workflows and portable source/frontend artifacts; remote CI, production activation and public releases remain separate operations.
- Verify real non-editable wheel installation and the public console entrypoint from outside the source checkout. Fix console PID recognition, unrelated launchd registration isolation, exited-zombie handling and concurrent PID-record preservation.
- Implement managed per-file Skill links alongside copy installation, including versioned targets, previews, transactional ownership, rollback/recovery, mode changes and uninstall. Generic configuration symlink rejection remains intact.
- Carry current constraints and the selected working scene in the six-field handoff with versioned provenance; preserve task ambiguity, exclude parallel/historical contamination and fail explicitly when protected context cannot fit.
- Preserve independent deletion and source invalidation; validate supersession domains and migrate FTS mutation triggers only when availability changes.
- Add a directory-free project creation flow and actual browser acceptance on isolated synthetic data.
- Include project/reference license notices in Python artifacts and collect installed browser runtime license texts with the frontend build.
- Restructured workbench navigation hierarchy: primary navigation for Projects (`projects`), Agent Management (`agents`), and Usage & Performance (`usage`), plus conditional Pending Conflicts (`conflicts`) when conflicts exist, with Settings (`settings`, housing embedded Change Log `audit` and optional semantic search settings), language, and theme controls in the compact footer.
- Aligned plain daily-use consumer contracts across documentation: directory-free project creation (optional directory), companion source-quoted memory capture + manual/document management, and in-Agent `/contextcore` cross-host conversation relay.
- Enforced cross-Agent continuation safeguards: selecting a conversation candidate alone loads context (`must_not_execute=true`), summarizes, and waits for the user's next instruction, while attaching an explicit task continues directly.
- Documented "Agent Management" model: URL-scoped per-assistant and per-section navigation with permanent top host switcher bar and One-Click Connect; provider presets as read-only metadata without entitlement inference; one-click switch/toggle and multi-host sync with automatic rollback snapshots and conflict Diff review; file writes do not prove host process loading; scope switches invalidate open editors, plans, and receipts.
- Added transient in-memory drafts during App session lifetime with continue/discard capability, without refresh persistence or password/credential/import caching.
- Clarified Skills installation capabilities: independent file copy is the default mode (`copy`), while managed per-file version symlink (`symlink`) is an advanced option that is implemented and locally backend-tested (no script execution authorized; generic configuration directory symlinks remain rejected for safety).
- Enforced independent permission boundaries across conversation history reading, host configuration writing, and optional local semantic model/runtime downloads.
- Preserved technical interfaces: advanced JSON schemas, protocol configurations, entity IDs, and execution receipts remain accessible; unmeasured usage counts and costs are labeled as unknown rather than zero.
- Updated developer Node.js requirements to recommended Node 24 LTS (>=24.15.0; supported engines `^22.22.2 || ^24.15.0 || >=26` due to dev-only `jsdom@30.1.3`; CI Node 24), preserved Python 3.12 recommended / min 3.11 with SQLite `blobopen`, and cautioned against routine re-creation of running project virtualenvs.
### Prior implementation and acceptance records

These historical entries are not cumulative current behavior. The public specification and implementation status identify superseded scope and verification limits.

- Activated the continuation-contract and opt-in MCP release (`71ca1283f442e784-8b1a18da9775f041`) on the production `127.0.0.1:8420` LaunchAgent service.
- Completed real end-to-end `confirm_then_continue` verification across all six supported hosts: four verified as `live_host` (`antigravity`, `codex`, `omp`, `opencode`) and two verified as `live_protocol` on production `8420` (`cursor`, `claude-code`, with `claude-code` also verified as `live_host` for `new_capture` and `tool_load`).
- Fixed OMP `--no-tools` distillation overlay configuration (`app/transport.py:_resolve_omp_default_model_from_config`) so disabling `retry.modelFallback` preserves the user's configured `modelRoles` (`default` -> `smol` -> `task` -> `commit`) from `~/.omp/agent/config.yml`, and verified controlled real OMP memory distillation (including atomic decision supersession to `historical` and ambiguous conflict queueing).
- Isolated HTTP/MCP now covers the same confirm-then-continue contract as the in-process gold cases: ambiguous open tasks refuse auto-pick, only the target agent may confirm, assemble_context returns a ready continuation, completed work and historical decisions stay out of resume text, and host hook formatters remain silent.
- Closed the core handoff loop in the server contract: after confirmation, successors receive a continuation cursor (selected task, resume_from, parallel tasks, do-not-redo, active vs historical decisions). Parallel open tasks are no longer auto-selected or mixed into next_steps. Completed tasks stay out of resume targets.
- Memory quality gold cases now cover idea-vs-decision, explicit replacement, cross-project supersede refusal, duplicate capture, and edit/delete retrieval without calling a model. Live auto-distillation remains blocked while compute is off.
- Host support is now two independent evidence tables (context handoff vs config/tools). Claude Code and OpenCode cannot inherit another host’s live pass. Capability copy matches silent hooks: context is opt-in via MCP/skill.
- OpenCode’s plugin no longer inserts synthetic chat parts. MCP instructions and the six host skills describe the same trigger: the user asks to continue; hooks stay silent.

- Simplified the website context sphere: six stable host labels, a restrained rotating point cloud, sequential relay traces, and a correctly sized central brand tile.

- Refined the workbench with macOS-inspired design tokens, translucent materials, inset grouped lists, sheet dialogs, and animated segmented controls.
- Added a responsive 3D shared-context sphere to the website, with animated positions for all six supported hosts and reduced-motion support.
- Split website CSS into numbered source modules and bundle them into one stylesheet at build time.

- Background sync now computes a stat-only fingerprint for each host source set and skips unchanged histories. Manual sync still forces a full pass, so idle CPU no longer scales with total history size.
- Added Claude Code and OpenCode as supported hosts: read-only history adapters (Claude project JSONL with parentUuid leaf chains; OpenCode SQLite with legacy JSON fallback), MCP templates, Claude hooks and the OpenCode plugin, installer merge/ownership rules, and per-host capability reporting. Compute remains OMP-only; real-host acceptance is still pending.
- Updated the workbench and website to a six-tool story. The website lists both new hosts, and its four-node hero is explicitly labeled as showing only some tools.
- Added a persisted Chinese/English switch to the workbench and the website. Product copy is keyed by its Chinese source with 512 English strings; the website ships 178 English strings plus translated metadata. Missing English falls back to Chinese and fails the new `check:i18n` guard; the switch itself is covered by runtime tests in both surfaces.
- Rewrote user-facing Chinese copy across the workbench and marketing website: removed leaked engineering terms (host, compute attribution, observable metrics, metadata, synthetic), split stacked disclaimers into single sentences, and unified the six memory category names. Copy-only change; APIs, authorization boundaries, data paths and stored values are unchanged.
- Replaced the desktop shell, Skill foundry, per-item approval inbox, and backup flow with a browser workspace plus macOS local service.
- Shared project memory is written directly by authorized Agents. Only ambiguous conflicts require review.
- Cross-agent handoff requires a six-part readback and explicit confirmation.
- Conversations and memories delete independently and permanently.
- Local history readers now handle Codex rollout files, Cursor SQLite composer messages, OMP JSONL, and Antigravity brain transcripts; unknown formats fail explicitly. Unsafe compute paths remain blocked.
- Earlier unreleased notes about Skill drafts, emergence reports, and the 12-tool approval surface are superseded and are not current behavior.
- Conversation ingestion and distillation queueing share a transaction; same-session OMP hooks preserve incremental turns.
- Conflict resolution, content tombstone checks, and copied-handoff invalidation are transactional. MCP edits require current versions and use authenticated host identity.
- Setup preview is read-only; writing and removing host configuration require separate explicit confirmation. Date-only end filters include the selected day.
- OMP distillation parses completed assistant messages from the actual JSONL event stream; malformed output no longer becomes an empty successful result. Unknown usage remains unknown. Temporary execution settings disable implicit retry/model fallback.
- Hook requests now return project memory and cross-agent continuation context, including six-field cards awaiting explicit confirmation; paused collection retains shared-context access and empty lifecycle hooks do not create conversations.
- Distillation receives indexed conversation messages and current decision versions. Explicit user-evidenced replacements preserve historical decisions; ambiguous, stale or unsupported replacements become conflicts instead of silently retiring records.
- Project reconstruction no longer treats conversation titles as project identities; repeated explicit metadata reuses the project. Project merge respects permanent-deletion tombstones.
- Added separate reusable-compute consent and host selection. Cursor/Codex/Antigravity sources can use an explicitly authorized OMP compute connection; missing/revoked consent keeps work pending, preserves source provenance and meters the actual compute host.
- Preserved source dialogue chronology across import and processing. Codex replayed parent headers no longer overwrite owning thread identity, and Cursor threads sharing a SQLite file remain separate.
- Valid Antigravity companion transcripts recover malformed primary logs; genuinely damaged source sessions remain explicit partial-sync failures while valid sessions import.
- Handoff cards snapshot source revisions and reject stale confirmations/reads, honor the explicitly selected task, exclude successor self-turns from predecessor evidence, and audit the authenticated confirming Agent.

## 1.0.0-alpha

- Initial local-first ContextCore app:
  - FastAPI + SQLite backend.
  - React/Vite desktop UI.
  - Tauri v2 shell with backend sidecar.
  - Streamable HTTP MCP and stdio MCP entrypoints.
  - Approval inbox, audit log, backup/restore, permissions, Skills, and optional semantic search.

[1.0.0-beta.2]: https://github.com/qingsongcui/ContextCore/compare/v1.0.0-beta.1...v1.0.0-beta.2
[1.0.0-beta.1]: https://github.com/qingsongcui/ContextCore/releases/tag/v1.0.0-beta.1
