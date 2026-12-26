# Orbit Core — cross-agent continuity and handoff

> This file is read at the start of every agent session, so it holds only the newest dated snapshot and the handoff contract. Older dated snapshots, including the 2026-11-21 checkpoint that was section 2, moved unchanged to [AGENT-HANDOFF-HISTORY.md](AGENT-HANDOFF-HISTORY.md). Open that file only when a task needs a specific past entry. A dated snapshot can be stale: verify live GitHub state before acting.

## Current snapshot

### 2026-12-24 22:20 IST — live nightly reconciliation (v0.35.1 candidate merged; publication gated)

- Canonical repository: [samjuniors/Orbit-Core](https://github.com/samjuniors/Orbit-Core), public, repository id `1433883357`, default branch `main`, protected. Live main HEAD: `63a99f7c8d367d76eaa73dc8745e6ee3388f815a`, merge commit for PR #244 (v0.35.1 candidate). Main CI [#51002441194](https://github.com/samjuniors/Orbit-Core/actions/runs/51002441194) completed SUCCESS. Candidate CI [#51000971459](https://github.com/samjuniors/Orbit-Core/actions/runs/51000971459) completed SUCCESS 7/7. Candidate source/evidence commit `163ee7c` is distinct from merge commit `63a99f7`; attribute local/Windows/packaging evidence only to the candidate commit documented in the acceptance table.
- Live releases: [v0.35.0](https://github.com/samjuniors/Orbit-Core/releases/tag/v0.35.0) remains latest prerelease (2026-12-12); [v0.34.0](https://github.com/samjuniors/Orbit-Core/releases/tag/v0.34.0) remains latest stable. No v0.35.1 tag or release exists. `VERSION=0.35.1` is now on main, but `docs/RELEASE-ACCEPTANCE-v0.35.1.md` explicitly records publication authorization NOT GRANTED.
- PR #243 is CLOSED/MERGED through PR #244's release-candidate integration; its changes are in main: full 59-tool catalog and full JSON Schema constraints remain default; compact JSON serialization; opt-in `ORBIT_TOOLSET=core` exposes seven tools. Preserve `minLength: 1`; do not weaken advertised schemas. PR #244 is CLOSED/MERGED at main commit above.
- Live open PRs: 11 — #240 host lifecycle hooks (OPEN/DRAFT, head `522c25f986a9c60acc58d0734cea79b4853594d7`, exact-head PR CI [#50965085815](https://github.com/samjuniors/Orbit-Core/actions/runs/50965085815) SUCCESS; GitHub reports mergeable=false against current main), #241 historical handoff reconciliation (OPEN/DRAFT, head `54db7ec9a7f06dd33e4bd28141347a178d01fadd`, exact-head PR CI [#50652333223](https://github.com/samjuniors/Orbit-Core/actions/runs/50652333223) SUCCESS; mergeable=false), and nine RAD drafts #136, #137, #139, #140, #143–#147. Open non-PR issues: 13 — #242, #237, #236, #235, #234, #233, #219, #188, #138, #92, #91, #90, #72. Branch inventory: 17 returned from the GitHub API; it includes main, release candidate, host hooks, write guard, token-footprint and RAD branches. Branch list is the live API result, not a claim that every historical branch is active.
- v0.35.1 acceptance in `docs/RELEASE-ACCEPTANCE-v0.35.1.md`: candidate CI and main CI pass; recorded candidate evidence includes Linux/Windows full suites, strict bundle/package checks, disposable release ZIP/MCP smoke, upgrade rehearsals from v0.34.0/v0.34.1/v0.35.0, and #233 cold-resume 200/200. Evidence for these detailed host runs refers to candidate commit `163ee7c`, not automatically to merge commit `63a99f7`. Remaining NOT RUN/NOT VERIFIED: #219 interactive Antigravity Autopilot, #72 Antigravity GUI probe, #236 signed-in Claude/Codex/Antigravity acceptance, #90–#92 live specialist acceptance, #234 cross-user/admin/UAC, #235 fresh Windows profile. #188 has 100/100 Windows stress and CI stress passes but original crash was never reproduced; owner disposition remains. #237 CLI validation passed; portal validation not run. These gates block publication unless each is completed or explicitly owner-waived with evidence. No v0.35.1 tag/release was created.
- PR #240 remains draft. Its existing COMMENTED review is not approval. Owner decision on Claude SessionStart default-on versus opt-in remains open. Codex/Antigravity configuration remains explicit/opt-in; do not silently modify user host settings. Rebase/refresh #240 and #241 against main, resolve mergeability, rerun exact-head CI before considering either.
- Fresh primary-source research (2026-12-24): Antigravity CLI v1.6.1 release notes dated Dec 18 say Agent Plugins 1.1.0 portable hooks are supported in local sessions, including SessionStart, PreToolUse, PostToolUse, Stop and UserPromptSubmit; not supported in `--remote-agent` sessions. Antigravity App v2.39.0+ supports portable hooks; portable spec hooks are not shown in CLI `/hooks`. Keep native and portable adapters separate; test App and CLI independently. Sources: [Antigravity build plugins](https://antigravity.google/docs/build-plugins/), [Antigravity hooks](https://antigravity.google/docs/hooks/), [Antigravity changelog](https://antigravity.google/docs/changelog/).
- Fresh primary-source research: Codex plugin-bundled hooks are non-managed and require user review/trust; hook scripts must exist in the execution environment, and web installation does not deploy scripts. Sources: [OpenAI plugin packaging](https://developers.openai.com/plugins/build/plugins), [Codex hooks](https://learn.chatgpt.com/docs/hooks). Claude Code's current hook reference documents SessionStart startup/resume/clear/compact/fork matchers and additional lifecycle events; keep adapters versioned and schema-tested: [Claude Code hooks](https://code.claude.com/docs/en/hooks).
- MCP 2026-07-28 tools spec requires a valid tool schema, deterministic ordering is recommended, and tool list must not vary per connection or as a side effect of other requests; it may vary by request authorization. The newer notification model requires opt-in subscriptions for list-change events. Preserve stable default full catalog and test any dynamic toolset against protocol revision and host caching. Source: [MCP tools specification](https://modelcontextprotocol.io/specification/2026-07-28/server/tools), [MCP changelog](https://modelcontextprotocol.io/specification/2026-07-28/changelog).
- Execution: Remote Arc computer DESKTOP-AND1FUJ is OFFLINE (last seen 2026-12-23T06:54:59Z); no local Orbit-Core checkout is registered among workspace roots. No signed-in host tests, live Antigravity CLI/App validation, Windows/UAC/fresh-profile run, or local `.orbit`/SQLite inspection was performed this run. Orbit ChatGPT plugin connector is not exposed; GitHub and Notion integrations were used. No installation, deployment, paid spend, host permission change or release occurred. Orbit Commander remains paused.
- Next: (1) reconcile this handoff branch/PR against main and verify its CI; (2) rebase #240/#241 and rerun exact-head CI; (3) run the owner-host acceptance matrix, especially Antigravity CLI 1.6.1 vs App 2.39.0+ and `--remote-agent` limitation; (4) record #188 owner disposition; (5) only publish v0.35.1 after all remaining gates are PASS or explicitly owner-waived. Keep RAD #138/#136–#147 on HOLD pending independent OS-isolation acceptance.

### 2026-12-21 22:20 IST — live nightly reconciliation (PR #243 token-footprint review)

- Canonical repository: [samjuniors/Orbit-Core](https://github.com/samjuniors/Orbit-Core), public, default branch `main`, repository id `1433883357`; main HEAD `cf9c8caa5e4295721986819fe87ce022a1c0b0c8`. Main is protected with seven required checks (Ubuntu Python 3.10–3.13, Windows Python 3.12, MCP stress Python 3.10/3.13). Latest release inventory verified directly: [v0.35.0](https://github.com/samjuniors/Orbit-Core/releases/tag/v0.35.0) is latest prerelease (2026-12-12); [v0.34.0](https://github.com/samjuniors/Orbit-Core/releases/tag/v0.34.0) is latest stable; v0.34.1 is an older prerelease. No v0.35.1 release exists.
- Live open PR inventory: 12 — #243 token-footprint optimization (OPEN, non-draft), #241 handoff reconciliation (OPEN/DRAFT), #240 host hooks (OPEN/DRAFT), and nine RAD drafts #136, #137, #139, #140, #143–#147. Open issues: 13 — #242 portable Antigravity hook evaluation, #236 three-host acceptance, #138 RAD isolation, #92/#91/#90 specialist gates, #188 MCP shutdown crash, #72 GUI acceptance, #219 Antigravity sandbox, #237 plugin directory validation, #235 fresh Windows profile, #234 cross-user/UAC, #233 Windows cold-resume. Branch search returned 17 names and a continuation cursor; inventory is not exhaustive.
- PR #243 [Reduce agent and MCP token footprint](https://github.com/samjuniors/Orbit-Core/pull/243) is OPEN, non-draft, base main SHA above, branch `chore/reduce-agent-token-footprint`, current head `af1a05079c9d6766c54557ed06ebdd23edbd7507`, mergeable=true. Exact-head CI [#50828589281](https://github.com/samjuniors/Orbit-Core/actions/runs/50828589281) completed SUCCESS; all seven required jobs passed. The PR archives old dated snapshots, reduces the session-start handoff from 127.5 KB to 12.1 KB, introduces opt-in `ORBIT_TOOLSET=core` (7 advertised tools) while retaining the 59-tool default, strips `minLength: 1` from advertised schemas while retaining full server-side validation, and compact-serializes tool results. Author-reported local run on `af1a050`: 1,150 tests / 93 skipped / 12 errors on Python 3.12 and 3.13; same 12 preview/browser-QA environment errors reportedly reproduce on unchanged main. New token-footprint tests 5/5, strict repo checks, compileall and plugin parity reported PASS. Windows and live host tests NOT RUN. Do not treat author-reported local results as CI.
- Review found the PR's first version retained only the Dec 12 handoff snapshot in the 12 KB file, making the newly compacted session-start handoff stale. This Dec 21 snapshot is added to the PR branch as a corrective handoff update; its resulting commit and CI must be verified separately. Older dated snapshots remain in `docs/AGENT-HANDOFF-HISTORY.md`.
- PR #240 remains OPEN/DRAFT at `5debe3a2eeb9f73179eca955743eb79afb31c9a7`; exact-head CI [#50517186266](https://github.com/samjuniors/Orbit-Core/actions/runs/50517186266) SUCCESS (7 jobs). Claude SessionStart default-on vs opt-in remains an unresolved owner decision; signed-in adoption and live Codex/Antigravity acceptance remain NOT RUN.
- PR #241 remains OPEN/DRAFT at `54db7ec9a7f06dd33e4bd28141347a178d01fadd`; exact-head CI [#50652333223](https://github.com/samjuniors/Orbit-Core/actions/runs/50652333223) SUCCESS. It is a historical reconciliation branch; this PR #243 handoff update is newer and should supersede its dated snapshot after review.
- Main CI: last recorded exact-main run [#49492691869](https://github.com/samjuniors/Orbit-Core/actions/runs/49492691869) SUCCESS; main HEAD has not advanced. Release metadata was freshly queried from GitHub API. No v0.35.1 candidate or release.
- #242 remains separate: evaluate Agent Plugins 1.1.0 portable hooks independently from Antigravity native hooks; portable fail-open semantics are not a security boundary. #138 and RAD PRs #136–#147 remain security HOLD.
- Execution: Remote Arc device DESKTOP-AND1FUJ is OFFLINE (last seen 2026-12-18T11:59:25Z); no online execution checkout. No Windows, local SQLite/.orbit, signed-in Claude/Codex/Antigravity or fresh-profile tests were run. Orbit ChatGPT plugin connector is not exposed; GitHub and Notion integrations were used. No merge, release, installation, deployment, paid spend or host permission change occurred. Orbit Commander remains paused.
- Next: verify CI on the new PR #243 handoff commit; finish PR #243 review (including token-toolset default decision and history-link/unchanged-snapshot checks); then resume owner-host acceptance #233–#236 and #219. Keep v0.35.1 HOLD until its frozen candidate passes every release gate.


### 2026-12-12 22:10 IST — nightly live reconciliation (post-publication)

- Canonical repository reverified: `samjuniors/Orbit-Core`, default branch `main`; current main HEAD `4c0cdb3a9e2c64aa3d240f194dd7948374eecfa5`. The earlier publication commit/tag remains `094d3d924017c535decca6baa9573617d3a8ba35`; subsequent main changes are post-release repository/handoff synchronization, not a rewrite of the published artifact.
- Current main CI [#48967845129](https://github.com/samjuniors/Orbit-Core/actions/runs/48967845129) completed SUCCESS on exact main SHA. The v0.35.0 publication workflow [#48965707756](https://github.com/samjuniors/Orbit-Core/actions/runs/48965707756) completed SUCCESS; [v0.35.0](https://github.com/samjuniors/Orbit-Core/releases/tag/v0.35.0) is published as a prerelease; v0.34.0 remains stable. Release assets/checksums and disposable install/59-tool stdio smoke are recorded in the version acceptance file.
- Branch API reports `main.protected=true`. Current open PR search returns 9 PRs, all draft RAD P0–P2 stack #136/#137/#139/#140/#143–#147. Current open issue search returns 7: #138, #188, #219, #72, #90, #91, #92. Do not treat the historical #219 description as current implementation status: #220/#224 are merged; the live interactive Autopilot mission remains NOT RUN / blocked by user-level Antigravity grants and planner CLI availability as recorded in the acceptance file.
- New Windows-hosted one-off RAD P2 workflow [#48950515940](https://github.com/samjuniors/Orbit-Core/actions/runs/48950515940), commit `9d15cc4a1a09d31082bb29216d1a58e46adc003c`, completed SUCCESS at the workflow level. Artifact `rad-p2-lpac-evidence` (SHA-256 `0325c09913dc1bcc9bbcee72b4d030a0186740f397e6799b13f36ae743658d18`) was downloaded and inspected. Run 1: LPAC token, scoped file allow/denials, credential denial, loopback/external denial (WinSock controls succeeded), descendant/process-tree cleanup, profile/ACL cleanup and forced-failure recovery all report PASS; `status=HOLD_REQUIRES_INDEPENDENT_OS_ACCEPTANCE`. Run 2 (zero capabilities): handshake, WSGI IPC roundtrip, one-shot HTTP snapshot (200 / 23 bytes), file allow/denials, credential denial, cleanup and recovery report PASS; loopback/external network and descendant/process-tree checks are BLOCKED (`WSAStartup=10107`, descendant creation error 5); `status=HOLD_REQUIRES_INDEPENDENT_OS_ACCEPTANCE`. Both runs used disposable profiles on Windows build 26100 and accessed no real credentials. This is branch-only GitHub-hosted Windows evidence, not a main merge, not an owner-desktop/Antigravity host test, and not independent security approval. Keep #138 and #136–#147 HOLD; independent review and resolution of run-2 blocked checks are required.
- Execution environment: Desktop Commander reports no connected devices; Remote Arc DESKTOP-AND1FUJ is offline (last seen 2026-12-11) and its registered workspace roots do not include the current Orbit project. No local Windows/Antigravity/Codex/Claude acceptance or .orbit/SQLite inspection was possible in this run. Orbit ChatGPT plugin connector is not exposed; GitHub and Notion integrations were used.
- Safe next steps: (1) retrieve and review the one-off LPAC evidence artifact; (2) perform the owner-desktop signed-in Antigravity mission and #72 GUI probe when host is online, without changing persistent permissions; (3) complete #189 separate-account/UAC and #188 disposition; (4) live #90–#92 specialist acceptance; (5) independent review of RAD P0–P2 before any merge. v0.35.0 remains prerelease; stable certification is HOLD. No merge, new release, host setting change, paid spend or deployment in this run. Orbit Commander remains paused.


## 1. Source of truth and handoff limits

| Source | Owns | Never assume |
| --- | --- | --- |
| GitHub | Exact implementation, branch/commit, open PRs/issues, CI, acceptance evidence, release tags/assets | An unmerged PR is installed; green CI means host/release approval |
| [Orbit Core Notion decisions hub](https://app.notion.com/p/4074f681d48881a7a407c3bdc2054409) | Product intent, decisions, rationale, research, approved priorities | A Notion proposal is implemented or released |
| Local project SQLite and ignored .orbit directory | Project-specific tasks, checkpoints, revisions, recovery and host-operational state | The database or local files automatically follow a Git clone, another computer, or another AI session |

Provider switching transfers **explicit records and source evidence**, not hidden conversations, model context, credentials, host permissions, in-memory processes or uncommitted work. A new agent **must verify actual state**, not silently replay actions. Private/local databases stay local; use the existing Orbit project scan/resume/task/checkpoint MCP tools when the authorized host exposes them. Never upload SQLite/WAL, approval tokens, private host settings, log secrets or unrelated project memory to Git/Notion.

**Agent reading order:** [AGENTS.md](../AGENTS.md) → this document → relevant task branch and PR → relevant code/tests → [Notion decisions hub](https://app.notion.com/p/4074f681d48881a7a407c3bdc2054409). For releases, [RELEASE-PROCESS.md](RELEASE-PROCESS.md) and the exact version acceptance document are mandatory. For Claude Code, [CLAUDE.md](../CLAUDE.md) is a short entry point, **not** another source of truth.

## 2. Dated active engineering snapshot

The newest dated snapshot is under **Current snapshot** above. Earlier snapshots, including the 2026-11-21 checkpoint, are in [AGENT-HANDOFF-HISTORY.md](AGENT-HANDOFF-HISTORY.md).

## 3. Switching protocol (ChatGPT → Claude Code → ChatGPT)

### Before yielding control — outgoing agent

1. Read actual repository/branch/PR state and working tree. Record **branch, full HEAD SHA, base PR and dirty/untracked file counts**. Never hide pending local edits or overwrite another agent's work.
2. Capture objective and scope, approved decisions, changes made, paths touched, tests actually run (commands, environment, exact commit, results), evidence links, blockers, release/host gates, pending processes and the **single next safe action**.
3. If Orbit MCP is connected and authorized, read/resume the correct project and record its existing revisioned checkpoint/task/ledger state **using its real APIs**. Do not fabricate a checkpoint or treat tool discovery as a successful write. Leave local SQLite/WAL intact.
4. Save **private operational detail** in project-local ignored `.orbit/` using existing project checkpoint conventions. Publish only a **redacted summary** via the current GitHub draft branch/PR and append durable **product decisions** to the existing Orbit Notion hub. Do not copy an entire session transcript, raw credentials, local filesystem paths, host approval tokens or private evidence into a public commit.
5. Confirm any issued write completed. Report **NOT VERIFIED** for any attempted but unconfirmed action. Stop issuing writes after handing over ownership; never allow two agents to mutate the same files/checkpoint concurrently.

### On taking control — incoming agent

1. Read this file, AGENTS.md, the task's PR/evidence and the Notion hub. Requery live GitHub status and verify source HEAD, actual working tree, existing local Orbit state and host/permission availability.
2. Compare the prior handoff's exact SHA/branch/revision to what is truly present. On mismatch, **pause writes, reconcile and preserve both versions**; do not replay uncertain installs, approvals, merges or irreversible actions.
3. Restore only **the relevant project's** state. If local `.orbit` or SQLite isn't accessible, work from sanitized shared records and mark local revision/host checks **BLOCKED or NOT VERIFIED** rather than pretending to have loaded them.
4. Continue one bounded authorized action on an appropriate branch. Re-run impacted tests and record evidence. Do not inherit permission grants from an earlier model/host.

### Minimal read-only terminal checks

```bash
git status --short
git branch --show-current
git rev-parse HEAD
git log -1 --format='%H %s'
```

Use the connected host's approved read-only GitHub/Notion tools when no terminal is available. Commands above do not prove that ignored SQLite or other local state has been recovered.

## 4. Handoff record template (fill at every meaningful milestone)

Keep one **current handoff per workstream**, linked from the active draft PR or its comment. Update/supersede the prior handoff instead of spawning competing files. This template is intentionally plain text and works in GitHub, Notion, Claude Code and ChatGPT.

```text
ORBIT CORE HANDOFF — YYYY-MM-DD HH:MM timezone
From agent/host:                 To agent/host:
Project: samjuniors/Orbit-Core (never another product)
Objective and scope:
Branch / base / full HEAD SHA:
Open PR(s) / issue(s):
Working tree: clean | dirty (counts only); unpushed work:
Version / published baseline (verified with URL and date):
Completed changes (IMPLEMENTED vs VERIFIED):
Checks: command + platform + source SHA + PASS/FAIL/BLOCKED/NOT RUN:
Native IDE / permission / browser acceptance:
Local Orbit project key + checkpoint/task revision (no secrets):
Local-only/private evidence location (reference, not contents):
Notion decision page / approved vs proposed:
Outstanding bugs, risks, blockers and owner decisions:
Pending processes / unresolved side effects / cleanup:
Next single safe action + expected acceptance evidence:
Explicit limits (no merge/release/install/credential change unless approved):
Handoff saved where / receiving agent verification result:
```

**Status vocabulary:** PROPOSED, APPROVED, IMPLEMENTED, VERIFIED for decisions/implementation; **PASS, FAIL, BLOCKED, SKIPPED, NOT RUN, NOT VERIFIED** for tests/gates. A PR comment, model statement, checklist or agent-generated receipt is **not** evidence of a host action without independent confirmation.

## 5. Ready-to-use resume prompt

> You are continuing **Orbit Core** only, repository https://github.com/samjuniors/Orbit-Core. First read AGENTS.md, docs/AGENT-HANDOFF.md, the current task PR and its exact-head acceptance record, plus the Orbit Core Notion decisions hub. Compare current GitHub branch/commit/CI with the handoff snapshot, then inspect local .orbit/SQLite checkpoint **only if connected and authorized**. Report discrepancies and verified vs not-verified work. Preserve uncommitted work, credentials and host permissions; do not touch paused Orbit Commander or other repositories. Continue the smallest approved next action on a draft branch, add regression evidence and update the handoff for the next ChatGPT/Claude Code switch. Never merge, install or release without explicit owner permission.

## 6. Updating the handoff itself

At the end of each meaningful task, update **this single handoff record** only for shared engineering summary and actionable pointers; preserve dated historical evidence instead of rewriting it as current. Put detailed version/host acceptance in the **existing** `docs/RELEASE-ACCEPTANCE-vX.Y.Z.md`, product decisions in the **existing** Notion hub, and ephemeral task/checkpoint data in **local** SQLite/`.orbit`. Link rather than duplicate. If a new agent can't access one source, record that constraint explicitly and do not infer its contents.

When you add a new dated snapshot, put it under **Current snapshot** and move the one it replaces to the top of [AGENT-HANDOFF-HISTORY.md](AGENT-HANDOFF-HISTORY.md) unchanged, so this file stays small enough to read in full every session.
