# Orbit Core — v0.35.1 mission and scope

**Status:** PROPOSED  
**Owner / decision date:** samjuniors / 2026-12-13 (owner asked to move every v0.35.0 leftover into v0.35.1 so v0.36 can start separately)  
**Target branch:** `release/v0.35.1-candidate` (when stabilization begins)  
**Baseline:** `v0.35.0` prerelease, tag at `094d3d924017c535decca6baa9573617d3a8ba35`; `main` at `4c0cdb3a9e2c64aa3d240f194dd7948374eecfa5`. `v0.34.0` remains the latest stable release.  
**Tracking:** GitHub milestone [v0.35.1](https://github.com/samjuniors/Orbit-Core/milestone/1)

## Goal and user benefit

Close every bug and unrun check left open when v0.35.0 shipped as a prerelease, so that v0.35.1 can be the first 0.35.x build considered for the `stable` channel. v0.35.1 is a patch: no new features. New feature work starts in v0.36.0.

## Committed scope

### Bugs

| Item | What is left | Needs owner's PC | Status |
| --- | --- | --- | --- |
| [#188](https://github.com/samjuniors/Orbit-Core/issues/188) MCP subprocess crash in shared DB test | Mitigation (#216) and faulthandler diagnostics (#223) merged; original crash never reproduced. Root cause, or an explicit documented owner disposition. | No | OPEN |
| [#233](https://github.com/samjuniors/Orbit-Core/issues/233) Intermittent cold-resume test failure on Windows | Failed once in 1,121 on 2026-12-12, not reproduced in 55 reruns; diagnostics from #229 now in `main`. Catch it or show a clean stress run. | Yes (Windows) | OPEN |
| [#72](https://github.com/samjuniors/Orbit-Core/issues/72) Unverified native invocation recorded as host permission denial | Source fix and 43/43 tests on `main`; signed-in Antigravity GUI false-denial probe NOT RUN. | Yes | OPEN |
| [#219](https://github.com/samjuniors/Orbit-Core/issues/219) Antigravity Autopilot worker sandbox | Code merged (#220, #224); full signed-in Autopilot mission NOT RUN. The worker correctly refuses to start while user-level Antigravity allow-grants exist, so those grants must be removed by the owner first. | Yes | OPEN |

### Live host and security checks

| Item | What is left | Needs owner's PC | Status |
| --- | --- | --- | --- |
| [#236](https://github.com/samjuniors/Orbit-Core/issues/236) Signed-in multi-step host acceptance after #195 | Claude Code, Codex and Antigravity multi-step runs, plus the Codex planner/worker/reviewer Autopilot mission. | Yes | NOT RUN |
| [#90](https://github.com/samjuniors/Orbit-Core/issues/90) / [#91](https://github.com/samjuniors/Orbit-Core/issues/91) / [#92](https://github.com/samjuniors/Orbit-Core/issues/92) Specialist features | Source and Windows unit tests pass (6/6, 16/16, 9/9); live Codex and Antigravity acceptance NOT RUN. Only the shipped behavior is in v0.35.1 (see exclusions). | Yes | NOT RUN |
| [#234](https://github.com/samjuniors/Orbit-Core/issues/234) Cross-user, admin vs standard and UAC mission check (#189 follow-up) | #189 closed in source; live two-account/UAC run NOT VERIFIED. | Yes | NOT VERIFIED |
| [#235](https://github.com/samjuniors/Orbit-Core/issues/235) Fresh Windows user profile install | Only isolated `ORBIT_SETUP_HOME` and disposable ZIP smoke ran. | Yes | NOT VERIFIED |
| [#237](https://github.com/samjuniors/Orbit-Core/issues/237) Claude plugin directory validation | Strict CLI validation and portal Validate/security scan NOT RUN; submission is the owner's decision. Not a blocker unless the owner makes it one. | No | NOT RUN |

## Exclusions and dependencies

- **Not in this release (held for v0.36.0, milestone [v0.36.0](https://github.com/samjuniors/Orbit-Core/milestone/2)):** [#138](https://github.com/samjuniors/Orbit-Core/issues/138) OS-isolated preview execution and the RAD P0–P2 draft PRs #136, #137, #139, #140, #143–#147. Open for v0.36: the `registryRead` decision for the real app, one configuration that passes the whole isolation test, the fixes on the other eight PRs, rework onto `main`, and independent review.
- **Not in this release:** unbuilt scope from #91 (external resource discovery with provenance/licence) and #92 (dependency/supply-chain scanning, broader static analysis). The owner chose not to build these yet (2026-12-11); they are v0.36 candidates, decided after the v0.36 competitor research.
- **Depends on:** the owner's signed-in hosts (Claude Code, Codex, Antigravity) at a local interactive terminal; a disposable second Windows account for #234 and #235.
- **Supported targets:** unchanged from v0.35.0.

## Scope freeze and release candidate

- **Feature freeze:** now. Only defect, compatibility and documentation fixes for the items above.
- **Frozen commit:** set when the last fix lands.
- **Version metadata:** on the candidate branch set `VERSION=0.35.1` and keep `NEXT_VERSION=0.36.0`, per [RELEASE-PROCESS.md](RELEASE-PROCESS.md).

## Acceptance gates

Run on the exact v0.35.1 candidate commit, per [RELEASE-PROCESS.md](RELEASE-PROCESS.md):

1. Full Windows and Linux unit suites; exact-head CI on all required checks.
2. `check_release_readiness.py`, `check_version.py --strict-bundle`, `build_release.py --verify`, `build_plugin_suite.py --check`, `smoke_release_zip.py`.
3. Disposable upgrade rehearsals from v0.34.0, v0.34.1 and v0.35.0.
4. Every row above recorded PASS, FAIL, BLOCKED or owner-waived in a new `RELEASE-ACCEPTANCE-v0.35.1.md`.

## Decisions and continuity

- 2026-12-13 — PROPOSED: v0.35.1 holds every v0.35.0 leftover; RAD isolation work stays in v0.36.0; #90–#92 enter v0.35.1 for live acceptance only.
- **Current blocker:** owner-PC checks (#219, #72, #233, #234, #235, #236, #90–#92).
- **Next action:** owner removes the user-level Antigravity allow-grants, then runs the #219 mission at a local terminal.
- **Release authorization:** NOT GRANTED until explicit owner approval.
