# Orbit Core v0.35.0 — Release Acceptance (`PUBLISHED` Prerelease / `PRODUCTION HOST QA NOT VERIFIED`)

**Prepared:** 2026-12-08 (updated 2026-12-12 after `v0.35.0` prerelease publication)
**Published commit (`main` & tag `v0.35.0`):** `094d3d924017c535decca6baa9573617d3a8ba35`
**Current `VERSION`:** `0.35.0`
**`NEXT_VERSION`:** `0.36.0`
**Release status:** **PUBLISHED (Prerelease)** — https://github.com/samjuniors/Orbit-Core/releases/tag/v0.35.0 (`publishedAt: 2026-12-12T10:56:13Z`; `isPrerelease: true`; `isDraft: false`). **Production / `stable` host certification remains HOLD** until the live host/security gates below are verified or waived for a future SemVer release.

## Post-publication evidence (2026-12-12)

- **Main CI (`094d3d9`):** [#48964967726](https://github.com/samjuniors/Orbit-Core/actions/runs/48964967726) — **7/7 PASS** (`Tests ubuntu-latest / Python 3.10–3.13`, `Tests windows-latest / Python 3.12`, `MCP subprocess stress / Python 3.10 & 3.13`).
- **Release workflow (`Publish versioned release`):** [#48965707756](https://github.com/samjuniors/Orbit-Core/actions/runs/48965707756) — **PASS** (`Verify repository owner release authorization` + `Test, tag and publish`).
- **Tag integrity:** immutable tag `v0.35.0` peels to exact tested `main` commit `094d3d924017c535decca6baa9573617d3a8ba35`.
- **Downloaded asset & SHA-256 verification (`8/8` assets):**
  - `ORBIT-Universal-Setup-v0.35.0.zip` (`1,518,363` B): `2510e5bf8985649ec9d6aae58c186bfaef5bb2cc0ce05e965955b97cd2ee41aa` + `.sha256` **OK**
  - `Orbit-Antigravity-Plugin-v0.35.0.zip` (`387,969` B): `f44cbb8cc1c3e858845336fec86a39d0f1508906a3e6486e85d48cef23944dcb` + `.sha256` **OK**
  - `Orbit-Core-Plugin-Suite-v0.35.0.zip` (`1,689,051` B): `85fd46762f6d69dde48e8a48ce18e39dd5ad693e57022e4324e58d89be5863a5` + `.sha256` **OK**
  - `ORBIT-Claude-Desktop-v0.35.0.mcpb` (`275,458` B): `fc3bdeab3c73402c975faedd8c6bd6348244a61d339a8354efa60f0d28e856d5` + `.sha256` **OK**
- **Post-publish disposable install & MCP smoke (from downloaded `ORBIT-Universal-Setup-v0.35.0.zip`):** installed `78` files (`codex`, `antigravity`) into isolated `%TEMP%`; `orbit_mcp.py` `initialize` + `tools/list` returned **`59` tools** and exited `0` (no real IDE or desktop UI tested).
- **Live updater discovery:** `--channel candidate` reports `0.35.0` (`v0.35.0`); `--channel stable` continues to report `0.34.0`.
- **Local Windows upgrade rehearsals (`094d3d9`, `codex` + `antigravity`):** `v0.34.0 → v0.35.0` and `v0.34.1 → v0.35.0` both returned `DISPOSABLE_STOCK_UPGRADE_PASS`.

## Release scope under consideration

- [x] #213 Autopilot Phases D/E merged to main; not present in published v0.34.1.
- [x] #215 Windows Setup consent prompt merged to main; not present in published v0.34.1.
- [x] #216 MCP shutdown hardening merged to main; not present in published v0.34.1. Original crash remains unreproduced; issue #188 stays open.
- [x] #217 Windows clean-reset SQLite sidecar fix merged to main; issue #85 closed.
- [x] #219 / #220 / #224 Antigravity worker terminal sandbox & preflight merged to main; full live Autopilot mission still NOT RUN.
- [x] #221 / #225 Release candidate preparation (`VERSION=0.35.0`, `NEXT_VERSION=0.36.0`, `CHANGELOG.md`, `ORBIT-Claude-Desktop-v0.35.0.mcpb`) merged to main.
- [x] #48, #78, #126, #127, #141, #195, #222, #223, #226, #227, #228, #229 merged to main.
- [ ] #136–#147 RAD P0–P2 security isolation stack: remains OPEN / DRAFT / HOLD outside v0.35.0.

## Hosted and local verification

- [x] `main` @ `0187022` GitHub Actions CI [#48933411909](https://github.com/samjuniors/Orbit-Core/actions/runs/48933411909): PASS.
- [x] Local Windows full unit suite (`python -m unittest discover -s tests -q` on `0187022`): 1,121 tests, 75 skipped, 0 failures.
- [x] `python scripts/check_release_readiness.py`: PASS (`RELEASE_READINESS_PASS`).
- [x] `python scripts/check_version.py --strict-bundle`: PASS (`Version manifest OK: 0.35.0`).
- [x] `python scripts/build_release.py --verify` and `python scripts/build_plugin_suite.py --check`: PASS (`ORBIT-Universal-Setup-v0.35.0.zip`, `Orbit-Antigravity-Plugin-v0.35.0.zip`, `Orbit-Core-Plugin-Suite-v0.35.0.zip`).
- [x] `python scripts/smoke_release_zip.py`: PASS (`DISPOSABLE_INSTALL_AND_STDIO_SMOKE_PASS`, 59 tools).
- [x] Windows reset regression: 12/12 PASS; compileall and diff check PASS.
- [x] Windows disposable-home locked SQLite refusal, clean and recovery: PASS; 177 entries restored, committed SQLite row preserved.
- [x] Windows junction/reparse regression suite: 40/40 PASS, including actual junction fixtures.
- [x] Windows mission mutex interop suite: 7/7 PASS.
- [x] Disposable `ORBIT_SETUP_HOME` install for Antigravity + Codex and installed MCP initialize/tools/list: 59 tools, exit 0.
- [x] `tests.test_release_workflow_assets`: 9/9 PASS; `git diff --check`: PASS.

## Live host and security acceptance — remaining

| Gate | Status | Evidence / limitation |
| --- | --- | --- |
| #85 clean reset with locked SQLite and recovery | PASS / CLOSED | Windows disposable-home acceptance plus PR #217 CI and 12/12 tests |
| #183 real Windows junction regression | PASS (automated fixtures) | 40/40 Windows tests; separate manual attack against a real user project NOT RUN |
| #189 two-user/admin-vs-standard/UAC concurrent mission | NOT VERIFIED | 7/7 mutex interop tests; only one active console session and Medium token |
| #72 false-denial inside signed-in Antigravity GUI | NOT RUN | 43/43 source tests; GUI probe still required |
| #90 learning live Codex + Antigravity | NOT RUN | 6/6 Windows source tests |
| #91 resource-first specialists live Codex + Antigravity | NOT RUN | 16/16 Windows source tests |
| #92 security specialist live Codex + Antigravity | NOT RUN | 9/9 Windows source tests |
| Codex planner/worker/reviewer Autopilot mission | BLOCKED | `codex` and `claude` CLI absent on connected Windows profile |
| Antigravity worker Autopilot mission | BLOCKED | `agy` 1.5.26 exists, but Orbit requires a local planner CLI and interactive typed approval; no bypass attempted |
| Fresh Windows account/profile install | NOT VERIFIED | Isolated `ORBIT_SETUP_HOME` install passed; separate OS account not used |
| #188 original native crash root cause | OPEN / NOT ESTABLISHED | Mitigation/stress passes; original crash not reproduced |
| #138 OS isolation | HOLD | RAD P2 PRs #136–#147 remain draft per `CLAUDE.md` |

## Pull request and directory decisions

- #195 retained as a draft candidate; current base is stale and rebase conflicts were observed in runtime, generated MCPB, plugin skill, build script, tests and docs. No PR branch update was made.
- #48 retained as draft; release templates are useful but workflow/process changes need current-main reconciliation.
- #126, #127, #141 and #78 retained as drafts for deferred optional work; none is part of the v0.35.0 cutline without a separate decision.
- #105 closed as stale documentation.
- Anthropic Claude plugin directory packet is prepared in Notion but not submitted. Strict CLI validation, portal validation/security scan, account eligibility and name uniqueness remain unverified.

## Go/no-go criteria

1. Complete the interactive Codex and Antigravity Autopilot missions without bypassing Orbit's local approval gates.
2. Complete the signed-in Antigravity GUI false-denial probe and live specialist-host acceptance for #90–#92.
3. Complete real spare-profile, cross-user and UAC Windows acceptance for #189 and fresh-profile install; preserve all existing user data.
4. Keep #188 open until root-cause evidence or an explicit, documented owner disposition exists.
5. Reconcile #195 or explicitly exclude it; review all included diffs, run full cross-platform tests and exact-head CI.
6. Build and verify all versioned packages, strict bundle parity, clean install/upgrade/rollback, checksums and provenance on the exact reviewed commit.
7. Obtain explicit owner approval before merging release-scope PRs or dispatching the versioned release workflow.

**No v0.35.0 release is ready.** This document is a release-acceptance record, not authorization to merge, tag, publish, install or deploy.

## 2026-12-09 update — Antigravity worker security gate

A new release-blocking issue, [#219](https://github.com/samjuniors/Orbit-Core/issues/219), identifies that the main-branch Antigravity worker uses `--mode accept-edits` without explicit terminal sandbox enforcement. The current adapter comment's assumption that headless mode automatically denies shell/MCP actions is not a valid security boundary.

Google's primary documentation confirms:
- `accept-edits` automatically approves workspace file edits but leaves terminal commands governed by `toolPermission`.
- `--sandbox` enables the terminal sandbox for the current session.
- `proceed-in-sandbox` runs sandboxed terminal commands without prompting and requires review for commands outside the sandbox.
- If sandbox support is unavailable, `--sandbox` has no effect and `proceed-in-sandbox` falls back to `request-review`; on Windows, documented support requires Windows 11 24H2 with the August 2026 update or later.

Sources: [Google Antigravity terminal sandbox](https://antigravity.google/docs/cli-sandbox/), [CLI settings](https://antigravity.google/docs/cli-settings/), [agent permissions](https://antigravity.google/docs/agent-permissions/).

**Implementation remains NOT DONE.** Public Google docs do not currently specify the exact `--settings` command-line syntax requested in #219. Verify the installed CLI's `--help`, version and session override syntax in a disposable environment before relying on it; a third-party reference is not sufficient. Required acceptance: exact safe flags/settings unit tests, no dangerous bypass flags or persistent settings mutation, sandbox-unavailable fail-closed behavior, and one live disposable-worktree mission with a separate temporary SQLite DB after Orbit's local approval. Verify only the task worktree changed and no user settings, credentials, project files or remote branches were touched.

PR #218 exact-head CI [#48034897024](https://github.com/samjuniors/Orbit-Core/actions/runs/48034897024) passed 7/7; this validates docs only. `check_version.py --strict-bundle` still fails against the stale tracked v0.34.0 MCPB; rebuild a separate v0.35.0 candidate package and prove strict parity before release. v0.35.0 remains NOT READY.

## 2026-12-10 update — candidate branch and #219 fix (still NOT READY)

- **#219 code:** [PR #220](https://github.com/samjuniors/Orbit-Core/pull/220) merged to `main` as `3e42366` (exact-head CI 14/14 incl. Windows). The worker passes `--sandbox`, never passes a bypass flag, and refuses before launch when the OS sandbox cannot exist or inherited `toolPermission`/`permissions.allow` could run unreviewed commands. It does **not** use `--settings`: Google's current CLI flag reference lists no such flag. Unit tests PASS (`tests.test_autopilot_runner`, 50/50, Linux). Live disposable-worktree mission: **NOT RUN**. Google's headless docs do not list the `denied_actions` field the result parser requires; a live run may HOLD for that reason.
- **Candidate branch:** `release/v0.35.0-candidate`, now merged with `main` (after #218 and #220). `VERSION=0.35.0`, `NEXT_VERSION=0.36.0`, installer/runtime/plugin versions synced, `## [0.35.0]` CHANGELOG section (Prerelease), CI upgrade rehearsal from v0.34.1 added.
- **Bundle:** `ORBIT-Claude-Desktop-v0.35.0.mcpb` rebuilt from source; `check_version.py --strict-bundle` **PASS**. Must be rebuilt if #195 or any other runtime change is added.
- **Local checks on the candidate (Linux, Python 3.13):** full unit suite 1070 tests, 93 skipped, 0 failures; `check_release_readiness.py` PASS; `build_release.py --verify` PASS; `smoke_release_zip.py` PASS (59 tools, disposable install); upgrade rehearsal from v0.34.0 and v0.34.1 PASS. Exact-head Linux/Windows CI: see the candidate PR.
- Live host, Windows account, #188 and owner gates in the table above are unchanged.

## 2026-12-11 update — live Windows probe of #219 (still NOT READY)

Host: Windows build 26300.9974 (26H2), agy 1.5.25, Medium-integrity single console session. Source: clone of `main` `4aac403`.

- Windows on `main`: 131 autopilot/learning/specialist tests and 47 mission-lock/filesystem tests PASS; `check_version.py --strict-bundle`, `build_release.py --verify` and `smoke_release_zip.py` (59 tools) PASS.
- `orbit_autopilot_local.py autopilot` from a remote non-interactive shell returned `BLOCKED: autopilot requires an interactive local terminal`, as designed. Codex and Antigravity missions remain for the owner at a local terminal.
- Direct `agy -p` runs with the adapter's exact flags, in disposable Git folders:
  1. Default flags, edit plus `git status`: the edit landed, the command was auto-denied, and the envelope reported `status: SUCCESS` with a non-empty `denied_actions`. The parser HOLDs (correct).
  2. With session `toolPermission: proceed-in-sandbox`: edit and command succeeded, and the envelope **omitted** `denied_actions`. The `main` parser HOLDs every clean run (defect).
  3. Same settings: a `cmd /c echo` command wrote a file outside the workspace in `%TEMP%`. `proceed-in-sandbox` is not a sufficient boundary on this host.
- agy also loads `~/.gemini/config/config.json` `userSettings` (log: `stored shared config permissions: allow=21`). That host had global grants such as `command(npx)` and `nonWorkspaceFileAccessPolicy` ALLOW, while `main`'s preflight read only `antigravity-cli/settings.json` and passed (fail-open gap).
- agy 1.5.25 `--help` lists `--settings` ("Settings for this session only, never saved").
- Fix branch `fix/antigravity-live-219-20261211`: absent `denied_actions` counts as none, a session-only `request-review` pin, and a shared-config preflight.
- Patched adapter on the same host: parser returns HOLD for run 1 and PASS for runs 2 and 3; `_shared_config_hold()` returns `HOLD_ANTIGRAVITY_ALLOW_RULES_PRESENT` (21 grants), so a mission on this host is refused until the grants are removed. A direct `agy -p` edit-only run with the new `--settings '{"toolPermission":"request-review"}'` argv exited 0, made the edit, reported `SUCCESS` with `denied_actions` absent, and the parser passed it.
- PR #224 review follow-up: agy also keeps a per-project grant layer (`~/.gemini/config/projects/<id>.json` `permissionGrants`), and headless runs use `default-cli-project`. The adapter now passes `--project default-cli-project` and refuses to launch when that project has stored grants, an unsafe `toolPermission` or allowed outside-workspace access. On the same host `_project_hold()` returned none (no project grants), and a direct edit-only `agy -p` run with the new argv exited 0, made the edit, reported `SUCCESS` with `denied_actions` absent, and the parser passed it.
- Owner review and a full Orbit mission are still required.

## 2026-12-11 update — added scope merged to main (still NOT READY)

The owner chose to add the remaining feature drafts to the unpublished v0.35.0. Each was brought up to date with `main`, reviewed, run through the full suite and v0.32.0/v0.34.1 upgrade rehearsals locally, and merged only with all seven required checks green on its exact head.

- [#48](https://github.com/samjuniors/Orbit-Core/pull/48) release templates: `de98c78`.
- [#224](https://github.com/samjuniors/Orbit-Core/pull/224) #219 Antigravity live fix: `b169f7f`. Security review thread resolved by the owner's decision.
- [#126](https://github.com/samjuniors/Orbit-Core/pull/126) optional external code reviewer: `7a6e09c`. Installer now recognizes the unchanged v0.32.0–v0.34.1 stock reviewer and v0.25.1–v0.34.1 research agents.
- [#127](https://github.com/samjuniors/Orbit-Core/pull/127) research-first gate: `9c93880`.
- [#141](https://github.com/samjuniors/Orbit-Core/pull/141) adaptive execution preview: `6cae4da`. One Windows run of `test_cold_resume_after_review_wait_timeout_continues_mission` failed on a slow runner and passed on re-run; the test's 2-second budget can expire between a worker finishing and its report being recorded. Root cause fixed in the mission supervisor by [#226](https://github.com/samjuniors/Orbit-Core/pull/226), with a deterministic regression test.
- [#78](https://github.com/samjuniors/Orbit-Core/pull/78) isolated browser QA: `aecd0ca`.
- [#195](https://github.com/samjuniors/Orbit-Core/pull/195) default Orbit coordination and Claude Code `UserPromptSubmit` context router: reconciled onto `main`, synced into `plugins/claude-code/orbit-core`, and desktop MCPB rebuilt. Renewed signed-in Codex/Antigravity/Claude Code multi-step host acceptance remains required before v0.35.0 release sign-off.
- The RAD safety drafts #136–#147 stay open and out of scope until a real Windows isolation test.

Because runtime code changed after the 2026-12-11 Windows probe, the Windows checks, the live host gates above, `check_version.py --strict-bundle`, `build_release.py --verify` and `smoke_release_zip.py` must be run again on the final commit before any tag or publication.
