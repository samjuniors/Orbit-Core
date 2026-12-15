# Orbit Core v0.35.1 — next patch (2026-12-13; PROPOSED)

- Every bug and unrun check left open by the v0.35.0 prerelease moves to **v0.35.1** (milestone [v0.35.1](https://github.com/samjuniors/Orbit-Core/milestone/1)). Scope, exclusions and gates: [RELEASE-PLAN-v0.35.1.md](RELEASE-PLAN-v0.35.1.md).
- RAD OS-isolation work (#138, #136–#147) stays held for **v0.36.0** (milestone [v0.36.0](https://github.com/samjuniors/Orbit-Core/milestone/2)). Further v0.36 scope is set after competitor research.
- No release is authorized by this plan.

---

# Orbit Core v0.35.0 — Release readiness (2026-12-12; Prerelease Published / `stable` HOLD)

## Current baseline

- Canonical repository: `samjuniors/Orbit-Core`; current `main` is `4c0cdb3a9e2c64aa3d240f194dd7948374eecfa5`. Immutable tag `v0.35.0` remains at publication commit `094d3d924017c535decca6baa9573617d3a8ba35` (post-release documentation synchronization does not move the tag). `VERSION=0.35.0`; `NEXT_VERSION=0.36.0`.
- **`v0.35.0` is published as a prerelease** (https://github.com/samjuniors/Orbit-Core/releases/tag/v0.35.0, workflow [#48965707756](https://github.com/samjuniors/Orbit-Core/actions/runs/48965707756)). `v0.34.0` remains the latest `stable` release.
- `main` CI [#48964967726](https://github.com/samjuniors/Orbit-Core/actions/runs/48964967726) passed 7/7.

## Integrated v0.35.0 scope (merged to `main`)

- #213: Autopilot Phases D/E (goal-to-draft-PR factory and Antigravity worker).
- #215: Windows setup consent prompt before process-only PowerShell policy override.
- #216 / #223: MCP clean-shutdown hardening and CI `faulthandler` diagnostics (`#188` remains open).
- #217: Windows clean-reset SQLite WAL/SHM refresh and fail-closed access-error handling (`#85` closed).
- #219 / #220 / #222 / #224: Antigravity worker terminal sandbox, session `--settings` pin, and shared/project-grant preflight.
- #48, #78, #126, #127, #141, #195, #218, #221, #225, #226, #227, #228, #229: release templates, isolated CDP browser QA (experimental), optional external reviewer, research-first gate, adaptive execution advice, default multi-step Orbit routing (`UserPromptSubmit` hook + launcher), candidate packaging, and test/timing fixes.

## Acceptance evidence already available

- Windows full unit suite on `0187022` (`python -m unittest discover -s tests -q`): **1,121 tests, 75 skipped, 0 failures**.
- `python scripts/check_release_readiness.py`: **PASS** (`RELEASE_READINESS_PASS`).
- `python scripts/check_version.py --strict-bundle`: **PASS** (`Version manifest OK: 0.35.0`).
- `python scripts/build_release.py --verify` and `python scripts/build_plugin_suite.py --check`: **PASS** (Universal Setup ZIP, Antigravity Plugin ZIP, Plugin Suite ZIP).
- `python scripts/smoke_release_zip.py`: **PASS** (`DISPOSABLE_INSTALL_AND_STDIO_SMOKE_PASS`, 59 tools).
- `python scripts/check_repo.py . --strict`: **0 errors, 0 warnings**.
- Previous Windows targeted suites: #217 reset (12/12 PASS), disposable locked SQLite recovery (177 entries), junction/reparse (40/40 PASS), mission mutex interop (7/7 PASS), disposable `ORBIT_SETUP_HOME` install (59 tools).

## Remaining release blockers

- #219 full interactive signed-in **Antigravity Autopilot mission** on a local terminal: **NOT RUN** (direct `agy -p` probes passed; full Orbit mission still required), plus renewed signed-in Codex/Claude Code/Antigravity multi-step host acceptance after #195.
- #189 cross-user/admin-vs-standard and UAC split-token live mission test: **NOT VERIFIED** (only one active Windows console session; current token Medium integrity).
- #72 signed-in Antigravity GUI false-denial probe: **NOT RUN**.
- #90/#91/#92 live Codex and Antigravity specialist acceptance: **NOT RUN**.
- #188 remains OPEN: mitigation/stress passes, but the original native crash has not been reproduced and root cause is not established.
- A real fresh Windows user profile install is still NOT VERIFIED; only isolated `ORBIT_SETUP_HOME` and disposable ZIP smoke tests ran.
- #138 and RAD P0–P2 draft PRs #136–#147 remain OPEN / HOLD per `CLAUDE.md`.
- Anthropic plugin directory submission is prepared in Notion but **NOT SUBMITTED**; strict CLI validation and portal Validate/security scan remain NOT RUN.

## Release decision

**v0.35.0 is NOT READY.** Do not dispatch the release workflow, create a tag, publish assets or install this source into the real user profile until the remaining live host/security gates are completed (or explicitly waived by the owner), exact-head CI and package parity pass on the final commit, and the owner approves publication. See [RELEASE-ACCEPTANCE-v0.35.0.md](RELEASE-ACCEPTANCE-v0.35.0.md) and [AGENT-HANDOFF.md](AGENT-HANDOFF.md).

---

## Historical: Orbit Core v0.34.0 — Claude Code adoption gate (2026-11-30; HOLD)

## 2026-12-04 — Phase 2 security verification, Windows Python discovery & host acceptance (v0.34.0 HOLD)

- **Branch & PR:** `fix/v034-183-security-review-containment` ([PR #209](https://github.com/samjuniors/Orbit-Core/pull/209), targeting PR #191 `claude/funny-bell-sxccz9`), continuing from Phase 1 commit `a274542`.
- **Phase 2 hardening & tests:** Hardened `Orbit.ps1` and `installer.py` (`orbit.cmd` / `Orbit Update Manager.cmd` + `python_binary()` + legacy `py -3` batch hash allowlist) against Microsoft Store `WindowsApps` aliases (`tests/test_windows_python_discovery.py` + `tests/test_windows_setup_launcher.py` PASS); added `#184` legacy-downgrade-reupgrade continuity, DPAPI unavailable/wrong-user fail-closed `HOLD_SOURCE_SNAPSHOT_KEY_UNAVAILABLE` (zero plaintext fallback), and WAL concurrency tests (`tests/test_windows_source_key.py`); added `#189` crash-recovery, handle non-inheritance, and permissive-DACL squatting tests (`tests/test_windows_mission_interop.py`); ran `50/50` clean Windows MCP stress iterations (`#188`); verified Claude Code CLI `2.1.332` `--plugin-dir` consent denial + read-only `orbit_project_scan` & `orbit_project_resume` (`PASS`), Antigravity CLI default MCP denial (`CLI PARTIAL PASS`; IDE GUI `NOT VERIFIED`), and Codex CLI flag acceptance (`BLOCKED` at 401 auth).
- **Still open before release:** Independent review sign-off on PR `#209` and PR `#191` (`12/19` threads open), multi-account DPAPI (`#184`) and cross-user/session/UAC mutex (`#189`) manual tests, owner decision on fresh-profile DPAPI downgrade fail-closed tradeoff and static plugin `"command": "python"` Store risk, `#188` root cause, interactive Antigravity IDE GUI & authenticated Codex checks.
- **Disposition: v0.34.0 remains HOLD.** See [RELEASE-ACCEPTANCE-v0.34.0.md](RELEASE-ACCEPTANCE-v0.34.0.md) and [AGENT-HANDOFF.md](AGENT-HANDOFF.md).

## 2026-12-04 — Phase 1 security review of PR #209 (v0.34.0 HOLD)

- **PR #209 audit & hardening (`fix/v034-183-security-review-containment`):** Independent review of `5e9762a` uncovered and fixed: (1) missing local fixed NTFS / UNC / `VolumeSerialNumber` validation in `orbit_specialists._visual_pin_root`; (2) `..` path-segment bypass over junctions in `orbit_mcp.project_root` and security/visual scanners; (3) permissive `share=7` / swallowed Windows `unreadable` dirs / omitted `partial_reasons` (`SYMLINK_OR_REPARSE_SKIPPED`, `UNREADABLE_DIRECTORY`) in `_visual_walk`, `scan_project`, and `scan_visual_project`; (4) `.orbit` NTFS junction bypass in `orbit_mcp.checkpoint` and `snapshot()`.
- **Open blockers & gates:** `#184` second-user DPAPI & downgrade tradeoff approval, `#189` cross-user/session/UAC mutex security, `#188` uncaptured original crash root cause (Windows stress `20/20` PASS), Windows Store `python.exe` alias in `Orbit.ps1` / Antigravity & Codex plugins, interactive Antigravity IDE GUI / Claude Code / Codex acceptance, and independent security sign-off on PR #209 & PR #191 (`12/19` threads open).
- **Disposition: v0.34.0 remains HOLD.**

## 2026-12-04 — v0.34.0 security & Antigravity acceptance update (HOLD)

- **Branch / PR status:** Integrated PR `#191` (`claude/funny-bell-sxccz9`, head `1e00fecd`, CI [#47079582630](https://github.com/samjuniors/Orbit-Core/actions/runs/47079582630) 7/7 PASS) had an active `#183` Windows junction-bypass defect in `orbit_security_review_plan` and `orbit_decision_route` (`project_root(a)` called `.resolve()` before `scan_project` / `scan_visual_project`). Fixed and regression-tested on `fix/v034-183-security-review-containment` (branched from `1e00fecd`, stacked onto `#191`), along with missing Windows `MAX_TOTAL_ENTRIES` empty-dir test (`#9/#15`) and pre-created wrong-type/restrictive-DACL mutex fail-closed tests (`#189`). Synced `plugins/claude-code/orbit-core/runtime/` and rebuilt `ORBIT-Claude-Desktop-v0.34.0.mcpb`.
- **Antigravity host gate (`agy 1.5.20`, disposable project & `ORBIT_LOCAL_DB`):** Built v0.34.0 Antigravity plugin passed `agy plugin validate --strict --json` (exit 0; 1 non-blocking `no logo` note). Live signed-in `agy -p` discovered all `59` `orbit-core-v034` tools, surfaced `instructions.md`, enforced `request-review` auto-denial, executed scoped multi-step plan/scope-check/fix/unittest/checkpoint, resumed checkpoint/task state across restart, honored opt-out (`0` MCP calls), rejected `../` traversal, and excluded a Windows junction from `orbit_security_review_plan`. Open risks: plugin `mcp_config.json` defaults to bare `"python"` (hits Windows Store stub on fresh profiles without `ORBIT_PYTHON`), Antigravity IDE GUI flows are unverified, DPAPI downgrade-then-re-upgrade loss (`#184`) and second-user profile + cross-user/session mutex behavior (`#189`) remain open, and 12/19 PR `#191` review threads remain open awaiting human/security sign-off.
- **Disposition: v0.34.0 remains HOLD.** See [RELEASE-ACCEPTANCE-v0.34.0.md](RELEASE-ACCEPTANCE-v0.34.0.md) and [AGENT-HANDOFF.md](AGENT-HANDOFF.md).

## 2026-12-03 — integrated candidate update (HOLD)

The Windows/POSIX repair stack from draft PRs #206 → #207 → #208 has been merged into the main-based integrated candidate PR #191 at `e7de9299f2c4422b14018882a9a326ca4b77b24d` (parents `5c0e8c6` and `4ec7d29`) and pushed as head `90f3d1b8bcb35d1890007ba5f45a747fd93707cd`; no conflicts were reported. PR #191 remains a draft and is not merged to `main`.

- Windows Python 3.13 full suite: **1,004 tests, 74 skipped, 0 failures** on the complete rerun. One `WinError 5` occurred in the first full run during a disposable manifest replace; isolated test and full rerun passed.
- Strict bundle parity, release readiness, Claude Code plugin parity (282 files), diff check, release ZIP verification and disposable install/MCP stdio smoke (59 tools): **PASS**.
- Local unpublished artifact SHA256: Universal ZIP includes this document, so its final hash is recorded in PR #191/Notion rather than embedded here. Antigravity ZIP `2bcc3929c039f36f7042800ed3ab2673acdbf366d4f9c88598bc881b2f9f7401`; Plugin Suite ZIP `33990e571c3bfeb9438302a823aac9ed86f53560f502c4941003ff86546935ac`; Claude Desktop MCPB `04863f6eb967722e944c50aeccd498a7f334e4fcf387a0f3d6fd24b0ddc70c9d`.
- PR #208 exact-head CI #47061256712 passed 7/7; PR #191 prior head CI #46938484022 passed 7/7. The pushed integrated PR #191 head `90f3d1b8bcb35d1890007ba5f45a747fd93707cd` also passed exact-head [CI #47064216245](https://github.com/samjuniors/Orbit-Core/actions/runs/47064216245), **7/7**. Windows Python 3.12 ran 1,004 tests with 44 skips and zero failures; all 12 disposable upgrade rehearsals (v0.24.1–v0.33.1) and both MCP stress jobs passed.
- PR #191 currently has 12 unresolved of 19 review threads; independent security sign-off is NOT DONE. The requested Codex review was blocked by the account's code-review usage limit (GitHub comment #7371947952); no independent review was produced. Issues #183, #184, #188 and #189 remain OPEN. DPAPI fresh-profile/second-user/recovery, signed-in Claude Code/Codex/Antigravity acceptance and owner acceptance of the fresh-profile downgrade/source-snapshot limitation remain required.

**Disposition: v0.34.0 HOLD.** Do not merge, publish, install or migrate profiles until exact-head CI, independent review, host acceptance and owner decisions are complete.



## v0.34 Windows Setup follow-up (2026-11-30)

- Draft Windows one-click setup change removes bare helper lookup, validates candidate paths and prefers supported PATH Python with Tkinter. Registered interpreter fallback and explicit `ORBIT_PYTHON` are covered by disposable discovery tests on native Windows.
- This does not validate the Claude marketplace bootstrap, a clean Windows account, or actual IDE installation and activation. The independent review, security and signed-in host gates below remain open; v0.34.0 stays on HOLD.

v0.34.0 requires that a connected Claude Code agent is shown to **actually invoke** Orbit in an existing project without being told the tool names. The 2026-11-30 investigation and fix are recorded in [AGENT-HANDOFF.md](AGENT-HANDOFF.md). Gate status: server instructions and skill triggers implemented and Windows-tested; headless A/B shows Orbit used for resume and checkpoint, correctly skipped for one-step edits (owner decision: multi-step work only), but 0/6 runs registered a multi-step feature in Orbit on their own; the new user-invoked `/orbit-core:orbit` command ran the full resume → plan → scope check → checkpoint flow in 3/3 headless runs (see AGENT-HANDOFF.md table). Codex: Orbit used for resume in both versions; Codex did not surface the new MCP instructions to the model, so Codex adoption depends on its skill/AGENTS.md; multi-step runs BLOCKED by the elevated-sandbox credential error. Antigravity (v0.32.0 only): Orbit tools callable with an allow-rule, but no unprompted use when reopening a project; multi-step BLOCKED by headless command denial. Candidate: unprompted `orbit_project_resume` on reopen (n=1); unexplained Gemini 400 on a `questions` schema in 2/5 runs with two Orbit servers connected; fresh-Windows `python` Store-stub launch risk open. Acceptance scenarios A–G (new project, existing project, feature, debug, pause/restart recovery, opt-out, fresh profile) must be recorded with transcripts showing tool calls before release.

---

# Orbit Core — current v0.33 integration and acceptance gate (2026-11-18)

**Continuity note (2026-11-22):** Cross-agent resumption rules are maintained in [AGENT-HANDOFF.md](AGENT-HANDOFF.md). This v0.33 candidate intentionally uses the manual-main-only release workflow documented in [RELEASE-PROCESS.md](RELEASE-PROCESS.md); do not copy the current mainline tag-push prerelease trigger into this candidate. Revalidate host/SQLite state and exact branch heads before resuming. This note does not authorize publication.


**Published source authority:** [v0.32.0](https://github.com/samjuniors/Orbit-Core/releases/tag/v0.32.0) is the latest public **prerelease** (2026-11-17); [v0.30.0](https://github.com/samjuniors/Orbit-Core/releases/tag/v0.30.0) remains the latest stable-channel release. The source `main` and the separately installed Windows release remain v0.32.0. This development branch retains `VERSION=0.32.0` / `NEXT_VERSION=0.33.0` until a separately approved release cut. It is not a published v0.33 installer.

**Current single integration entry point:** [draft PR #133](https://github.com/samjuniors/Orbit-Core/pull/133), incorporating the two still-open independently reviewed draft lines: [visual policy PR #131](https://github.com/samjuniors/Orbit-Core/pull/131) and [Autopilot/security/handoff PR #132](https://github.com/samjuniors/Orbit-Core/pull/132). The shared skill-instruction conflict was reconciled without removing either domain. No second model runner, required LLM/API key, external Agents SDK, new SQLite event store, or new permanent specialist.

**Implemented but unreleased source:** bounded visual component/source inventory, explicit design token contract and source-only UI coverage hints; project-scoped approved style preferences; preview+confirmed replay-resistant local Autopilot resume with caller-reported approval limitations; typed specialist return-to-lead/host handoff contracts; project-root/mission-scoped redacted local trace integrity hints. The original MCP inventory stays at 57. Real host authority, independent UI review and authenticated consent are not established by source heuristics or SHA digests.

**Installer regression fixed in development (Issue #130):** two previously omitted SHA-256 hashes of official immutable v0.31.0 Antigravity `orbit.md` and `orbit-creative-director.md` were verified directly against the published tag, then added only to the next-source installer allowlist with frozen fixture regression tests. Unknown/owner-edited content remains protected. No published v0.32 asset or immutable tag was changed.

**Windows device acceptance checkpoint:** the public v0.32.0 Universal Setup ZIP was downloaded from the official release, validated against its `.sha256`, and installed/updated in the current Windows user profile for Antigravity and Codex after exact 75-target inspection. The published installer hit Issue #130 and was applied with an in-memory allowlist of **only those two hash-verified official stock bytes**, preserving existing backups, runtime, SQLite and unrelated hosts. Re-preview was all SKIP; the permanent launcher reported `0.32.0`, and a real signed-in Codex MCP `orbit_update_status` returned `installed_version=0.32.0` and `UP_TO_DATE`. Antigravity **configuration** points to v0.32; its refreshed live IDE connection is not verified by config alone.

**Integration tests and evidence:** disposable Windows Python 3.12 focused visual 36 run (1 skipped), Autopilot 31/31, team events 33/33, new official-v0.31 installer regression 3/3, previous stock-agent regression 2/2: all passed. Full integration [GitHub CI run #1395](https://github.com/samjuniors/Orbit-Core/actions/runs/44288442720) was in progress when this checkpoint was drafted; the final exact-head CI after documentation updates must be checked separately. Previous isolated draft CI for PRs #131/#132 passed 5/5 each. Keep verification statuses exact.

**Blocking gates before main merge, release, or installation of v0.33:** combined exact-head Windows/Linux CI, release packaging/version metadata/rollback; independently attributable native Codex/Antigravity handoff+receipt/host denial+resume; real host visual screen/state QA and owner visual acceptance. Codex CLI source inspection under the host's filesystem policy remained BLOCKED, not bypassed; a reported child specialist result without trusted session receipt is not independently authenticated. Founder approval is required for merge, publication and user-machine installation of any future v0.33 release.

**Continuity:** prior sections below are historical development decisions; this section supersedes their "current version" claims without discarding their implementation and testing history.

---

# Orbit Core — v0.32 draft development checkpoint (2026-11-08; NOT RELEASED)

**Product direction:** Founder-delegated, roadmap-scoped autonomy, but **no unbounded unattended agent**. The [proposed Autopilot Phase 1](AUTOPILOT-PHASE1.md) is implemented only on `feat/v032-autopilot-charter-phase1-20261107`; there is no published update and no installed host execution. `VERSION=0.31.0` remains the previous publication metadata; `NEXT_VERSION=0.32.0` is an unapproved prospective release cutline.

**Phase 1 source scope:** new project-isolated SQLite Mission Charter with exact existing task specs, allowed write paths, feature branch, accepted decision types, 30-day-maximum expiry, bounded concurrency and attempt budget; charter-preview SHA-256, explicit caller-reported owner approval, revisioned pause/resume/stop and event log; read-only DAG next-task and founder-only decision gates. Reuses existing task ledger/swarm preflight and never invokes a native worker or grants host permissions. Caller approval/session/tool evidence is unverified until independently observed in the actual IDE. Normal `orbit_task_reserve` remains a distinct host-authorized workflow; the Phase 1 charter is advisory, not an executor security sandbox.

**Before considering merge:** finish unit regression and exact-head CI, inspect portable installer module inventory and stock upgrade behavior; test charter preview, activation, stop, expiry, stale source/symlink, native host tool unavailable, cross-project isolation and full test pack on Windows and Linux. Host-native Browser/Computer Use changes from the separate [PR #104](https://github.com/samjuniors/Orbit-Core/pull/104) have now been conflict-checked and ported into [stacked draft PR #123](https://github.com/samjuniors/Orbit-Core/pull/123). This is unmerged development; independently verified Codex/Antigravity UI/browser sessions and permission denial remain outstanding. No tag, automatic scheduler, cross-PC sync, user-profile changes, protected branch merge, deployment or published release is authorized by this feature branch.

**Phase 2 status (SOURCE PROTOTYPE, NOT FINISHED OR HOST-ACCEPTED):** The stacked draft [Autopilot Phase 2 PR #108](https://github.com/samjuniors/Orbit-Core/pull/108) provides an opt-in, local single-task Codex CLI runner that uses a temporary, remote-free Git clone, 600-second cap, reviewed source path checks and an explicit terminal operator confirmation. Subsequent reviewed developer changes in [PR #117](https://github.com/samjuniors/Orbit-Core/pull/117) and [PR #120](https://github.com/samjuniors/Orbit-Core/pull/120) enforce commit/remote/unsafe-link/ignored-file output guards; [PR #119](https://github.com/samjuniors/Orbit-Core/pull/119) adds a separate UTC-day local-start-count budget. This is **not** an unattended roadmap loop: real Codex/Antigravity host permission acceptance, actual native team actions, independent QA, OS orphan-worker cleanup, resilient supervisor and meaningful token/cost limits remain **NOT IMPLEMENTED or NOT VERIFIED** as applicable. See [the Phase 2 developer contract](AUTOPILOT-PHASE2.md). **Phase 3 (UNIMPLEMENTED):** founder-away notifications and opt-in remote execution, which need separate explicit privacy/cost authorization. Owner retains final authority.

---

# Orbit Core — current release and next acceptance gates (2026-11-06)

**Published release authority:** [v0.31.0 prerelease](https://github.com/samjuniors/Orbit-Core/releases/tag/v0.31.0), tagged from the verified main commit `524b5aace4889494ee8b852bb4d1aab18b72d0cc`. The release workflow and Linux/Windows CI passed, and all four archive/checksum pairs were verified. The released 52-tool MCP runtime was installed on the authorized Windows PC for Antigravity and Codex; both host configurations point at v0.31.0. This proves packaging and installation, **not signed-in IDE worker execution or production-readiness**.

**Implemented in v0.31.0:** adaptive new/existing-project workflows, task ledger and checkpoint recovery, release-aware CLI, owner-selected coordinator preference, read-only plugin collision warnings, project-quality baseline, resource-first specialist recommendations, project-local reviewed practices and safeguarded improvement/agent candidate drafts. These use the coding host's models, native tools and user-granted permissions.

**Remaining acceptance, in priority order:**

1. Real **Codex and Antigravity** native MCP discovery after host restart, project scan and actual tool result (not a configuration readback); real specialist session IDs, handoff, cancellation and resume in disposable projects.
2. A genuinely denied **host permission prompt before session creation** and a separate positive/negative check of the already implemented invocation-state guard from [Issue #72](https://github.com/samjuniors/Orbit-Core/issues/72).
3. Real host GUI/installer keyboard and DPI smoke and **disposable-profile** upgrade/uninstall/rollback; the source-level transactional clean/recovery logic for [Issue #85](https://github.com/samjuniors/Orbit-Core/issues/85) has regression coverage but must not destructively test the owner's installed profile.
4. Representative independent QA/security/learning demonstrations across relevant project types. Open design/implementation issues [#90](https://github.com/samjuniors/Orbit-Core/issues/90), [#91](https://github.com/samjuniors/Orbit-Core/issues/91) and [#92](https://github.com/samjuniors/Orbit-Core/issues/92) should be reconciled against implemented v0.31 source; do not infer live native or independent security acceptance from the 52-tool inventory.

**Latest direct host probe:** a read-only Codex CLI run in a disposable TEMP project reached an stdin-waiting state without yielding an MCP response. The connected PC stopped returning terminal results; host acceptance from this probe is **BLOCKED / NOT VERIFIED**, not a test PASS/FAIL for the Orbit MCP. Restore remote session observability before retrying.

The dated historical snapshots that follow record previous releases and planning cutlines. They are **superseded by this current section** where they refer to v0.27/v0.28 as current.

---

# Orbit Core — current published release and development queue (2026-11-03)

**Latest verified published prerelease:** [v0.28.0](https://github.com/samjuniors/Orbit-Core/releases/tag/v0.28.0), published **2026-11-03**, from reviewed merge commit `07067f10cb5a345be0959f1a2f9a2410eb3b0f48`. Its immutable annotated tag, successful [official publication workflow #41581180695](https://github.com/samjuniors/Orbit-Core/actions/runs/41581180695), eight public release assets and all four package/sidecar SHA-256 pairs were independently verified. [Main CI #41580966442](https://github.com/samjuniors/Orbit-Core/actions/runs/41580966442) passed all five Linux/Windows jobs. Prior [v0.27.1](https://github.com/samjuniors/Orbit-Core/releases/tag/v0.27.1) and earlier releases remain unchanged.

**v0.28 delivered:** The read-only `orbit_software_delivery_preview` adds adaptive, project-aware specialist planning to the existing local-first Orbit runtime (**47 MCP tools**). The connected coding host—not Orbit itself—still invokes approved native subagents. Real second-PC Antigravity TODO acceptance included native backend/frontend task reviews, 37/37 backend security/HTTP tests, 9/9 source-bound Playwright Edge browser actions, strict local origin controls, and reliable MCP restart/checkpoint recovery. The integration guard returned `READY_FOR_INDEPENDENT_REVIEW` before owner-authorized prerelease publication. See [final engineering acceptance](RELEASE-ACCEPTANCE-v0.28.0.md) and [completed Issue #74](https://github.com/samjuniors/Orbit-Core/issues/74).

**Published versus production-ready:** v0.28 is a **0.x prerelease**, not production certification. Real host permission-denial checks, complete Codex end-to-end delivery, installed-user migration/rollback and publisher signing remain limited or unverified, as documented in public release notes. Official release checksums prove file integrity rather than publisher identity. Always consult [GitHub Releases](https://github.com/samjuniors/Orbit-Core/releases) for the current publication authority.

**Next release queue (not yet approved/published):** v0.29 installed-skill discovery research/development on [draft PR #70](https://github.com/samjuniors/Orbit-Core/pull/70), then v0.30 native coordination [draft PR #71](https://github.com/samjuniors/Orbit-Core/pull/71) and the corrective [draft PR #73](https://github.com/samjuniors/Orbit-Core/pull/73) for [Issue #72](https://github.com/samjuniors/Orbit-Core/issues/72). Their inherited version metadata, source upgrades, independent tests and release authorization must be reconciled **separately and in order**. Real-host testing this cycle prioritizes Antigravity and Codex; do not claim Claude Code host acceptance without execution evidence.

Older historical progress snapshots below are retained and superseded
by this current summary where they contradict a verified release/branch.

---

# Orbit Core — current release and roadmap status

**Current public prerelease:** [v0.27.0](https://github.com/samjuniors/Orbit-Core/releases/tag/v0.27.0)
(2026-10-31); `main` is source authority. The `v0.27.1` patch is a
**separate unpublished candidate**, scoped to repository rename URLs and
update/download continuity. `NEXT_VERSION=0.28.0` remains future
development planning and does not authorize a release.

**Open release-quality issues:** native permission-dialog denial,
live-worker cancellation/restart, independent publisher provenance,
tested user migration/rollback and second-host acceptance. See the
[Swarm acceptance evidence](SWARM-ENGINEERING-ACCEPTANCE.md).

The older v0.27.0 development-lane notes below are **historical**
and were superseded by the published release. Do not restart
those completed milestones.

---

# Orbit Core roadmap — M1/M2 owner-accepted; M3 engineering in progress (2026-10-29)

The focus is **a trustworthy local orchestrator inside existing coding IDEs**, not duplicating an entire cloud app-building platform. This is a prioritized engineering backlog, not an automated promise of completed features.

## v0.27.0 — isolated next-feature development lane (PROVISIONAL)

**Branch:** `dev/v0.27.0`, forked from `main` at `7344a12c2056b586974e654733e1b3a78685827d` on 2026-10-30. This is a **development integration branch**, not a release candidate and not a published version. `NEXT_VERSION=0.27.0` on **this branch only** is a planning label because the planned work adds capabilities; `VERSION` remains `0.26.0` until an explicitly reviewed release cutline. The public release remains `v0.25.1`.

**Project Pulse (MERGED to dev, release acceptance pending):** [PR #49](https://github.com/samjuniors/Orbit-Core/pull/49) now provides optional `orbit_project_resume(compact=true,pulse=true)` and bounded local task counts with unverified next-action hints. No model/agent execution, external data sync or host liveness attestation. Real host UX and model-context benchmarks still required. Integrated along with Swarm in `dev/v0.27.0`; not in `main` or a published release.

**Agent Swarm Phase 3 — native-host batch handoff review SOURCE IMPLEMENTED, real hosts pending:** `orbit_swarm_host_preflight` checks one or two existing reserved task revisions as an all-or-nothing group before native delegation. It reuses `orbit_task_handoff`, checks exact host and permission preconditions, and returns zero invocation packets if any task is stale, scope-conflicting, already running, denied, or blocked by unrelated active work. Recovery uses existing revision-guarded `orbit_task_release` for unstarted denied/failed tasks and `orbit_task_report` only after a genuinely observed terminal host session. No actual host agent is invoked or terminated by the MCP. See [swarm engineering acceptance](SWARM-ENGINEERING-ACCEPTANCE.md). Real Antigravity/Codex/Claude permission/denial tests, real native-session recovery and independently executed integration QA remain open; the source-level freshness and readiness guards are implemented in v0.27 development.

**Agent Swarm Phase 2 — draft DAG preflight MERGED to dev, live acceptance OPEN:** `orbit_swarm_draft_preview` accepts a user/host-proposed task graph and validates all identities, roles, goal text, dependencies, path scopes, cycle/size limits and existing ledger conflicts before exposing deterministic review waves. Max 12 task drafts and 2 safe tasks per wave. It does **not** interpret natural language autonomously, register tasks, approve work, invoke native subagents or attest tests. See [Swarm engineering acceptance](SWARM-ENGINEERING-ACCEPTANCE.md). Host-reviewed registrations and read-only QA readiness are in development source; actual native delegation, cancellation, test execution and host acceptance remain open. The reviewed phase sources #50–53 are now integrated in dependency order to this development lane; do not merge the entire version lane to main before the v0.26 release decision.

**Agent Swarm mission — Phase 1 SOURCE MERGED to dev, host acceptance OPEN:** [Engineering checklist](SWARM-ENGINEERING-ACCEPTANCE.md). The new read-only `orbit_swarm_preview` tool (43rd candidate MCP tool) groups existing registered tasks by dependency readiness and non-overlapping write scopes. It checks missing dependencies, cycles, protected paths, existing reservations and a fixed maximum of two candidates. A candidate is **not** a launched agent or an approved task. `orbit_task_reserve` and host-native handoff still require actual permission and fresh revisions. The implementation is an original Orbit coordinator; the [Claude Swarm external reference](https://github.com/affaan-m/claude-swarm) is research only, without imported source or Claude SDK. **Future work:** real-host parallel execution, denial/cancellation/rollback, independent integration QA, context benchmarks and observable swarm progress. Draft validation and host preflight are already implemented in the integrated development source. No main merge or v0.27 release is authorized. The integrated development commit `7130eb381ccdbc3d1792b55b2889e139385c9dbf` includes [PR #57](https://github.com/samjuniors/Orbit-Core/pull/57) Windows alias/independent OS-process SQLite checks and [PR #58](https://github.com/samjuniors/Orbit-Core/pull/58) symlink containment and post-reservation handoff safety. Exact PR-head matrices passed [#57 CI](https://github.com/samjuniors/Orbit-Core/actions/runs/41079246959) and [#58 CI](https://github.com/samjuniors/Orbit-Core/actions/runs/41082050055), each 5/5 Ubuntu/Windows; the matching integrated development [post-merge CI](https://github.com/samjuniors/Orbit-Core/actions/runs/41082365287) passed 5/5 on Ubuntu Python 3.10–3.13 and Windows Python 3.12. Actual host agent sessions, host approvals, cancellation, independently executed integration QA and cross-PC recovery remain NOT VERIFIED.

**2026-10-30 source-development cutline (NOT A RELEASE):** [PR #60](https://github.com/samjuniors/Orbit-Core/pull/60) added transitive failed/rework dependency decisions and manual serial host-review fallback. [PR #61](https://github.com/samjuniors/Orbit-Core/pull/61) added read-only, source-fingerprint-bound task/QA integration readiness, with the installer, packaged MCP and host handoff guidance updated together. Both were merged into `dev/v0.27.0`; latest source merge `0d231b3508cf7c69bef85412a8efb2f02c714382`. [Exact #61 PR-head CI 5/5 PASS](https://github.com/samjuniors/Orbit-Core/actions/runs/41085894528); final [post-merge dev CI](https://github.com/samjuniors/Orbit-Core/actions/runs/41086243865) is a separate gate. The development source exposes **46 MCP tools**. This establishes implementation of the planned code-level readiness guards, **not** authenticated host sessions, genuine independent QA execution, installed-user migration, performance gains, security certification or permission to merge to `main`. Remaining live acceptance and release hold are tracked in the existing [Swarm engineering checklist](SWARM-ENGINEERING-ACCEPTANCE.md) and [Notion version tracker](https://app.notion.com/p/4074f681d48881a7a407c3bdc2054409). No new orchestrator backend, LLM runner or automatic worker was introduced.

**Working rules:** New independent v0.27 features use `feat/v027-<scope>` branches based on `dev/v0.27.0`, undergo review and CI, and merge into **this version development branch** after explicit approval. Do not merge the entire lane to `main` while v0.26.0 is frozen or unapproved. Once the feature scope is agreed and prior-version release rules are reconciled, create `release/v0.27.0-candidate` from an exact reviewed commit and perform release-specific tests. No feature or metadata change in this lane authorizes v0.26.0 publication, bypasses its approval gates, or retags an existing release.


## Orbit-native research and intelligence roadmap — approved direction (2026-10-27)

**Product principle:** build an original, lightweight Orbit experience, not an ECC fork or clone. Research links, annotations and retrieval records belong in **authorized local project-scoped SQLite outside the Git repository**. Owner documentation remains authoritative. External references are untrusted inputs, never auto-executed skills or agent instructions. This roadmap preserves Issue #13 product-experience commitments and Issue #9 release/security gates.

### M1 — P0: Orbit Evidence Lens (core scope OWNER-REPORTED PASS; source and CI verified)
- Save an individual reviewed research **source pointer** (URL, topic tags, short annotation, original status) with an explicit write preview and revision-guarded update. Use project folder + stable project key as namespace. Never seed global memory by default or push research links to Git.
- Recover only sources relevant to an objective within a predictable character budget; return provenance, limits, unverified-source warning and explicit live verification guidance. No network request or third-party code execution from source content.
- Support project- and folder-level isolation, duplicate identity updates, malicious URLs and stale-revision tests; retain existing local SQLite and legacy memories. A trusted local IDE user manually imports the previously prepared 9-link research packet after connecting, not a Git checkout or ChatGPT cloud session.
- **Gate / acceptance update (2026-10-29):** PR #16 merged and the source/bundle regression matrix passed. The owner reported Antigravity research-pointer save/readback and checkpoint recovery as PASS. Treat M1's core functionality as **OWNER-ACCEPTED**, not independently attested host consent or proof of automatically synchronized Notion references. Evidence: [v0.25.1 release host reports](https://github.com/samjuniors/Orbit-Core/releases/tag/v0.25.1) and [Evidence Lens tests](../tests/test_evidence_lens.py).

### M2 — P0: Reliable real-host delegation and handoff (core scope OWNER-REPORTED PASS; extended checks open)
- Add a read-only `orbit_task_handoff` adapter contract: checked task/reservation/dependencies, exact supported native host tool names (caller-reported), limited file ownership, optional minimal Evidence Lens links, safe HOLD/serial fallback. The host **must** actually invoke its native tool; a packet is not an agent run. Real host session references and changed-file/test inspection remain prerequisites; the MCP never spawns an agent.
- **Gate / acceptance update (2026-10-29):** [PR #17](https://github.com/samjuniors/Orbit-Core/pull/17) merged with passing automated host-handoff tests. The owner's actual-host reports record **Antigravity PASS** (native delegation, Todo checks, restart/resume) and **Codex PASS** (native delegation, 14 regression checks, `todo-filter-codex` REVIEW_ACCEPTED revision 5, checkpoint/files restored after restart). Those reports are documented in the [v0.25.1 release](https://github.com/samjuniors/Orbit-Core/releases/tag/v0.25.1); the MCP cannot independently attest host session/consent. Mark **M2 core two-host acceptance OWNER-ACCEPTED**, without claiming every new-project/existing-project or denial/fallback scenario was independently verified. Any untested scenario remains a targeted M3 follow-up, not an assumed PASS.

### M3 — P1: Independent QA, permissions and scoped recovery (IMPLEMENTATION PARTLY MERGED; LIVE ACCEPTANCE DEFERRED)
- **Objective:** Make verification evidence independently checkable where host capabilities permit, ensure permission/denial behavior is accurately represented, and recover from interrupted or cross-host work without fabricating PASS.
- **M3.1 — QA freshness:** Attach QA/test records to source revision, acceptance case, execution environment and preview generation; invalidate stale PASS after code changes. Include regression tests for stale evidence.
- **M3.2 — Host permissions:** Verify real host consent/denial paths; do not treat `confirm_write`, reported tool names or supplied session IDs as authenticated consent. Retain HOLD/serial fallback when native delegation cannot be attested.
- **M3.3 — Scoped recovery:** Exercise interrupted, cancelled, failed and rework task paths with revision checks, safe file ownership, and rollback/backup review on Windows and Linux. Do not alter older accepted task history.
- **M3.4 — Portability limitations:** [PR #22](https://github.com/samjuniors/Orbit-Core/pull/22) merged portable task/research export/import and checkpoint-only detection; **live cross-PC transfer remains NOT VERIFIED**. Test on two actual hosts/PCs only with approved, disposable project data; imported approvals and sessions remain untrusted historical records. Build/intake and legacy memory are not included.
- **Acceptance gate:** real revised-code QA (including stale-PASS rejection), host denied-permission evidence, interrupted/rework recovery, independently inspected Git diffs/tests, and an explicitly recorded cross-PC test result (PASS/FAIL/DEFERRED). Separate optional platform/GUI, provenance/signing and Issue #9 security gates are not silently closed.
- **Engineering progress:** [PR #25](https://github.com/samjuniors/Orbit-Core/pull/25) source/preview-bound QA, [PR #26](https://github.com/samjuniors/Orbit-Core/pull/26) host-first browser selection, [PR #27](https://github.com/samjuniors/Orbit-Core/pull/27) denial bookkeeping, [PR #29](https://github.com/samjuniors/Orbit-Core/pull/29) native-agent session reconciliation and [PR #32](https://github.com/samjuniors/Orbit-Core/pull/32) persistent retry budgets have merged to development `main`. Browser QA origin isolation was integrated and merged through [PR #33](https://github.com/samjuniors/Orbit-Core/pull/33), superseding the conflicting standalone #30. See [M3 engineering acceptance checklist](M3-ENGINEERING-ACCEPTANCE.md) for case/evidence requirements. Do not confuse merging with live IDE acceptance, verified permissions, two-PC continuity or production security; these remain deferred or open.

### M4 — P1: Adaptive capability surfaces and reusable context
- Reuse native host features, owned code, on-demand skills or a small MCP surface according to task—not a universal dependency pile. Extend the M1 compact pack to accepted decisions and checkpoint context only after verifying project-root binding and provenance.
- **Gate:** compare tool-turns, context bytes, recovery accuracy and install friction on Orbit's real product benchmarks.
- **M4.2 v0.26.0 source follow-up:** Existing `orbit_capability_select` now recommends focused compact resume, multi-stage full review, or high-risk permission/review gates based on the objective and caller-reported host tool names. No subagent executes from a selector, no model is switched, and actual host permissions remain external. Synthetic JSON-byte savings tests are useful but do not establish real model-token/credit savings; benchmark signed-in IDE use later.

### M5 — P2: Evidence-backed learning (opt-in)
- Suggest reusable project-scoped practices only after repeated reviewer-accepted outcomes and human review; never silently create/modify global skills, run continuous watchers, store full chats, or promote untrusted research prose to trusted instructions.
- **Owner-approved development integration (v0.26.0 source still unpublished):** two optional MCP tools expose repeated-task-pattern suggestions and explicitly reviewed SQLite practice decisions, with revisioned approve/reject/archive/supersede history. Evidence is caller-reported and must be independently inspected in the host. No background learning, automatic skill generation, cross-project knowledge transfer, model execution or token-savings claim.
- **Gate:** [M5 engineering acceptance](M5-ENGINEERING-ACCEPTANCE.md) — deterministic isolation/preview/revision/freshness tests and exact-head Linux/Windows CI have passed; real-host UX, independent permission/privacy acceptance, upgrade/rollback and separate owner release approval remain pending. M5 source merge is not permission to publish v0.26.0.

**Research inspiration:** prior user-shared sources ECC, Emergent, Lovable, Scram, Neura, etc. stay **outside Git as source pointers**. Compare behaviors and adapt ideas independently with license/security review; no copying source code or installing external components. The M1 implementation is specific to Orbit's existing SQLite and host-neutral execution model.

## v0.26.0 — Plugin-first distribution and Antigravity native-agent contract (owner-directed, 2026-10-30)

**Status: APPROVED PRODUCT DIRECTION; PACKAGING/INSTALLATION/REAL-HOST ACCEPTANCE NOT IMPLEMENTED/VERIFIED.** This mission is part of the *unpublished* 0.26.0 development target, not another project or authorization to release. Research and rationale are recorded in the existing [Orbit Core Notion research hub](https://app.notion.com/p/4074f681d488816e9fe7f4504982c948), especially the 2026-10-30 Antigravity custom-subagents supplement. Host authority: [Antigravity custom subagents](https://antigravity.google/docs/subagents?tab=cli) and [Antigravity plugins](https://antigravity.google/docs/plugins?tab=cli).

**Goal:** Install Orbit once as the host-supported combination of a selectable lead agent, reusable skill, host-native specialist profiles and locally launched stdio MCP — *no external Orbit cloud server*. Codex and Claude use their respective plugin/agent/skill formats, not Antigravity's YAML verbatim. In agent/skill-only fallback, never invent persistent SQLite checkpoints, practices or 42 MCP tool calls.

**Antigravity binding contract:**
- Existing `source/agents/orbit.md`: exactly one selectable primary `mainAgent: true`, `subagent: false`, `model: inherit`. Twelve specialist `orbit-*.md`: `mainAgent: false`, `subagent: true`. Both flags default to true in this host, so neither may be implicit. Current source profile inspection found 13 expected files with explicit role flags; this is source inspection, not live plugin-origin agent acceptance.
- Delegate *only* through actually available host `invoke_subagent`, using `inherit`, `branch` (isolated Git worktree) or `share` according to scoped file ownership and user permissions. Pass a bounded handoff: child starts with a new conversation context, not the parent's entire context. Orbit MCP itself never spawns agents.
- Treat host child session states `Running`, `Idle` (can be re-awoken) and `Killed` (terminal) distinctly. Obtain host session IDs and actual end state before changing task ledger, reviewing, retrying, or claiming cancellation. Do not exceed a practical concurrency/nesting budget; the host states a maximum nesting depth of 10 but that is not Orbit's recommended operating depth.
- Subagents inherit parent file/terminal/sandbox restrictions; tool requests needing extra consent bubble to the actual host UI. Report denied/unknown consent as HOLD, never bypass with another tool/provider. Use `model: inherit` by default; allow `flash`/`pro` recommendations only when the user's installed host makes them available and the work merits them.
- Host built-in `research` and `self` are special native roles. Built-in `browser` is invoked **only by `/browser`**, not a generic `invoke_subagent` call. Host `/boost` and `/teamwork` are plan-gated native capabilities, not mandatory Orbit dependencies or permissions to execute automatically. Host `/agents`, `/tasks`, `Alt+J` and `Ctrl+K` remain host UI controls, not Orbit MCP tools.
- Exact `tools` allowlists must be validated against the actual installed Antigravity build. Official docs warn an unknown tool string can **hang a subagent**. Review all specialist profiles including `orbit-writer.md` (`write_to_file`) before dispatch; do not assume that spelling is supported everywhere.

**Distribution and migration contract:**
- Antigravity plugin: `plugin.json`, `mcp_config.json` (NOT `mcp.json` in this manifest dialect), `skills/orbit/SKILL.md` and on-demand references, `agents/orbit.md` plus twelve specialist profiles, versioned local runtime. Prefer host-supported `${PLUGIN_ROOT}` for the code and `${PLUGIN_DATA}` for newly provisioned state, with backup-first preservation/mapping of an existing `ORBIT_LOCAL_DB`. No automatic hooks, downloads or cloud setup.
- A disposable plugin prototype validated on installed `agy 1.4.11` with `agy plugin validate --strict`: **1 skill, 13 agents, 1 MCP server; PASS** after removing UTF-8 BOM, using `mcp_config.json`, and shortening the initial skill below the host's observed 24 KB direct-load limit with full content moved into `references/`. **Prototype NOT installed**; no claim of actual plugin-origin connection or migration acceptance.
- Preserve the existing standalone v0.25.1 Orbit registrations, agent/skill customizations and user SQLite data during trial; prevent duplicate MCP tool identities if legacy and plugin distributions coexist. Provide detect/preview, upgrade/repair, disable, uninstall and rollback without deleting owner files. Use one canonical Orbit runtime and host-specific thin packages for Codex, Claude Code and Claude Desktop.
- Package version/source parity, platform interpreter resolution, offline startup, skills load limits, path-variable expansion, permission failures, unchanged user files, stale/revision evidence, stop/resume and no-MCP graceful fallback must have regression and **live-host** acceptance before publishing.

**v0.26.0 acceptance gate:** [ ] strict plugin manifest/skills/agent/allowlist tests; [ ] disposable real App installation and Orbit lead selectable in chat; [ ] authorized `invoke_subagent` with observed session ID, `branch` worktree, correct permission bubbling/deny/cancel/idle/restart; [ ] browser `/browser` routing and no fake BROWSER_QA PASS; [ ] 42 actual local MCP tools + SQLite readback without duplicate old/new registration; [ ] clean upgrade/rollback from v0.25.1 with existing database and customizations; [ ] distinct Codex and Claude plugin QA; [ ] independent security/provenance review and owner publication decision. **Do not equate validator success with real-host or release PASS.**

## P0: release and host acceptance

- Validate Windows Antigravity/Codex/Claude Code setup from **downloaded, signed-in, authorized machines**, including preview/backup of customized files, restart, actual tool discovery and user decision flow.
- Run real Windows Edge/Chrome browser QA and native Android/iOS flows where applicable; optional Playwright tests may be skipped in CI and **must not** be described as live acceptance.
- **v0.25.1 was published as a prerelease on 2026-10-29** with four ZIP/MCPB/checksum assets after passing CI. This is not production security, GUI or independent native-host acceptance. Preserve v0.24.1 assets and verify real device/installer/backup/rollback separately. See [published release](https://github.com/samjuniors/Orbit-Core/releases/tag/v0.25.1) and [release acceptance](RELEASE-ACCEPTANCE-v0.25.1.md).

## P1: reliability and evidence authenticity

- Bind QA results to source revision, acceptance case and preview generation; invalidate stale PASS after edits.
- Persist and supervise preview process trees across MCP restarts; Windows stop must not kill unrelated processes.
- Retry, cancel and reconcile task reservations after failure, with per-attempt history and bounded time/quota budgets.
- Add transactional SQLite compare-and-swap tests for concurrent intake edits; atomically checkpoint files.
- Strengthen stable project identity to avoid cross-folder slug collision in memory keys.
- Configure branch protection, required CI statuses, independent code review and real production-threat model.

## P2: productivity and product experience

- Thin IDE plan/task/progress panel with explicit plan approval, blocked-reason status and native model availability.
- Keep model routing host-supported and cost-aware with real measurements; do not infer credits or force cheaper models for difficult tasks.
- Build a small **tested/versioned** reusable component catalog only after repeated practical demand and license review. Astryx, shadcn, Jetpack Compose, SwiftUI, Context7 and agent-browser are candidates for *different* tasks, not universal defaults.
- Selective retrieval from compact accepted briefs, checkpoints and targeted files; avoid dumping all docs every turn.
- Improve human milestone acceptance and accessibility/performance tests for chosen project types.

## Acceptance and rollback policy

Merges to `main` may contain reviewed release candidates, but must not imply production certification. Release tags are immutable; repair with new SemVer patch, preserve user data and historical runtime folders, and require explicit authorization for installs/deployments. If an installer reports a manual-review conflict, protect the file and provide an actionable diff/backup path, never silently overwrite unknown content.


## Product experience first (current development priority)

Deliver a reliable one-glance resume/decision view and correctly frozen stage progression before investing in deployment infrastructure, service supervision, distributed locks or managed hosting. Evaluate a host-native editable plan/task panel only after the lightweight MCP UX contract has been tested in Antigravity and another coding host. No premature live-production claim based solely on CI.

## Cross-PC continuity correction (2026-10-29)

A moved checkpoint does not imply the other PC's SQLite database moved. Resume
now reports the server-selected database path and exact task/research counts.
A checkpoint with no local records returns `CHECKPOINT_ONLY_LOCAL_CONTEXT_MISSING`:
continue inspecting existing code without onboarding or inventing missing history.
This is a portability limitation, not evidence of same-PC persistence failure.

Use `orbit_project_transfer` with `action: export` on the original PC. It returns a
bounded JSON bundle (100 tasks + 100 research pointers, 90 KB maximum), without
writing files. Review notes/URLs for sensitive content and manually transfer it
outside Git. No other projects, host settings, credentials or legacy global
memories are collected; notes may still contain owner-entered sensitive text.

On the destination, use the same project key, the new absolute project root,
`action: import`, and the bundle string. Review the preview, then explicitly
confirm with its `expected_revision` digest and `confirm_write: true`. Imports
are transactional, refuse existing keys, remap scope, preserve historical task
revisions, and clear approvals/reservations. Active/reported-but-unreviewed work
becomes BLOCKED. Sessions and accepted results remain unverified historical
claims, never proof of execution on this host. Existing checkpoint files are not
overwritten; transfer the project folder including `.orbit/STATE.md` separately.
Build/intake state and legacy memories are not transferred in this bounded version.
Without the original PC/export, only the available checkpoint can be recovered.

The published v0.25.1 and current development tool inventory are **40** tools.
The older 39-tool acceptance prompt predates the portable-transfer feature.
The owner reported Antigravity and Codex same-PC native delegation/restart PASS;
**live cross-PC transfer and native delegation on the destination are NOT VERIFIED**.
Neither published prerelease nor these host reports constitute production certification.


## v0.26.0 source candidate (2026-10-29)

The M3 engineering improvements and M4.1 optional compact project resume are merged into development source. `release/v0.26.0-candidate` is preparing a compatible **minor** candidate because the accumulated work adds user-facing capabilities, not just fixes. Its `VERSION=0.26.0` and `NEXT_VERSION=0.26.1` are **source metadata** until a separately authorized release. CI builds unpublished test ZIP/MCPB artifacts and checks bundle parity, SQLite upgrade behavior and Linux/Windows regressions. Do not mark the live native-host, installer, browser or Issue #9 security gates PASS based on this work; publication is separately approval-gated.

## 2026-12-02 — Windows source-key handle-sharing gate

The current verified base is #207 at `26cf7ef1990e15f927f7849740601fd31468c43d`, whose exact-head push CI [#46935343851](https://github.com/samjuniors/Orbit-Core/actions/runs/46935343851) passed 7/7. Draft #208 replays DPAPI CurrentUser key storage onto that base and closes the static `FILE_SHARE_WRITE` gap by refusing write/delete sharing for key-file opens and the pinned local-NTFS parent chain. Added Windows tests cover pre-existing and subsequent file/parent writer handles. This is a new candidate, not accepted security proof: exact-head CI, independent review, fresh-profile/second-user and real host acceptance remain required. Historical #204 is not current-head evidence. v0.34.0 remains HOLD.


## 2026-12-03 ? PR #208 Windows DPAPI publication gate

Windows full suite: 1,002 PASS / 74 platform skips; targeted key suite 25/25; source audit 12 PASS / 3 skips; Claude plugin parity 5/5. Desktop MCPB strict source parity and local release ZIP/checksum builds PASS. Committed/pushed as `27357a0b0d0ee65358e06f5193109af2ac671851`; exact-head CI #47060836710 is queued. Independent security/host acceptance is pending. Fresh Windows profiles cannot downgrade to pre-DPAPI releases without changing snapshot-key continuity; explicit release acceptance is required. v0.34.0 remains HOLD.


## 2026-12-04 22:20 IST — current v0.34.0 gate update

- Draft #209 current head 76842254edf415307be26d78846a9f0a7b50b899; exact-head CI [#47294271781](https://github.com/samjuniors/Orbit-Core/actions/runs/47294271781) passed 7/7 (Ubuntu Python 3.10–3.13, Windows Python 3.12, MCP stress Python 3.10/3.13). Windows: 1,022 tests, 44 skips; 12 published-version upgrade rehearsals and extracted ZIP/stdio smoke passed. This is automated CI evidence, not independent security approval.
- Phase 2 includes Windows Setup interpreter discovery/Store alias rejection, DPAPI legacy continuity and fail-closed tests, WAL concurrency, mission mutex adversarial/recovery tests, and 50/50 local Windows MCP teardown stress as recorded by the worktree handoff. Host results recorded: Claude Code CLI PASS; Antigravity CLI PARTIAL / IDE GUI NOT VERIFIED; Codex CLI BLOCKED by 401 missing auth. Cross-user/second-profile DPAPI and mutex multi-session/UAC checks remain NOT RUN.
- Open release risks: fresh DPAPI-only profile downgrade/re-upgrade loses source-snapshot digest continuity and needs owner acceptance; static Codex/Antigravity plugin manifests still use bare command=python and can encounter Windows Store alias on fresh profiles; #188 original native crash cause remains uncaptured; independent review of #209 and #191 not recorded; main branch remains unprotected.
- Current official host docs confirm Codex MCP configuration is shared across Codex CLI/Desktop/IDE and stored in config.toml; Antigravity CLI/IDE uses MCP JSON config and serverUrl for remote transport; Anthropic API MCP connector is HTTP-only and cannot directly launch local stdio. Keep host adapters distinct and acceptance surface-specific. Sources: [Codex MCP](https://learn.chatgpt.com/docs/extend/mcp?surface=cli), [Antigravity MCP](https://antigravity.google/docs/mcp?app=antigravity), [Anthropic MCP connector](https://docs.anthropic.com/en/docs/agents-and-tools/mcp-connector).
- Disposition: v0.34.0 HOLD. No release until independent review, cross-user/profile acceptance, fresh-profile downgrade decision, IDE GUI/Codex authenticated acceptance, #188 disposition, and branch governance gates are resolved.


## 2026-12-05 - Current v0.34.0 release gate (supersedes earlier handoff snapshots)

**Canonical repository:** `samjuniors/Orbit-Core`
**Active branch:** `fix/v034-183-security-review-containment`
**Stack:** PR #209 (draft) targets integrated candidate PR #191 (draft).
**Current branch head:** `370f8b95c58e54fc1c307db7b9d8096a2828ac33` (`docs(release): record Windows containment CI pass`).
**Release disposition: HOLD.** No merge, tag, publication, install or deployment is authorized by this status.

### Implemented and verified

- PR #209 Phase 3 commit `5c2b2a485dea16167f5e48d041468e2d710436fc` pins Windows source-key/database admission to the already-pinned parent directory handle; key reads deny write sharing and request `READ_CONTROL`, while SQLite/WAL-compatible database sharing is retained.
- PR #209 Phase 4 commit `64bce1e6a975d24bc2858d654f5064f4731d2357` removes the pathname `CreateDirectoryW` fallback from `orbit_windows_fs.ensure_directories`; descendant directories are created with strict `NtCreateFile` relative to held parent handles. Regressions prove the path-based helper is not called.
- Claude Code runtime mirror synchronized; desktop MCPB rebuilt. Native Windows Python 3.13 full suite: **1,023 tests, 74 skipped, 0 failures**. Focused Windows filesystem/source-key/audit/walk-budget tests: **84 tests, 3 skipped, 0 failures**. Plugin parity + Windows filesystem: **41/41 PASS**.
- Strict desktop bundle parity, release readiness, release build verification, disposable Universal ZIP install/MCP stdio smoke (59 tools), and Antigravity CLI 1.5.24 strict ZIP validation all PASS. Antigravity validator reports zero errors/warnings and one informational note: no logo is supplied, so the host uses a generic icon.
- Local unpublished candidate hashes: MCPB `2C3C836EBFC5C1BA9757ABCC8E8DC55883B6CD428BBB596C6E6A39FB186DE141`; Universal ZIP `48ba5dbe88bbab957839ad49b0189a5ade73fe8e073ed43130567b1ee53932e4`; Antigravity ZIP `3815b3c2f211eaebbe4b6ccfc64846f4cefa72e4607dfc2153ca83af69b3d0c6`; Plugin Suite ZIP `497630d6e7a85f59cb7e7f75ce64e010b9a5f276e1de76c60081f9c5ab0f6e80`. Previous local candidate archives/checksums retained under `dist/previous-20261205-phase4-prebuild/`.
- PR #191 inline review threads: **19/19 resolved** with implementation/test/CI evidence. This does not close issue-level security gates.
- Exact-head CI for code commit `64bce1e6a975d24bc2858d654f5064f4731d2357`: [#47509441089](https://github.com/samjuniors/Orbit-Core/actions/runs/47509441089) **7/7 PASS** (Ubuntu Python 3.10-3.13, Windows Python 3.12, MCP stress Python 3.10/3.13). Exact-head CI for current docs commit `370f8b95c58e54fc1c307db7b9d8096a2828ac33`: [#47510225283](https://github.com/samjuniors/Orbit-Core/actions/runs/47510225283) **7/7 PASS**.

### Open security and acceptance gates (all remain OPEN)

- **#183 - filesystem containment:** independent security review and adversarial acceptance remain outstanding. Windows source audit requires fixed local NTFS and fails closed on unsupported volumes; ReFS/SMB are unsupported. Owner must explicitly accept the POSIX same-UID rename threat boundary or require a stronger isolation model.
- **#184 - source snapshot key privacy/continuity:** independent review and second-Windows-user/DPAPI recovery acceptance remain outstanding. Fresh DPAPI-only profiles cannot safely downgrade to pre-DPAPI builds without a continuity hazard. **Proposed, not approved:** treat downgrade to pre-DPAPI releases as unsupported and retain fail-closed behavior rather than adding a plaintext compatibility key. Owner decision required.
- **#188 - MCP subprocess crash:** 200/200 CI stress iterations on Python 3.10 and 200/200 on Python 3.13 pass, but the original native crash backtrace/core dump was never captured. Keep issue open; regression evidence is not proof of original root cause.
- **#189 - mission locking:** Global mutex naming and fail-closed DACL/object-type checks pass; cross-user squatting DoS review, UAC split-token and multi-session acceptance remain unverified.
- **Host acceptance:** Antigravity CLI strict ZIP validation PASS; Antigravity IDE GUI NOT VERIFIED. Authenticated Codex CLI acceptance NOT VERIFIED in the connected Windows shell (`codex` command unavailable; sandbox service process observed). Earlier Claude Code CLI acceptance is recorded as PASS, but current shell does not expose the `claude` command. Do not equate package validation with live IDE acceptance.
- Independent security review, owner risk acceptance, and branch-governance review remain outstanding. No issues #183/#184/#188/#189 have been closed.

### Next actions

1. Obtain independent security review of the integrated PR #191/#209 code and record its scope/findings.
2. Obtain owner decision on fresh DPAPI-only downgrade policy; then complete second-user DPAPI recovery acceptance.
3. Complete cross-user/session/UAC mission-lock acceptance and document the supported user/session contract.
4. Record an explicit #188 disposition: root cause evidence if recoverable, otherwise owner-approved mitigated-but-unresolved risk with monitoring.
5. Complete Antigravity IDE GUI and authenticated Codex host acceptance; verify Claude Code plugin-origin behavior on the target host.
6. Recheck branch protection/required CI policy and final release gates. Keep PRs draft and v0.34.0 on HOLD until all gates and owner sign-off are complete.

## 2026-12-05 — Owner decision (#184) and Phase 5 (#189) checkpoint

- Owner approved the fresh DPAPI-only downgrade policy: downgrade to pre-DPAPI builds is unsupported after a fresh profile creates a DPAPI-only key; keep fail-closed behavior and do not add plaintext compatibility fallback. Provide backup/restore guidance. Existing legacy-key profiles retain their existing compatibility behavior. This is a product policy decision, not second-user recovery or independent security-review evidence.
- Local Phase 5 mission-lock hardening replaces `CreateMutexW`/`MUTEX_ALL_ACCESS` with `CreateMutexExW` requesting only `SYNCHRONIZE`, preserving the exact global mutex name and legacy contention protocol. Windows Python 3.13 focused mission-lock tests: 7/7 PASS; `git diff --check` PASS. Full suite and exact-head CI pending.
- PR #209 branch `fix/v034-183-security-review-containment` base `933c8b58bac9cb0faa0c1e065e3077ecff0396fc`; changes are local/uncommitted. Issues #183/#184/#188/#189 remain OPEN; PR #209/#191 remain DRAFT; v0.34.0 remains HOLD.
## 2026-12-05 — Phase 5 Windows mutex hardening verified locally

- `CreateMutexW` requested `MUTEX_ALL_ACCESS` for existing named objects. The mission lock now uses `CreateMutexExW` with `MUTEX_SYNCHRONIZE` only, preserving the exact global name, contention semantics and legacy interop. Microsoft API references are recorded in the release-acceptance document.
- Windows Python 3.13 focused mutex tests **7/7 PASS**; full suite **1,023 tests / 74 skipped / 0 failures**. Strict bundle parity, release readiness, release build verification and disposable install/MCP stdio smoke (59 tools) PASS. Universal ZIP SHA-256 `54e9ad60cf368a319f63a83b265f596612167482698fa75691d6ead5d293d151`.
- Owner approved #184 fresh DPAPI-only downgrade policy: pre-DPAPI downgrade unsupported; retain fail-closed behavior, no plaintext fallback, provide backup/restore guidance. Second-user DPAPI/recovery acceptance remains open.
- Local changes not yet committed/pushed at this checkpoint. Exact-head CI pending. PR #209/#191 remain DRAFT; issues #183/#184/#188/#189 remain OPEN; v0.34.0 remains HOLD.