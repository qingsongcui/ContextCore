# Release readiness: implementation, gaps and evidence

Requirements: [public specification](SPECIFICATION.md). Verification summary and historical observations: [evidence register](evidence.md). Operational commands: [application guide](../app/README.md).

**Current source version: `1.0.0-beta.9` (Python `1.0.0b9`, macOS 14.0+ on Apple Silicon, ad-hoc signed).** Its tag-triggered CI and gated GitHub Release build report their own receipts at [`v1.0.0-beta.9`](https://github.com/qingsongcui/ContextCore/releases/tag/v1.0.0-beta.9) and the [Actions runs](https://github.com/qingsongcui/ContextCore/actions). No maintainer-Mac in-place Beta.9 upgrade check is claimed here.

**Last maintainer-Mac verified public release: `1.0.0-beta.8` (macOS 14.0+ on Apple Silicon, ad-hoc signed).** The [release tag and asset receipts](https://github.com/qingsongcui/ContextCore/releases/tag/v1.0.0-beta.8) identify the source commit. The download named `Senrelay-macOS.zip` is native build 17. Its SHA-256 is `743a8b88d20df5c1eb80eb5bdd1b1118784d73abef96a52693a7eaa0e38283d4`.

## Beta.9 verification

Before tagging, the release tree passed the full local backend suite (`1778 passed, 1 skipped, 0 failed` in 318.15s; the 1 skip is the default-disabled opt-in benchmark), the frontend suite (`272 passed` across 22 test files, plus `lint`, `typecheck`, `check:i18n` with 1,935 keys, and `build`), the website build and all six checks (`check`, `check:brand`, `check:interactions`, `check:i18n`, `check:sphere`, `check:analytics`) in both local preview and `SITE_URL=https://senrelay.com/` production modes, `scripts/tests` (`29` unittest tests), and `scripts/verify_repository_security.py` (zero npm/pip advisories, hygiene scan clean).

Beta.9 raises `bootstrap_working_memory` default `max_tokens` from 12,000 to 32,000 (explicit 1–64,000 still supported), makes `sweep_memory_lifecycle` a `dry_run=True` zero-write read-only preview by default with MCP tool and `contextcore sweep-memory-lifecycle` CLI surfaces (unit-tested with a SQLite write-denying authorizer), upgrades GitHub Actions to Node 24 runtimes, syncs the `.mcpb` bundle to `1.0.0-beta.9` (with a `server.json` SHA-256 pin regression check), and extends the tag-push release workflow to publish `Senrelay-macOS.zip`, `senrelay-contextcore-mcp.mcpb` and `SHA256SUMS` from verified CI artifacts. Native CI checks run on GitHub-hosted runners, not on the maintainer Mac's live database or 8420 service.

## Beta.8 verification

Beta.8 adds the Claude Code plugin (`plugins/senrelay`) and plugin-aware connection: with the plugin enabled, connecting Claude Code writes only the 0600 credential and the ownership manifest (`delivery: plugin`). Before tagging, the release tree passed the backend suite (1,762 passed, 1 skipped) and CI on `f7f3c69` (all five jobs). The native candidate (build 18, ad-hoc signed) passed `verify_bundle.py` and `verify_native.py` (Chinese and English, synthetic data).

On the maintainer Mac, the installed beta.7 app and an integrity-checked database backup were saved first. Beta.8 replaced it in `/Applications` and started its bundled service on the existing data directory (`/health` reported `1.0.0b8`). The plugin was installed from the GitHub marketplace. In the workbench, revoking the stale file-based Claude Code connection removed only the credential and manifest; re-enabling all three capabilities previewed and wrote only those two files, and left `~/.claude.json` and `~/.claude/settings.json` byte-identical. `claude mcp list` reported `plugin:senrelay:contextcore` connected through the header helper. A headless Claude Code session called `bootstrap_working_memory` through the plugin, its three lifecycle hooks were queued and drained by the service, and the conversation was captured.

Not covered: a clean Mac, Developer ID signing and notarization, Cursor or other hosts through a plugin, and the in-app connection copy, which still describes installing a skill when the plugin supplies it. During the run, one `POST /api/manage/agent-preferences` returned 500 (`database is locked`) while the service was syncing history right after startup; it did not recur on retry and predates this release.

## Beta.7 verification

Beta.7 supports exactly six Agents (D065) and keeps sibling sessions in shared Cursor and OpenCode databases apart. Before tagging, the release tree passed the backend suite (1,741 passed, 1 skipped), the frontend suite (272 Vitest tests, lint, types, build, 1,935 bilingual UI keys), and the website build and checks. The build-17 bundle passed `verify_bundle.py`, `verify_archive.py`, `verify_hook_distribution.py`, `verify_data_lifecycle.py` and `check_release_readiness.py` in isolated HOME and data directories. The tag's release CI runs the same gates and attaches its own native candidate.

The startup migration was run against an online backup copy of the maintainer database, not the live file: both migration flags were set, SQLite `quick_check` returned ok, every stored host field held one of the six ids, `/hosts` listed six Agents, and a resource previously assigned to a removed host saved again. A second start changed nothing. This does not replace a clean-Mac Gatekeeper check, Apple notarization, or per-surface live host acceptance.

## Beta.6 verification

The [Beta.6 release CI](https://github.com/qingsongcui/ContextCore/actions/runs/45003075534) passed the required backend, frontend, website, dependency, and macOS lifecycle gates on commit `8d9e2a4`, then produced the portable source archive, Python wheel, and a separate native candidate. Those CI files are attached beside the build-15 app archive. The CI native candidate is `Senrelay-1.0.0-beta.6-macOS-arm64.zip` (build 10). It is the gated runner build, not a replacement for `Senrelay-macOS.zip`.

On the maintainer Mac, Beta.5 build 14 was replaced with build 15. The existing database remained: 55 projects, 2,977 conversations, 199 contents, and 16 working tasks, with SQLite `quick_check` ok. That upgrade does not replace a clean-Mac Gatekeeper check or Apple notarization.

A Git checkout whose `HEAD` is not a regular file no longer blocks service startup; that checkout is reported without a branch. The 2026-11-22 service hang has no recorded file path and was not reproduced from a database copy, so this release does not identify that incident.

## Beta.4 verification

These counts belong to `1.0.0-beta.4`, not the current public release.

| Gate | Result |
|---|---|
| Backend default suite | 1,734 passed, 6 skipped |
| Opt-in 100k usage benchmark | 1 passed in its own CI step |
| Frontend | 236 Vitest tests passed across 15 files, with lint, types and 1,709 bilingual UI keys checked |

The [Beta.4 release CI](https://github.com/qingsongcui/ContextCore/actions/runs/44494806670) is the source for these counts. The [product and website CI at `f50b7bd`](https://github.com/qingsongcui/ContextCore/actions/runs/44498449703) reported the same counts. The published release includes fresh first-launch and in-place Beta.3 upgrade checks with isolated Applications, HOME, and data. Physical clean-Mac Gatekeeper prompts, reboot behavior, external account/OAuth/billing and per-surface live host checks each require their own evidence.

## Approved Beta scope

The first public release is an ad-hoc signed, unnotarized Apple Silicon Beta. Developer ID, notarization, Intel and billing are outside this release gate; functionality, data safety, host compatibility and clean-system installation remain mandatory.

## Evidence rules

- Historical baseline checks do not validate the current shared checkout; a passing source suite does not validate an installed wheel.
- Bundled host grades describe a reference testbed. A new installation starts unverified until its own observations exist.
- Keep parser/configuration/protocol/host consumption/model effect/daemon deployment evidence separate, including Desktop versus CLI surfaces.
- An unsupported feature is a delivery gap, not an external authorization prerequisite. Optional semantics/relations are first-release scope, not deferred scope. No full multi-host configuration replacement claim is justified by the subset below.
- Preserve private raw transcripts and execution attachments outside public artifacts. Public summaries are not raw evidence links.

## Full category mapping

All paths in this table are relative to the repository root. Every row remains subject to current integrated verification, even when historical checks are recorded.

| Category / decisions | Current implementation location and boundary | Remaining evidence or delivery gap |
|---|---|---|
| Distribution and frontend serving | `app/backend/app/cli.py`, `frontend_release.py`; source default discovers `app/frontend/dist-staging`, explicit `--frontend-dir`, immutable snapshots, `--no-static`. Stale `dist` is not an automatic fallback. | Automated `check_release_readiness.py` verifies copied-source default serving, stale-`dist` rejection, and `--no-static`; clean-Mac physical installation and upgrade acceptance remain separate. |
| Installed Python resources | `app/backend/pyproject.toml` console entrypoint and package-data globs cover integration JSON/TS, six Skills and semantic runtime resources. | Automated `check_release_readiness.py` verifies installed-wheel 11-resource loading/rendering and fail-loud behavior outside the source checkout. |
| Dependencies and checks | Backend metadata/requirements/lock, frontend manifest/lock, repository security script and CI definitions. | Lock/install/audit gates run via `scripts/verify_repository_security.py` and official npm registry checks without altering global registry settings. |
| Matched releases and process safety | `app/scripts/prepare_release.py`, `launch_release.py`, `app/backend/app/runtime.py`; matching manifests and external verifier; stopped-service activation; verified process identity on stop. | Activation/readiness and runtime lifecycle checks are covered in automated suites; LaunchAgent reboot autostart on a clean Mac requires physical-device verification. |
| Host discovery and capture (D008, D025–D030, D059, D061) | `services/host_registry.py`, `connection_service.py`, `history_watcher.py`, `adapters/`; metadata discovery separate from authorized history access and local runtime observations. Cursor CLI `store.db` and desktop `state.vscdb` use distinct SQLite schemas and surface-specific adapters. Antigravity has partial/damaged legacy sources. | Verify each local installation and surface; metadata present is not loaded. Reference history/new-capture grades below are not universal all-host proof. |
| Cross-Agent handoff (D003–D007, D063–D064) | `handoff_service.py`, `handoff_page_service.py`, `mcp_server.py`, `project_service.worktree_code_state`, six integration Skills; short-brief candidate discovery, Git worktree/branch disambiguation, full-transcript sequential paging via `read_conversation_messages` (`transcript_paging`), frozen selection snapshots, and `working_tasks` / `must_not_execute` fail-closed execution gates. Lifecycle hooks capture/report only. | Protocol `hnd_...` endpoints remain for explicit protocol use while user-facing `/contextcore` uses full-transcript compaction without a six-element summary card; D007 quota-exhaustion/no-predecessor-summary has synthetic test coverage; historical live-host grades predate `Beta.2` changes and do not certify untested surfaces or live memory writes. |
| Silent hooks (D063) | `integrations/cc_hook.py`, `omp_extension.ts`, `opencode_plugin.ts`; lifecycle reports, not unsolicited context injection. | Covered by automated regressions and `verify_hook_distribution.py` across all six hosts; live interactive host-chat behavior remains per-installation. |
| Automatic memory and compute (D001, D009, D012, D037–D038) | `distillation_service.py`, `processing_jobs.py`, `transport.py`; persisted jobs, selected/authorized OMP compute, defaults disabled. Raw history and extracted memories are distinct. | Three historical real OMP runs used synthetic inputs; not long-term private-history quality evidence. New model calls require explicit authorization. Missing usage/cost stays unknown; no claim that a catalog entry is callable. |
| Shared memory/edit/version/conflict (D002, D013–D015, D033, D041, D064) | `content_service.py`, `working_memory_service.py`, `conflict_service.py`, `governance_guardrails.py`, `retrieval_service.py`; shared retrieval, dual-tier `contents` + `working_tasks`, `outdated` archival, supersession version checks, source-backed `promote_task_lesson`, `saved`/`provided`/`cited` receipts, and ambiguous conflict resolution. | Mutation/CAS/restore/conflict, worktree, and Web/Agent consistency regressions are covered in automated tests; live host memory writes remain unverified in the reference matrix. |
| Independent permanent deletion (D010–D011, D032) | `content_service.py`, `conversation_service.py`, `derivation_service.py`, processing jobs, canonical `tombstones` table and derived cleanup. | Automated tests and `verify_data_lifecycle.py` cover stale versions, in-flight work, imports, old handoffs, semantic/relations cleanup and non-resurrection. Not forensic disk erasure; surviving independent memory is not cascade-deleted. |
| Projects/workbench/search (D016, D018–D023) | `project_service.py`, `connection_service.py`, project/content/conversation routers and frontend project pages; conceptual projects, directory associations, history reconstruction, rename/merge/split/archive and project filtering. | Covered by backend/frontend suites including directory-free creation, source-backed reconstruction, and archive search. |
| Import/details/batch maintenance (D017, D023, D031) | `importer_service.py`, `bounded_import.py`, content routes and frontend documents/memory UI; text/MD/TXT/JSON/PDF/Word, detail/provenance and batch operations. | Format/error/long-content and batch stale-version checks are covered in automated suites; no crawler/OCR scope. |
| Lexical/context/evidence (D061–D062) | `retrieval_service.py`, `context_epoch_service.py`, retrieval routes; FTS5, evidence paging/version checks, budget/protected-zone assembly and checkpoint invalidation. | Automated tests verify unknown total host context, protected-budget refusal, tool pairing and exact parameters, source edits/deletes and cache invalidation. No numerical context-loss or time-saving guarantee. |
| Optional semantics (D062) | `semantic_service.py`, `semantic-runtime-requirements.txt`, `semantic-runtime-wheels.json`; consented isolated local runtime/model plans, fixed model revision, offline worker. | Source/pinned manifests do not prove local installation or retrieval quality. Runtime preparation, model download and inference remain opt-in and require explicit user consent. |
| Optional source-backed relations (D062) | `retrieval_service.py`; SQLite **`retrieval_relations`**, candidate/source/version governance and separately authorized extraction. Fresh settings keep relations disabled until explicit consent. | Relation source/version/deletion rules are covered in automated tests; real model extraction quality remains separate. Candidate edge is not a confirmed user decision. |
| Providers/models and checks (D060) | `management_service.py`, `provider_checks.py`, native format adapters, management UI; definitions, binding, catalog, distinct reachability/auth/inference checks. | Isolated format/readback and SSRF checks pass in automated suites. Real credentials and potentially paid inference need separate consent. Native activation is format-dependent, not universal live adoption. |
| Routing/failover/aggregation (D060) | `routing_service.py`; independent bearer authorization, direct/routed modes, streaming, attempt accounting and explicit mapping/fallback configuration. | Local fake-upstream protocol/cancellation/tool/usage/recovery checks pass in automated suites; real provider parity and authorized fallback eligibility remain external prerequisites. Do not silently drop unsupported modalities or promise all-protocol equivalence. |
| Usage/performance (D038, D060) | Aggregates across the selected period, logical requests and their attempts, CSV export, sampled timing, currency-specific estimates, price snapshots and reviewed corrections. | Cross-provider retry groups can overlap. Unobserved calls and external invoices remain unknown. |
| Third-party MCP (D060) | `management_service.py`, `integrations/config_transactions.py`; discovery, selected-host plan/apply/readback, explicit probes. | External HTTP/SSE connections and stdio process launch need consent. `tools/list` does not prove host loading; wider host formats vary. |
| Skills (D060) | `management_service.py` local/pinned public GitHub/ZIP import, bounded custom registry manifest, independent-copy and managed-version-link plan/update/uninstall/version recovery. | Managed per-file version links and multi-file Skill directory preservation are implemented and backend-tested; arbitrary source/configuration symlinks remain rejected. Registry supports only its bounded manifest schema, not a universal registry standard. Private GitHub authentication unsupported. |
| Prompts (D060) | `management_service.py`, format adapters and configuration transactions; import/edit/version/diff and owned-fragment apply. | External-edit/collision/restore checks pass in automated suites; actual host prompt consumption remains per-host. Preserves original handoff/user rules. |
| Accounts/OAuth/Keychain (D060) | Authorized account bindings, Keychain, explicit quota refresh for supported Codex subscriptions and provider accounts, and native usage links. | A real account must separately authorize its official source. A saved balance carries its retrieval time. |
| Project configuration bundles (D060) | `management_service.py` bundle entities and plan composition, frontend bundles. Selected host changes are global host configuration, not automatic project execution. | Composition/version-conflict/recovery checks pass in automated suites; binding metadata is not a verified host reload. |
| Native configuration and backup (D060) | Host- and resource-scoped source preview, selected import with fingerprint checks, Senrelay definition backup and reviewed restore. | Credentials require local reattachment. Actual host loading and application access need separate verification. |
| Security/audit/lifecycle (D027, D039, D042–D047) | `security.py`, `runtime.py`, mutation audit, token store and configuration transactions; loopback, opaque browser session IDs/CSRF, Agent and router credentials, OS-user boundary. | Isolated threat/CSRF/SSRF/stop/start checks pass in automated suites. Raw transcript secrets retained by design; audit/export must not leak them. LaunchAgent reboot behavior and clean-Mac upgrades require separate physical-device verification. |
| Design and commercial claims (D048–D058) | Frontend native CSS/theme/motion, website (`index.html`, `guide.html`, `compare.html`), `$0 MIT` pricing/When-NOT-to-use disclosures, and brand assets. | Automated UI/website/i18n/brand/interaction/sphere checks pass; no fixed hex colors or invented FPS as user requirements. D058 restriction revoked. No external paid proof, deadline or measured time-saving claim. |

## Reference host matrix, not local-install acceptance

Source: [bundled capability reference](../app/backend/app/integrations/host_capability_evidence.json). Exact grades describe the recorded testbed only.

| Host | history_read | new_capture | tool_load | memory_read | memory_write | handoff_readback | confirm_then_continue |
|---|---|---|---|---|---|---|---|
| Codex CLI | live_protocol | live_host | live_host | live_host | synthetic_tested | live_host | live_host |
| OMP CLI | live_protocol | live_protocol | live_host | live_host | synthetic_tested | live_host | live_host |
| Cursor Desktop | live_protocol | live_protocol | live_host | live_protocol | synthetic_tested | live_host | live_protocol |
| Antigravity Desktop | live_protocol | live_protocol | live_host | live_host | synthetic_tested | live_host | live_host |
| Claude Code | live_protocol | live_host | live_host | live_protocol | synthetic_tested | live_protocol | live_protocol |
| OpenCode | live_protocol | live_host | live_host | live_host | synthetic_tested | live_host | live_host |

Four `live_host` confirmed-continuation records and two `live_protocol` records are retained. Codex CLI results do not certify Codex Desktop. Cursor new capture is database sync, not a claim of hook consumption. Cursor live CLI execution was blocked by billing/subscription; Claude Code returned provider 402. All six live-host memory-write invocations remain unverified. Fixing billing would permit another authorized test, not automatically close these cells.

## Release verification checklist

Run the full verification suite in [CONTRIBUTING](../CONTRIBUTING.md), plus `python3 -m unittest discover -s scripts/tests -v`, `app/scripts/check_release_readiness.py`, `app/macos/verify_bundle.py`, `app/macos/verify_archive.py`, `app/macos/verify_hook_distribution.py`, `app/macos/verify_data_lifecycle.py`, `app/macos/verify_native.py`, and `scripts/verify_repository_security.py`. Scope gaps and external prerequisites above remain visible alongside passing automated checks. No production LaunchAgent change, host modification, real account login, paid model call/download, or public release is triggered automatically by running verification scripts.
