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


## Earlier release notes and roadmap

Everything from the v0.34.0 adoption gate back to the original roadmap moved unchanged to [NEXT-VERSION-HISTORY.md](NEXT-VERSION-HISTORY.md). It is historical; open it only when a task needs a past gate or decision.
