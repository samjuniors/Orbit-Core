# Orbit Core v0.35.1 — Release Acceptance (`CANDIDATE` / `NOT PUBLISHED`)

**Prepared:** 2026-12-22
**Candidate branch:** `release/v0.35.1-candidate` ([PR #244](https://github.com/samjuniors/Orbit-Core/pull/244)), based on `main` `c9de6b725236f1d3035eeb069efedbbbde67025c`
**`VERSION`:** `0.35.1` · **`NEXT_VERSION`:** `0.36.0`
**Release status:** **NOT PUBLISHED.** No tag, no release workflow, no install into a real user profile. Release authorization: **NOT GRANTED** (owner decision). Scope and gates: [RELEASE-PLAN-v0.35.1.md](RELEASE-PLAN-v0.35.1.md).

## Scope note

`main` gained #239 (write guard) and #243 (token footprint) after the `v0.35.0` tag. The publish workflow tags `main` ([RELEASE-PROCESS.md](RELEASE-PROCESS.md)), so a v0.35.1 published from `main` includes them; the `## [0.35.1]` changelog says so. **Owner decision (2026-12-22): ship them in v0.35.1.**

## Automated evidence

| Check | Commit | Result |
| --- | --- | --- |
| GitHub CI on `main` (7 jobs) | `c9de6b7` | PASS 7/7 |
| Linux full suite, Python 3.13 | `c9de6b7` | PASS — 1,149 tests, 93 skipped |
| Windows full suite, `DESKTOP-4MRHICM`, Python 3.13.17 | `c9de6b7` | PASS — 1,149 tests, 77 skipped (297 s) |
| Windows full suite, same host | candidate `163ee7c` | PASS — 1,149 tests, 77 skipped (307 s) |
| `prepare_release_candidate.py` | `163ee7c` | PASS (`ORBIT-Claude-Desktop-v0.35.1.mcpb`) |
| `check_release_readiness.py` | `163ee7c` | PASS (`RELEASE_READINESS_PASS`) |
| `check_version.py --strict-bundle` | `163ee7c` | PASS (`Version manifest OK: 0.35.1`) |
| `build_release.py --verify`, `build_plugin_suite.py --check` | `163ee7c` | PASS |
| `smoke_release_zip.py` | `163ee7c` | PASS (`DISPOSABLE_INSTALL_AND_STDIO_SMOKE_PASS`, 59 tools) |
| `check_repo.py . --strict` | `163ee7c` | 0 errors, 1 expected warning (no `v0.35.1` tag before publication) |
| Disposable upgrade rehearsals (`codex` + `antigravity`) from `v0.34.0`, `v0.34.1`, `v0.35.0` | `163ee7c` | PASS 3/3 (`DISPOSABLE_STOCK_UPGRADE_PASS`; custom `AGENTS.md`, `.orbit/STATE.md` and DB bytes preserved) |
| `claude plugin validate --strict --profile directory plugins/claude-code/orbit-core` (Claude Code 2.1.355, Linux) | `c9de6b7` | PASS, nothing to report; marketplace manifest PASS |

On `main` itself (still `VERSION=0.35.0`) the strict bundle check and the ZIP smoke fail because the committed `v0.35.0` desktop bundle predates #239/#243. The candidate's rebuilt bundle fixes this; that is why the candidate must merge before publication.

## Milestone rows

| Item | Status | Evidence / what is left |
| --- | --- | --- |
| #233 cold-resume test on Windows | PASS (stress); owner closes | 2026-12-22, `DESKTOP-4MRHICM`, Python 3.13.17, candidate `163ee7c`: `test_cold_resume_after_review_wait_timeout_continues_mission` run **200 times, 4 in parallel: 200/200 passed**, longest run 23.9 s. Both full Windows suites above also passed it. This meets the issue's done-when; the issue text leaves closing it to the owner. |
| #188 MCP subprocess crash | OWNER DECISION | No recurrence since the #216 shutdown change (2026-12-08): both CI stress jobs (Ubuntu Python 3.10 and 3.13, 100 updater-on + 100 updater-off iterations each) passed on `main` `c9de6b7` and on candidate `163ee7c`. 2026-12-22 Windows `DESKTOP-4MRHICM`, Python 3.13.17, candidate `163ee7c`: `stress_mcp_subprocess.py --iterations 50 --modes enabled disabled` **100/100 passed**. The original Linux crash was never reproduced and has no native backtrace, so there is no root cause to fix. Owner chooses: close as mitigated and monitor, or keep open past v0.35.1. |
| #237 plugin directory validation | CLI PASS; portal NOT RUN | Strict CLI validation above. Portal Validate and security scan need the owner's signed-in portal; submission is the owner's choice. |
| #219 Antigravity Autopilot mission | NOT RUN | Code merged (#220, #224). Owner must first remove the user-level Antigravity allow-grants (the worker refuses to start while they exist), then run a full signed-in mission at a local interactive terminal; the DC shell is not a TTY and autopilot correctly refuses it. |
| #72 Antigravity GUI false-denial probe | NOT RUN | Needs the signed-in Antigravity app. |
| #236 signed-in multi-step host acceptance | NOT RUN | Claude Code, Codex and Antigravity at the owner's keyboard. |
| #90 / #91 / #92 live specialist acceptance | NOT RUN | Source tests pass in the full suite; live Codex and Antigravity runs need the owner's hosts. |
| #234 cross-user, admin vs standard, UAC | NOT VERIFIED | Needs a second Windows account and an elevated session. |
| #235 fresh Windows user profile install | NOT VERIFIED | Needs a disposable new Windows user. |

Each NOT RUN / NOT VERIFIED row must become PASS, FAIL, BLOCKED or owner-waived before the owner publishes v0.35.1 as `stable`.


## 2026-12-24 — post-merge reconciliation (publication still blocked)

- PR #244 merged the release candidate into protected `main` as `63a99f7c8d367d76eaa73dc8745e6ee3388f815a` on 2026-12-22. This makes `VERSION=0.35.1` the current main source state; it does not create a tag or publish a release.
- Candidate workflow [#51000971459](https://github.com/samjuniors/Orbit-Core/actions/runs/51000971459) and main workflow [#51002441194](https://github.com/samjuniors/Orbit-Core/actions/runs/51002441194) both completed SUCCESS (7/7). Detailed full-suite, packaging and Windows stress evidence in the table above references candidate commit `163ee7c`; do not relabel those local/host runs as tests on merge commit `63a99f7` without rerunning them.
- Release inventory checked 2026-12-24: v0.35.0 remains latest prerelease; v0.34.0 remains latest stable; no v0.35.1 tag or release exists.
- Publication authorization remains NOT GRANTED. Remaining host gates remain unchanged: #219, #72, #236 and #90–#92 NOT RUN; #234 and #235 NOT VERIFIED; #188 needs owner disposition because its original crash was never reproduced; #237 portal validation was not run. Each required row must be PASS, FAIL, BLOCKED or explicitly owner-waived with evidence before publication.
- This reconciliation is documentation only. It does not authorize release workflow dispatch, tagging, installation or deployment.
