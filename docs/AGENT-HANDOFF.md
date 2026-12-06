## 2026-12-01 22:25 IST — live GitHub, provider-adoption and DPAPI CI reconciliation

### Additional Windows DPAPI handle-sharing acceptance lead

Static review of PR #204 found its DACL validation relies on `orbit_windows_fs._open_handle`, which shares `FILE_SHARE_WRITE` for parent and file handles. A DACL snapshot does not revoke rights already granted through an existing writer handle, and the share mode permits compatible write opens while the handle remains open. Microsoft documents this in [CreateFile share-mode semantics](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createfilea) and [File Security and Access Rights](https://learn.microsoft.com/en-us/windows/win32/fileio/file-security-and-access-rights). This is a threat-model/hardening lead, not a reproduced exploit; it is coupled to #183's unresolved Windows reparse/handle boundary. Do not claim DPAPI storage is independently security-accepted until the owner explicitly excludes pre-existing untrusted writer handles or a key-specific no-write-sharing design and adversarial tests are accepted. Review: https://github.com/samjuniors/Orbit-Core/pull/204#issuecomment-7319495383.

## 2026-12-01 — #204 complete CI and #201 backport

- PR #204 exact head `6b090000cff3bc634f81eef8288bd174e183e198`: [run #46703217478](https://github.com/samjuniors/Orbit-Core/actions/runs/46703217478) completed **7/7 PASS**.
- Windows Python 3.12: **995 tests passed**; version consistency and installed-MCP smoke passed; 12 disposable upgrade rehearsals passed (v0.24.1, v0.25.1, v0.26.0, v0.27.0, v0.27.1, v0.28.0, v0.29.0, v0.30.0, v0.31.0, v0.32.0, v0.33.0, v0.33.1). Ubuntu Python 3.12 strict source/desktop bundle parity passed.
- MCP stress: Python 3.10 200/200 and Python 3.13 200/200; each job 100 updater-enabled + 100 updater-disabled. Combined 400 iterations / 1,600 child-process starts, 0 failed. This is recurrence evidence, not root-cause proof for the original native crash; #188 stays open.
- The explicit PowerShell module-manifest import is CI-verified on #204. The same minimal `Orbit Setup.cmd` and test change has been backported to #201 at `03a84fd28b6d37e138b5b799ec25c7ba9f8a7f6e`; exact-head CI [#46704871612](https://github.com/samjuniors/Orbit-Core/actions/runs/46704871612) is in progress, so no pass is claimed for #201 yet.
- Separate P0 decisions remain: process-only `-ExecutionPolicy Bypass` overrides CurrentUser/LocalMachine for the child despite leaving saved settings unchanged; Windows `FILE_SHARE_WRITE`/reparse boundary remains coupled to #183. No merge/release until owner/security acceptance and native host evidence.
- PR #191 review threads: 19 total, 7 resolved, 12 unresolved. Keep unresolved threads open for owner/security sign-off.
- v0.34.0 remains HOLD.

## 2026-12-01 — Windows unit gate passes; installer policy decision remains open

- PR #204 exact head `6b090000cff3bc634f81eef8288bd174e183e198`, push [#46703217478](https://github.com/samjuniors/Orbit-Core/actions/runs/46703217478): all four Ubuntu unit jobs and both MCP stress jobs passed. The Windows Python 3.12 **Unit and MCP protocol tests step also passed**; the Windows job was still executing the long disposable upgrade rehearsals at the last check. Do not call the seven-job workflow complete until the Windows job and job conclusion finish.
- The explicit in-box module import resolved the previously failing Windows Setup policy tests on this head; exact run conclusion is still pending.
- Separate #201 policy decision: after checking MachinePolicy/UserPolicy, the launcher uses child-process `-ExecutionPolicy Bypass`. This leaves saved CurrentUser/LocalMachine settings unchanged but overrides those scopes for the bootstrap process. Existing RemoteSigned tests do not cover CurrentUser/LocalMachine AllSigned or Restricted. Owner/security acceptance or a signed/explicit-unblock alternative is still required; see [PR #201 comment](https://github.com/samjuniors/Orbit-Core/pull/201#issuecomment-7319445312).
- PR #191 review threads are 19 total, 7 resolved, 12 unresolved; unresolved threads remain open for owner/security sign-off.
- v0.34.0 remains HOLD; no merge or release.

## 2026-12-01 — #191 review-thread count correction and #204 CI progress

- Live PR #191 review-thread inventory: **19 total, 7 resolved, 12 unresolved**. Older wording saying “19 unresolved” is incorrect. Several open threads have author responses describing fixes/tests but remain open for owner/security sign-off. Topics still represented among unresolved threads include POSIX candidate-write location semantics, Windows path/reparse handling, source-audit key/digest handling, directory-enumeration budgets and machine-wide mission-lock behavior.
- PR #204 current exact head remains `6b090000cff3bc634f81eef8288bd174e183e198`. Push [#46703217478](https://github.com/samjuniors/Orbit-Core/actions/runs/46703217478): four Ubuntu test jobs and both MCP stress jobs have passed; Windows Python 3.12 is still in progress. This is **6/7 jobs complete**, not a green workflow.
- PR #193 latest docs head is `8dd563c7beca9583fa44d204c31d6dafd1aef847`. Push [#46703569429](https://github.com/samjuniors/Orbit-Core/actions/runs/46703569429) has four Ubuntu jobs passed and Windows in progress. PR run [#46703573186](https://github.com/samjuniors/Orbit-Core/actions/runs/46703573186) has three Ubuntu jobs passed, one Ubuntu job and Windows still in progress. Await exact-head completion.
- No merge/release; v0.34.0 remains HOLD. Remote Arc DESKTOP-AND1FUJ is offline; Desktop Commander has no connected device. No owner-profile host acceptance.

## 2026-12-01 — live checkpoint: #204 Windows policy-module fix under CI

**Canonical live state:** main `fae73b3027c7ac88d1386754093014c960e1b321`; `VERSION=0.33.1`; `NEXT_VERSION=0.34.0`. Live inventory: 176 branches, 59 open PRs, 11 open issues. Main CI [#46105318966](https://github.com/samjuniors/Orbit-Core/actions/runs/46105318966) passed 5/5. Published releases: v0.33.1 prerelease (2026-11-28), v0.33.0 prerelease, v0.30.0 latest stable. No v0.34.0 release.

### Windows PowerShell diagnosis

- Previous exact-head run [#46701497713](https://github.com/samjuniors/Orbit-Core/actions/runs/46701497713) failed the Windows Python 3.12 suite with eight Setup policy tests plus one Mark-of-the-Web baseline error.
- Failure-only diagnostics showed Windows PowerShell 5.1.26100.33822. Unqualified `Get-ExecutionPolicy` failed with `CouldNotAutoloadMatchingModule`; explicit `Import-Module Microsoft.PowerShell.Security -ErrorAction Stop` succeeded and returned MachinePolicy/UserPolicy=Undefined. This isolates the observed failure to implicit module loading; it does not show a Group Policy restriction.
- PR #204 now explicitly imports the in-box manifest under `$PSHOME\Modules\Microsoft.PowerShell.Security\Microsoft.PowerShell.Security.psd1` before checking MachinePolicy/UserPolicy. Missing/unloadable module remains fail-closed. No execution-policy setting is changed and no Group Policy override is used.
- Tests assert explicit import-before-query ordering and use the same in-box manifest for before/after policy snapshots. Failure-only diagnostics were narrowed to module-path context; runner identity, group membership and ACL output were removed.
- PR #204 current head: `6b090000cff3bc634f81eef8288bd174e183e198`; exact-head push [#46703217478](https://github.com/samjuniors/Orbit-Core/actions/runs/46703217478) was queued at the last check. Do not claim pass until all seven jobs finish.
- Previous head run [#46700139868](https://github.com/samjuniors/Orbit-Core/actions/runs/46700139868) passed Ubuntu Python 3.10–3.13 and both MCP stress jobs. Windows had 995 tests, 8 failures, 1 error, 44 skips; DPAPI/source-audit tests and the new TokenOwner policy tests passed. The remaining failures were the inherited Setup module-load tests.

### Stack and release posture

- #201 (Windows Setup), #202 (POSIX key publication), #203 (Windows mission mutex interoperability), and #204 (Windows DPAPI key storage) are a stacked draft sequence. #204's fix is downstream only so far; do not claim #201 is fixed until the minimal patch is backported and descendants are re-synchronized.
- PR #204 comments record the diagnosis and pending CI. PR #201 comment records the downstream fix without claiming it is backported.
- Open security issues #183, #184, #188 and #189 remain acceptance gates. DPAPI is CurrentUser/profile-bound; fresh-profile, second-user, roaming-profile recovery and independent security review are not verified. SQLite's own DB-open path remains outside #204.
- PR #193 documentation branch was at `92484a481c168dab6abf8dc6b04c3770bed9e6da`; its exact-head push/PR runs #46701833133/#46701843022 passed. This new documentation update will trigger new CI.
- No repository rulesets were returned; main branch-protection API access remains unavailable/403. Do not assume required-review or required-check enforcement.
- Orbit ChatGPT plugin connector is not exposed. GitHub and Notion integrations were used. No local Windows/Linux device or .orbit/SQLite inspection is available in this run; no signed-in owner-profile acceptance is claimed.

**Disposition:** v0.34.0 remains HOLD. Keep #191 and #200–#204 draft. No merge, install, release, deployment, paid spend or host permission change. Orbit Commander remains paused and untouched.


**Evidence snapshot only; not authorization to merge, install, or release.** This checkpoint supersedes earlier status claims where they conflict with the live API and exact-head workflow evidence.

### Canonical repository and release state
- Canonical repository: [samjuniors/Orbit-Core](https://github.com/samjuniors/Orbit-Core). Default branch `main` remains `fae73b3027c7ac88d1386754093014c960e1b321`; latest commit message merges PR #190. `VERSION=0.33.1`; `NEXT_VERSION=0.34.0`.
- Live inventory: 176 branches (100 on page 1 + 76 on page 2), 59 open PRs, and 11 open issues. The GitHub repository's `open_issues_count` includes PRs; do not present it as issue-only count.
- Main CI [#46105318966](https://github.com/samjuniors/Orbit-Core/actions/runs/46105318966) passed 5/5. Owner-only v0.33.1 publication workflow [#46117955017](https://github.com/samjuniors/Orbit-Core/actions/runs/46117955017) passed 2/2.
- [v0.33.1](https://github.com/samjuniors/Orbit-Core/releases/tag/v0.33.1) is the latest published prerelease (2026-11-28 06:44:29 UTC); [v0.30.0](https://github.com/samjuniors/Orbit-Core/releases/tag/v0.30.0) remains latest stable. No v0.34.0 release exists.
- Main remains unprotected; no repository rulesets were returned and branch-protection access previously returned 403. Do not assume required CI or human-review enforcement.
- v0.33.1 annotated tag object `6c2af9f0659c577850381e78bcbbc22c2a229c66` targets signed main commit `fae73b3...`, but GitHub reports the tag itself unsigned. Add signed annotated-tag verification to release acceptance.

### Documentation PR #193
- [Draft PR #193](https://github.com/samjuniors/Orbit-Core/pull/193), branch `docs/live-handoff-20261128`, current head at this checkpoint `06f16252f78241e71e7a98d803c7fc8bb0e4c604`.
- Exact-head push [#46553639875](https://github.com/samjuniors/Orbit-Core/actions/runs/46553639875) and PR [#46553642888](https://github.com/samjuniors/Orbit-Core/actions/runs/46553642888) both passed 5/5, including Windows Python 3.12.
- PR remains draft and has no submitted human review. This new checkpoint will create a new docs head; rerun exact-head push and PR CI before treating the new head as green.

### Integrated candidate and source-budget repair
- [Draft PR #191](https://github.com/samjuniors/Orbit-Core/pull/191), head `cdc764762c06774293dad5e8e341e79b4a632661`, base main. Exact-head [CI #46170262153](https://github.com/samjuniors/Orbit-Core/actions/runs/46170262153) passed 7/7. It remains a large 220-commit / 95-file candidate with 19 review threads total (7 resolved, 12 unresolved) and no independent human security approval. Keep draft.
- [Draft PR #194](https://github.com/samjuniors/Orbit-Core/pull/194), head `b87da46953c8d79b9f368ba1deeed2ddf5a13013`, based on #191. Exact-head [push CI #46289956270](https://github.com/samjuniors/Orbit-Core/actions/runs/46289956270) passed 7/7. It fixes aggregate source-audit byte accounting on POSIX and Windows, synchronizes the Claude Code runtime mirror, and makes candidate bundle rebuilding explicit while keeping default source-parity checks fail-closed.
- [Draft PR #195](https://github.com/samjuniors/Orbit-Core/pull/195), head `6b6c14fe8aaeef85d100d263d66c4ef8befbd638`, stacked on #194. Exact-head push [CI #46401277376](https://github.com/samjuniors/Orbit-Core/actions/runs/46401277376) passed 7/7. There is no PR-triggered run recorded for this head.

### Claude Code / Codex / Antigravity adoption evidence — PR #195
- Claude Code 2.1.332 / Opus 5.5 on Windows: the tested project-scoped default `UserPromptSubmit` router injected Orbit context for a multi-file request that did not name Orbit; the model then used `ToolSearch`, `orbit_project_resume`, `orbit_project_scan`, and a preview-only `orbit_task_plan(confirm_write=false)`. A one-step factual question bypassed Orbit. This is one tested scenario, not broad automatic-routing proof.
- Earlier instructions-only experiment: 0/6 multi-step runs called Orbit; the explicit `/orbit-core:orbit` command ran resume → scan → plan → implementation in 3/3 runs. The new hook is a stronger supported lever, but needs repeated acceptance and exact host/version evidence.
- Codex CLI 0.166.0 temporary headless attempt returned 401 Unauthorized; global Codex MCP still referenced v0.32.0. Do not claim v0.34 Codex adoption.
- Antigravity candidate multi-step headless execution remained blocked by host shell denial. One owner-approved candidate run invoked resume without a prompt, but instructions and multi-step execution are not fully verified. The temporary global MCP entry was removed and the config restored byte-identically.
- Provider-neutral automatic adoption is therefore NOT COMPLETE. Preserve host-native permissions and do not use dangerous permission bypasses.

### Windows security stack #200–#204 — exact-head CI is red
- [#200 POSIX mission-lock parent](https://github.com/samjuniors/Orbit-Core/pull/200) head `759009985eaef9f1c8afff0ed6d58d8a59c8fdb3`; exact-head CI [#46363709397](https://github.com/samjuniors/Orbit-Core/actions/runs/46363709397) passed 7/7.
- [#201 Windows Setup policy/interpreter discovery](https://github.com/samjuniors/Orbit-Core/pull/201) head `aebadd403d294282776965b03973a040e024f329`; exact-head push [#46409121637](https://github.com/samjuniors/Orbit-Core/actions/runs/46409121637) failed only on Windows Python 3.12 (971 tests, 8 failures, 1 error, 39 skips).
- [#202 POSIX source-key publication](https://github.com/samjuniors/Orbit-Core/pull/202) head `4dfa7be02f5530ae341f757fd4193853f7e8f6c0`; [#46414253527](https://github.com/samjuniors/Orbit-Core/actions/runs/46414253527) failed the Windows job (976 tests, 8 failures, 1 error, 44 skips).
- [#203 Windows mission mutex upgrade interoperability](https://github.com/samjuniors/Orbit-Core/pull/203) head `dd0011c4a6d6728f6f19d0b684225344b9a37cb2`; [#46414309504](https://github.com/samjuniors/Orbit-Core/actions/runs/46414309504) failed the Windows job (978 tests, 8 failures, 1 error, 44 skips).
- [#204 Windows CurrentUser DPAPI key storage](https://github.com/samjuniors/Orbit-Core/pull/204) current branch head `968c1cb48e31d5f537e689203e4b174769eaae21` includes a failure-only PowerShell diagnostic step and updated release-acceptance record; runtime/test fix remains `bef8e0431c6e78ec3eddc043faa74c9e6e1c36a4`. Code-head Windows result [#46700139868](https://github.com/samjuniors/Orbit-Core/actions/runs/46700139868): 995 tests, 8 failures, 1 error, 44 skips; the DPAPI key-storage/source-audit failures are gone and all four TokenOwner policy tests pass. All four Ubuntu jobs and both MCP stress jobs passed; Windows is the only failing job. Remaining failures are the inherited #201 PowerShell Get-ExecutionPolicy module-load tests. The new diagnostic prints PowerShell version, PSModulePath, module import error, identity and temp ACLs only after Windows test failure; it does not bypass policy. Exact-head push [#46701497713](https://github.com/samjuniors/Orbit-Core/actions/runs/46701497713) is queued. Direct TokenUser/TokenOwner telemetry is still uncollected. All four PRs remain open/draft/unmerged.

#### Failure group A — #201 PowerShell policy probe
- The same eight failures plus one error recur on #201, #202, #203 and #204. The bootstrap finds `Get-ExecutionPolicy` in `Microsoft.PowerShell.Security` but PowerShell cannot load the module (`CouldNotAutoloadMatchingModule`). The Mark-of-the-Web test's baseline `Get-ExecutionPolicy -List` command also exits 1.
- This blocks Python discovery before the launcher can test its normal selection behavior. Diagnose runner PowerShell version, `PSModulePath`, module manifest path and explicit `Import-Module Microsoft.PowerShell.Security -ErrorAction Stop` error. Do not skip policy verification or continue when policy cannot be established.
- Review notes were added to [#201](https://github.com/samjuniors/Orbit-Core/pull/201) and [#204](https://github.com/samjuniors/Orbit-Core/pull/204).

#### Failure group B — #204 DPAPI key path
- Four `test_windows_source_key` tests fail because `load_windows_key()` returns `None` for new-key creation, legacy migration, and both concurrent cases.
- `test_source_snapshot_key_persists_privately` errors on `len(None)`; confirmed source reconciliation returns `HOLD_SOURCE_SNAPSHOT_KEY_UNAVAILABLE`.
- The public loader catches `OSError`, `ValueError` and `ctypes.ArgumentError` and collapses them to `None`, hiding the failing predicate. A concrete static-review lead: `_validate_security` compares the object owner to `TOKEN_USER`, but Microsoft documents that new-object ownership follows the token's default owner SID (`TOKEN_OWNER`), which can differ; the owner implicitly has `WRITE_DAC` ([owner semantics](https://learn.microsoft.com/en-us/windows/win32/secauthz/owner-of-a-new-object), [TOKEN_OWNER](https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-token_owner)). An elevated runner may therefore create objects owned by BUILTIN\\Administrators and be rejected. This is not yet confirmed runner telemetry. Capture TokenUser, TokenOwner, actual parent/DB owner and DACL. If confirmed, accept only explicitly trusted TokenOwner SIDs and retain the full DACL check; do not accept arbitrary group owners or weaken fail-closed behavior. Review comment: [#7318766482](https://github.com/samjuniors/Orbit-Core/pull/204#issuecomment-7318766482); issue #184 comment [#7318785139](https://github.com/samjuniors/Orbit-Core/issues/184#issuecomment-7318785139).
- Do not weaken fail-closed filesystem/DACL checks speculatively. Add a hosted-runner security-descriptor test and verify token-user versus token-owner behavior if the runner is elevated.
- #204 comment [#7318597452](https://github.com/samjuniors/Orbit-Core/pull/204#issuecomment-7318597452) records exact-head evidence and the diagnostic plan.

### Reliability and remaining security gates
- [Issue #188](https://github.com/samjuniors/Orbit-Core/issues/188) remains open. Earlier downloaded stress artifacts verified 400 iterations / 1,600 child processes on Python 3.10/3.13 without nonzero exits or crash markers; this does not identify the original native crash root cause.
- Issues #183 (project-boundary filesystem safety), #184 (snapshot-key storage/privacy), #185 (bounded mission supervisor), and #189 (mission lock parent/namespace) remain open. CI is not independent security approval.
- Remote Arc DESKTOP-AND1FUJ remains offline; no local Windows execution, fresh-profile/second-user acceptance, `.orbit` or SQLite inspection was available in this checkpoint.
- Orbit ChatGPT plugin connector is not exposed in available integrations; GitHub and Notion were used. No local clone/test runner was available. No merge, v0.34 publication, installation, deployment, paid API spend or host permission change occurred. Orbit Commander remains paused and untouched.

### Next safe order
1. Fix #201's PowerShell security-module loading while preserving fail-closed Group Policy behavior.
2. Add sanitized test diagnostics to the Windows key loader and resolve the #204 key creation/migration failure without weakening ACL or path guarantees.
3. Rerun the complete seven-job matrix on the latest #204 combined head; do not reuse predecessor results.
4. Complete independent security review of #183/#184/#189 and #191's unresolved threads.
5. Finish repeated owner-profile acceptance for Claude Code, Codex and Antigravity.
6. Keep v0.34.0 on HOLD until exact-head CI, package parity, security review, compatibility, host acceptance and owner go/no-go are complete.

## 2026-11-29 06:06 IST — live revalidation

**Evidence snapshot only; not authorization to merge, install, or release.**

### Main and release state
- Canonical `main`: `fae73b3027c7ac88d1386754093014c960e1b321` (merge of PR #190). `VERSION=0.33.1`; `NEXT_VERSION=0.34.0`.
- Main CI [#46105318966](https://github.com/samjuniors/Orbit-Core/actions/runs/46105318966) passed 5/5.
- [v0.33.1](https://github.com/samjuniors/Orbit-Core/releases/tag/v0.33.1) was published as a prerelease on 2026-11-28 06:44:29 UTC; owner-only workflow [#46117955017](https://github.com/samjuniors/Orbit-Core/actions/runs/46117955017) passed 2/2. v0.30.0 remains latest stable. v0.34.0 is not published.
- Main remains unprotected; no rulesets were returned and the branch-protection API previously returned 403. Do not assume required CI or human-review enforcement.

### Integrated v0.34 candidate — PR #191
- [Draft PR #191](https://github.com/samjuniors/Orbit-Core/pull/191), branch `claude/funny-bell-sxccz9`, head `cdc764762c06774293dad5e8e341e79b4a632661`, based on main.
- Exact-head CI [#46170262153](https://github.com/samjuniors/Orbit-Core/actions/runs/46170262153) passed 7/7: Ubuntu Python 3.10–3.13, Windows Python 3.12, and MCP stress on Python 3.10/3.13.
- Integrated candidate: 59 MCP tools; combines project intelligence, locator-only security finding references, resource-first specialists, skill lifecycle, Team Builder routing, filesystem adapters, optional Claude lifecycle hooks and a foreground sequential Codex mission supervisor.
- It remains OPEN / DRAFT with 12 unresolved of 19 total review threads (7 resolved). Reviews inspected are automated CodeRabbit/Codex comments and owner comments; no human security approval is recorded. No signed-in Claude Code, Codex or Antigravity owner-profile acceptance is recorded.
- Candidate artifact [#15273656708](https://github.com/samjuniors/Orbit-Core/actions/runs/46170262153) contains Claude Desktop MCPB, Universal Setup, Antigravity plugin and Plugin Suite; all four SHA-256 sidecars were checked against payloads. These are unpublished candidate artifacts, not a v0.34 release.
- #183 is partly addressed in the candidate with volume serial + 128-bit `FILE_ID_INFO` identity and fail-closed behavior when unavailable. Windows descendant operations still open by pathname and then verify final path; do not call this fully handle-relative or security-accepted.
- #184's locator-only `evidence_ref_sha256` is integrated in the candidate. It is not merged to main.
- #189's candidate design uses a Windows global named mutex and a per-user POSIX lock directory with pinned descriptor/flock. Namespace/DACL, owner, temp-directory trust and cross-user/session behavior still need independent review; issue remains open.
- The candidate includes updater cancellation and bounded shutdown/join hardening for #188. This is implementation/CI evidence, not a confirmed explanation of the original native crash.

### PR #192 — source-audit aggregate byte budget
- [Draft PR #192](https://github.com/samjuniors/Orbit-Core/pull/192), head `538807a31cd274da1b3e8bf0c586900adc2288d9`, based on older candidate `a306a3025288b6a625e6ef15acf873b2a8ddeaec`, diverged from current #191 head `cdc7647`.
- Exact-head CI [#46169632228](https://github.com/samjuniors/Orbit-Core/actions/runs/46169632228): five unit-matrix jobs fail before tests because strict parity detects a stale v0.34.0 Claude MCPB; two MCP stress jobs pass.
- Review found the patch updates the POSIX read loop only, while the regression test is Windows-specific and the Windows scan loop remains unchanged. Fix both platform implementations/tests, rebuild the MCPB from exact source, reconcile onto current #191 and rerun CI. Never bypass strict parity.

### Documentation PR #193
- [Draft PR #193](https://github.com/samjuniors/Orbit-Core/pull/193), branch `docs/live-handoff-20261128`, latest documentation commit `d9e846a4f43b0dc20b459406d68e428c81fdf72f`.
- Exact-head push [#46171124858](https://github.com/samjuniors/Orbit-Core/actions/runs/46171124858) and PR [#46171129608](https://github.com/samjuniors/Orbit-Core/actions/runs/46171129608) both passed 5/5, including Windows Python 3.12. Docs-only; remains draft pending human documentation review.

### Reliability, environment and next actions
- [Issue #188](https://github.com/samjuniors/Orbit-Core/issues/188): independently inspected stress artifacts show 400 iterations / 1,600 MCP child processes across Python 3.10/3.13 with no failures or faulthandler reports. This does not identify the earlier native crash root cause; keep open for lifecycle review and recurrence monitoring.
- [Issue #189](https://github.com/samjuniors/Orbit-Core/issues/189) remains open pending independent lock threat-model and adversarial acceptance. #183/#184 are represented in #191 but are not closed/merged.
- Remote Arc DESKTOP-AND1FUJ is offline (last seen 2026-11-27 11:51:32 UTC). No local Windows tests, signed-in host acceptance, `.orbit` or SQLite inspection occurred. The Orbit ChatGPT plugin connector is not exposed; GitHub and Notion integrations were used. Container Git clone previously failed DNS resolution.
- Next: (1) repair #192 on Windows and POSIX, rebuild MCPB and pass strict parity; (2) resolve #191's 19 review threads and obtain independent human security review; (3) decide/validate Windows descendant-open threat model and NTFS/ReFS/SMB support; (4) review #189 lock namespace/DACL and POSIX parent trust; (5) retain #188 diagnostics and monitor recurrence; (6) complete signed-in host acceptance; (7) configure main branch protection.
- Keep v0.34.0 on HOLD. No v0.34 merge, publication, deployment or paid spend occurred. Orbit Commander remains paused and untouched.

---

# Orbit Core — cross-agent continuity and handoff

**Status:** maintained handoff contract plus a dated engineering snapshot, **not** authorization to merge, install, or release.
**Last reviewed:** 2026-11-28 (Asia/Kolkata).
**Project:** [samjuniors/Orbit-Core](https://github.com/samjuniors/Orbit-Core). The historic Orbit-Core-MCP URL redirects to this repository.
**Applies to:** ChatGPT, Claude Code, Codex, Antigravity and other authorized coding hosts. **Not** the separate Orbit Commander project (paused by owner).

## 2026-11-28 22:53 IST — live revalidation (supersedes the earlier 17:15 UTC snapshot)

**Status:** evidence snapshot only; not authorization to merge or publish.

### GitHub and release truth

- Canonical `main`: `fae73b3027c7ac88d1386754093014c960e1b321`, signed merge commit for PR #190. `VERSION=0.33.1`; `NEXT_VERSION=0.34.0`.
- Main CI [#46105318966](https://github.com/samjuniors/Orbit-Core/actions/runs/46105318966) passed 5/5. Owner-only publication workflow [#46117955017](https://github.com/samjuniors/Orbit-Core/actions/runs/46117955017) passed both jobs.
- [v0.33.1](https://github.com/samjuniors/Orbit-Core/releases/tag/v0.33.1) is now published as a prerelease (2026-11-28 06:44:29 UTC; four packages and four SHA-256 sidecars). [v0.30.0](https://github.com/samjuniors/Orbit-Core/releases/tag/v0.30.0) remains the latest stable release. v0.34.0 is not published.
- Live inventory: 164 branches (100 + 64 across two API pages), 48 open PRs and 11 open issues. GitHub's `open_issues_count=59` includes the 48 PRs.
- Main is explicitly `protected=false`; the branch-protection endpoint returned 403 and the repository rulesets endpoint returned an empty list. Required CI/review enforcement is not configured or verified.

### Integrated v0.34 candidate — draft PR #191

- [PR #191](https://github.com/samjuniors/Orbit-Core/pull/191), branch `claude/funny-bell-sxccz9`, head `cdc764762c06774293dad5e8e341e79b4a632661`, base main `fae73b3027c7ac88d1386754093014c960e1b321`.
- Exact-head [CI #46170262153](https://github.com/samjuniors/Orbit-Core/actions/runs/46170262153) passed all 7 jobs: Ubuntu Python 3.10–3.13, Windows Python 3.12, and MCP subprocess stress on Python 3.10/3.13.
- The integrated candidate includes the bounded foreground Codex mission supervisor, context-aware project intelligence, filesystem adapters, locator-only security finding references, resource-first specialists, skill lifecycle, Team Builder routing and optional Claude lifecycle hooks (59 MCP tools).
- It remains OPEN / DRAFT with 12 unresolved of 19 total review threads (7 resolved). Automated CodeRabbit/Codex review submissions are comments, not human security approval. No signed-in Claude Code/Codex/Antigravity owner-profile acceptance is recorded.
- The 2026-11-28 independent static review was answered in [comment #7242987444](https://github.com/samjuniors/Orbit-Core/pull/191#issuecomment-7242987444): author reports fixes and regression tests for mission handoff binding, task/revision-bound rework, stop/relaunch behavior, status CLI exit, updater shutdown synchronization and run-bound REWORK evidence. These changes were not independently executed in this run.
- Windows descendant reads/creates still use path-based opens followed by a handle final-path comparison before returning the handle; this is not equivalent to opening every descendant relative to a held directory handle. Keep this security design question open for explicit threat-model review and supported-filesystem acceptance. Do not describe Windows traversal as fully handle-relative.
- Latest CI produced candidate artifact [run #46170262153](https://github.com/samjuniors/Orbit-Core/actions/runs/46170262153), artifact `15273656708`. I inspected the ZIP: it contains the v0.34.0 Claude MCPB, Universal Setup, Antigravity plugin and Plugin Suite plus four sidecars; all four SHA-256 sidecars match their payloads. This is an unpublished candidate artifact, not a release.

### Source-audit byte-budget follow-up — draft PR #192

- [PR #192](https://github.com/samjuniors/Orbit-Core/pull/192), head `538807a31cd274da1b3e8bf0c586900adc2288d9`, is stacked on the older candidate commit `a306a3025288b6a625e6ef15acf873b2a8ddeaec). The current PR #191 head is four commits ahead of that base; comparing #192 to #191 shows the branches diverged. Rebase/reconcile before treating #192 as part of the integrated candidate.
- Exact-head [CI #46169632228](https://github.com/samjuniors/Orbit-Core/actions/runs/46169632228): all five unit-matrix jobs stop before tests at `prepare_release_candidate.py` with `Desktop bundle runtime source differs from checkout`; both stress jobs pass. Do not bypass strict MCPB/source parity.
- Additional review comment [#7243062750](https://github.com/samjuniors/Orbit-Core/pull/192#issuecomment-7243062750): the patch changes the POSIX read loop, but leaves the Windows loop unchanged; the new test is Windows-only (`skipUnless(_WINDOWS_SAFE_RELATIVE_SCAN)`). On Windows, invalid UTF-8 files still do not consume `total_bytes`, and reads are not capped by the remaining aggregate budget after the pre-read `fstat`. Fix both platform paths or split the regression tests appropriately, then rebuild the MCPB from exact source and rerun the full matrix.
- No local build/test environment was available, so no source change or package rebuild was attempted.

### MCP subprocess reliability issue #188

- I independently downloaded and parsed stress artifacts `15273153857` (Python 3.10) and `15273153875` (Python 3.13) from run #46170262153. Each contains 200 logs: 100 update-check enabled + 100 disabled. All 200 test invocations per interpreter returned 0; all 800 MCP child-process return codes per interpreter were 0; no nonzero child return or faulthandler report was found.
- Total verified sample: 400 iterations / 1,600 MCP child processes, all clean. This does not identify the earlier native crash root cause or prove a rare race impossible. [Issue #188](https://github.com/samjuniors/Orbit-Core/issues/188) remains open for lifecycle review and recurrence monitoring; an evidence comment was added.

### Current documentation PR and environment

- [PR #193](https://github.com/samjuniors/Orbit-Core/pull/193), branch `docs/live-handoff-20261128`, is the current documentation-only handoff against main. Its prior exact-head CI [#46169962994](https://github.com/samjuniors/Orbit-Core/actions/runs/46169962994) passed 5/5; this commit refreshes its snapshot. It remains draft pending human documentation review.
- Older PR #178 remains open/draft; PR #193 is the current live handoff branch.
- Remote Arc `DESKTOP-AND1FUJ` is offline. `fleet_sync_workspace` returned “No online Fleet device satisfies the required tools, device permissions, platform, and workspace.” A container Git clone also failed DNS resolution. Only downloaded CI artifacts were inspected; no local repository tests, Windows adversarial tests, `.orbit` or SQLite inspection occurred.
- Orbit ChatGPT plugin connector is not exposed. GitHub and Notion integrations were used.
- Orbit Commander remains paused and untouched. No paid API spend, deployment, installation, merge or v0.34 publication occurred.

### Next safe actions

1. Fix the Windows aggregate-byte accounting and correct/split the PR #192 regression test; rebuild the MCPB from exact source and prove source/package parity.
2. Reconcile PR #192 onto the current PR #191 head, then run exact-head Linux/Windows CI.
3. Resolve the 19 PR #191 review threads; obtain independent human security review and explicit owner acceptance of the Windows post-open final-path-check threat model versus native handle-relative opens.
4. Refresh the v0.34 acceptance and security packet to exact head `cdc7647`, including remaining host and filesystem limitations.
5. Keep v0.34.0 on HOLD until CI, package parity, security review, owner-profile host acceptance and release evidence all pass.
6. Keep #188 open despite clean stress sampling; monitor for recurrence and preserve native crash diagnostics.

## 2026-11-28 — live repository reconciliation (supersedes older snapshots)

- **Canonical main:** `fae73b3027c7ac88d1386754093014c960e1b321`. `VERSION=0.33.1`; `NEXT_VERSION=0.34.0`.
- **Published releases:** [v0.33.1](https://github.com/samjuniors/Orbit-Core/releases/tag/v0.33.1) was published as a prerelease on 2026-11-28 06:44:29 UTC with four packages and four SHA-256 sidecars. [v0.30.0](https://github.com/samjuniors/Orbit-Core/releases/tag/v0.30.0) remains the latest stable-channel release. v0.34.0 is not published.
- **Main verification:** [CI #46105318966](https://github.com/samjuniors/Orbit-Core/actions/runs/46105318966) passed all five Linux/Windows test jobs. The owner-only v0.33.1 release workflow [#46117955017](https://github.com/samjuniors/Orbit-Core/actions/runs/46117955017) passed both authorization and publish jobs.
- **Integrated v0.34 candidate:** [draft PR #191](https://github.com/samjuniors/Orbit-Core/pull/191), branch `claude/funny-bell-sxccz9`, current head `a306a3025288b6a625e6ef15acf873b2a8ddeaec`, based on current main. It integrates context-aware project intelligence, filesystem adapters, the cybersecurity planner, Team Builder/skill/specialist work and the bounded mission supervisor. It changes 95 files and remains a broad release candidate, not a reviewed release. Exact-head [CI #46150444393](https://github.com/samjuniors/Orbit-Core/actions/runs/46150444393) passed seven jobs: Linux Python 3.10–3.13, Windows Python 3.12, and MCP subprocess stress on Python 3.10/3.13. This is CI evidence, not native IDE acceptance.
- **Focused follow-up:** [draft PR #192](https://github.com/samjuniors/Orbit-Core/pull/192), branch `fix/v034-source-audit-byte-budget-20261128`, is stacked on #191 at `d66da6940771506b99e8987d94ba07e9221a764b`. It charges unreadable source bytes to the aggregate budget, bounds reads by remaining bytes and corrects `source_contents_read`; PR #192 is stacked on #191 at head `538807a31cd274da1b3e8bf0c586900adc2288d9`. Its first CI run failed because the canonical runtime differed from the Claude plugin mirror; that text mirror is now byte-identical. The second exact-head run [#46169632228](https://github.com/samjuniors/Orbit-Core/actions/runs/46169632228) still fails the five test-matrix jobs before tests because the checked-in `ORBIT-Claude-Desktop-v0.34.0.mcpb` binary contains the old runtime. The two stress jobs were still running. The MCPB must be rebuilt from exact source and committed; no local build environment is available because the paired device is offline. Do not bypass strict package parity. No local test run was possible.
- **Current release disposition:** v0.34.0 remains HOLD. No human security review or signed-in Claude Code/Codex/Antigravity acceptance is recorded. Automated CodeRabbit/Codex review comments are not human approval. The v0.34 acceptance record and security packet in #191 need refresh to its exact current head.
- **Current exact-head static review blockers on #191:** Windows descendant operations still open by path after directory pinning; mission completion can rely on task status without a run-bound source handoff; rework feedback is not bound to the task key/revision claimed by the runner; a verified stop can be followed by another launch while the charter remains active; the local `status` CLI result lacks the top-level field read by its exit path; updater shutdown can block acquiring a lock held across cache I/O; and REWORK evidence is not bound to the local runner `run_id`. The source-audit byte-budget issue is isolated in #192. See the current [PR #191 review note](https://github.com/samjuniors/Orbit-Core/pull/191#issuecomment-7242837087).
- **Reliability:** issue [#188](https://github.com/samjuniors/Orbit-Core/issues/188) remains open. The enabled/disabled comparison passed 400 iterations / 1,600 MCP child-process exits, and updater lifecycle hardening is in #191, but the original native crash root cause is still unknown. Do not close #188 on clean sampling alone.
- **Security tracking:** [#183](https://github.com/samjuniors/Orbit-Core/issues/183), [#184](https://github.com/samjuniors/Orbit-Core/issues/184), [#185](https://github.com/samjuniors/Orbit-Core/issues/185), [#188](https://github.com/samjuniors/Orbit-Core/issues/188), and [#189](https://github.com/samjuniors/Orbit-Core/issues/189) remain open. Do not infer closure from changes present in an unmerged candidate.
- **Execution limits:** the paired Remote Arc device is offline; `fleet_sync_workspace` returned “No online Fleet device satisfies the required tools, device permissions, platform, and workspace.” No local `.orbit` or SQLite state was inspected. The Orbit ChatGPT plugin connector is not exposed; GitHub and Notion integrations were used. Repository rulesets returned empty and the branch-protection API returned 403, so enforcement is unverified.
- Keep the separate Orbit Commander project paused. No v0.34 merge/release, installation, deployment, paid API usage, or host-configuration change was performed.

### Next actions

1. Resolve the exact-head #191 filesystem, mission, CLI and updater findings; update its acceptance record and integrated security-review packet.
2. Let #192 CI finish and independently review its aggregate-byte-budget regression.
3. Validate the Windows adapter on native supported filesystems (including ReFS/network-share qualification) and verify real signed-in host behavior.
4. Continue #188 only with root-cause evidence or sustained recurrence monitoring; do not turn a passing rerun into a fix claim.
5. Obtain independent human security review and owner acceptance before merging or publishing v0.34.0.


## 2026-11-22 — documentation merge and release disposition

- [PR #148](https://github.com/samjuniors/Orbit-Core/pull/148) is **MERGED** to `main` at [`2a11fd37b171fa2701e5c4d926b941f6b4f65332`](https://github.com/samjuniors/Orbit-Core/commit/2a11fd37b171fa2701e5c4d926b941f6b4f65332). Six documentation paths from this handoff are now on main. Exact PR-head CI #44903594241 completed success; separate push CI on the merge commit was not confirmed.
- Main `VERSION` remains `0.32.0`. **No new release was created.** v0.33.0 remains a separate unmerged candidate stacked on #133; its existing acceptance record continues to report owner-profile native delivery NOT VERIFIED, host-enforced timed permission expiry/active revocation BLOCKED, and independent review/owner release gates outstanding. Do not publish based on the documentation PR's CI.
- **Release trigger policy is branch-specific (verified 2026-11-22):** current `main` supports manual `workflow_dispatch` from `main` (default `prerelease`; `stable` only by explicit manual selection) and matching version-tag pushes (prerelease only, pointing to a commit already contained in `main`). The v0.33 candidate branch intentionally hardens this to **owner-only manual `workflow_dispatch` from `main`**; the no-write authorization job checks both original and triggering actors against `github.repository_owner`, and the publish job grants `contents: write` only after that gate. Its `.github/workflows/release.yml` and `docs/RELEASE-PROCESS.md` agree, and a tag push alone is not a publication path. Do not transfer main's tag-trigger behavior into the candidate. After v0.33 is merged, revalidate the new main workflow and update this note. All publication remains subject to release readiness and separate explicit owner approval.
- Notion project hub updated with the merge SHA, release HOLD, and this workflow discrepancy. Local PC `.orbit`/SQLite remains unverified; Remote Arc was offline at the last check.

## 1. Source of truth and handoff limits

| Source | Owns | Never assume |
| --- | --- | --- |
| GitHub | Exact implementation, branch/commit, open PRs/issues, CI, acceptance evidence, release tags/assets | An unmerged PR is installed; green CI means host/release approval |
| [Orbit Core Notion decisions hub](https://app.notion.com/p/4074f681d48881a7a407c3bdc2054409) | Product intent, decisions, rationale, research, approved priorities | A Notion proposal is implemented or released |
| Local project SQLite and ignored .orbit directory | Project-specific tasks, checkpoints, revisions, recovery and host-operational state | The database or local files automatically follow a Git clone, another computer, or another AI session |

Provider switching transfers **explicit records and source evidence**, not hidden conversations, model context, credentials, host permissions, in-memory processes or uncommitted work. A new agent **must verify actual state**, not silently replay actions. Private/local databases stay local; use the existing Orbit project scan/resume/task/checkpoint MCP tools when the authorized host exposes them. Never upload SQLite/WAL, approval tokens, private host settings, log secrets or unrelated project memory to Git/Notion.

**Agent reading order:** [AGENTS.md](../AGENTS.md) → this document → relevant task branch and PR → relevant code/tests → [Notion decisions hub](https://app.notion.com/p/4074f681d48881a7a407c3bdc2054409). For releases, [RELEASE-PROCESS.md](RELEASE-PROCESS.md) and the exact version acceptance document are mandatory. For Claude Code, [CLAUDE.md](../CLAUDE.md) is a short entry point, **not** another source of truth.

## 2. Dated active engineering snapshot — 2026-11-21

This is a **historical checkpoint**. Before work resumes, inspect the current head, base, status and reviews of each named PR, the latest GitHub Releases page, exact-head CI and the most recent Notion decision. Do not promote this snapshot into evidence of present-day test success.

| Track | State and action |
| --- | --- |
| Published release | [v0.32.0 prerelease](https://github.com/samjuniors/Orbit-Core/releases/tag/v0.32.0) is the published installation baseline, with 57 reported MCP tools in prior acceptance. Main's VERSION was 0.32.0 when read for this checkpoint. Recheck releases before version operations. |
| Candidate v0.33 | [Integration draft #133](https://github.com/samjuniors/Orbit-Core/pull/133) → stacked [candidate draft #135](https://github.com/samjuniors/Orbit-Core/pull/135), branch `release/v0.33.0-candidate-20261118`. Its own [release acceptance matrix](https://github.com/samjuniors/Orbit-Core/blob/release/v0.33.0-candidate-20261118/docs/RELEASE-ACCEPTANCE-v0.33.0.md) is authoritative for exact tests, hosts and evidence. **UNMERGED / UNPUBLISHED / RELEASE HOLD.** |
| Candidate last observed | PR #135 reports checkpoint [4e20b04c](https://github.com/samjuniors/Orbit-Core/commit/4e20b04c034a26069d9e6f7236d7973c2e9a0bcd) with [CI run #44901076599](https://github.com/samjuniors/Orbit-Core/actions/runs/44901076599) PASS 5/5 after a rerun of Ubuntu 3.10; the prior signal-11 MCP subprocess failure has **unverified cause**. The PR describes disposable host child delivery/lead review as scoped PASS, but owner-profile inherited delivery and historical settings change as NOT VERIFIED, and timed permission expiry/active revocation as BLOCKED. This is **not** a claim that the current PR head equals that SHA. |
| RAD layered defense | [Issue #138](https://github.com/samjuniors/Orbit-Core/issues/138) OPEN; security drafts [#136](https://github.com/samjuniors/Orbit-Core/pull/136), [#137](https://github.com/samjuniors/Orbit-Core/pull/137), [#139](https://github.com/samjuniors/Orbit-Core/pull/139), [#140](https://github.com/samjuniors/Orbit-Core/pull/140), [#143](https://github.com/samjuniors/Orbit-Core/pull/143)–[#147](https://github.com/samjuniors/Orbit-Core/pull/147) are **separate and draft**. #146 is synthetic, bounded static HTTP snapshot research; #147 proposes package exclusion of experimental prototypes. Neither is proof of production OS isolation or live application browser security. Do **not** automatically fold these into #135. |
| Other independent work | [Adaptive-routing draft #141](https://github.com/samjuniors/Orbit-Core/pull/141) and other older draft PRs remain independent. Inspect each before claiming it is superseded or complete. |
| Owner constraints | **No merge, tag, publication, installation, credential changes, OS security profile changes or release approval** granted by this handoff request. Orbit Commander remains paused; do not resume it under Orbit Core. |

**Next recommended bounded task:** read #135's actual current head and [acceptance matrix](https://github.com/samjuniors/Orbit-Core/blob/release/v0.33.0-candidate-20261118/docs/RELEASE-ACCEPTANCE-v0.33.0.md); reconcile its open gates with #133, Notion and the current host capabilities. Prioritize reproducible intermittent CI diagnostics and remaining host/release blockers **without weakening fail-closed policy**. Advance only work approved in the current task; do not silently cross from documentation/analysis to release operations.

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


## 2026-11-29 22:47 IST — source-audit byte-budget follow-up

- Live main remains `fae73b3027c7ac88d1386754093014c960e1b321`; `VERSION=0.33.1`, `NEXT_VERSION=0.34.0`. Main CI [#46105318966](https://github.com/samjuniors/Orbit-Core/actions/runs/46105318966) passed 5/5. Published prerelease [v0.33.1](https://github.com/samjuniors/Orbit-Core/releases/tag/v0.33.1); latest stable remains v0.30.0. No v0.34.0 release.
- Current integrated candidate remains draft [PR #191](https://github.com/samjuniors/Orbit-Core/pull/191), head `cdc764762c06774293dad5e8e341e79b4a632661`, based on main. Exact-head CI [#46170262153](https://github.com/samjuniors/Orbit-Core/actions/runs/46170262153) passed 7/7. Nineteen review threads remain unresolved; no independent human security approval or signed-in Claude Code/Codex/Antigravity acceptance.
- New focused draft [PR #194](https://github.com/samjuniors/Orbit-Core/pull/194), branch `fix/v034-source-audit-budget-20261129`, is based on current #191 head. Current head `c7b0abf3bd897c234c9ea64fd17a7a9a34f2f835`; 7 commits / 5 files. It bounds source reads by remaining aggregate bytes on POSIX and Windows, charges bytes immediately (including invalid UTF-8 and unstable reads), reports `source_contents_read` from actual bytes, and adds a cross-platform invalid-UTF-8 budget regression.
- PR #194 also adds an explicit `--rebuild-content-drift` option to `prepare_release_candidate.py`, preserves default fail-closed behavior, adds a regression proving the flag is required and prior immutable bundles remain unchanged, and invokes the explicit option in CI so the unpublished current-version MCPB is regenerated from canonical source before strict parity checks.
- Exact-head CI [#46289349595](https://github.com/samjuniors/Orbit-Core/actions/runs/46289349595) is queued at the current head. Superseded run [#46289283414](https://github.com/samjuniors/Orbit-Core/actions/runs/46289283414) generated the candidate bundle and passed release-readiness, then failed Python compilation because the new test had an invalid doubled line-continuation. That syntax was corrected in the current head; do not count the superseded failure as current-head verification.
- Older PR #192 remains open but is superseded by #194: it is based on stale candidate `a306a30`, has a platform/test mismatch and failed strict MCPB parity. Keep it open until #194 passes, then close with a cross-reference.
- Python primary source: [Python 3.13 `io` documentation](https://docs.python.org/3.13/library/io.html) defines bounded `read(size)` semantics; Orbit must charge actual bytes returned, not successful decode/file count, and tests should assert the observed byte count. This supports the implementation rationale, not a test result.
- Remote Arc DESKTOP-AND1FUJ remains offline (last seen 2026-11-27 11:51 UTC); container Git clone still fails DNS. No local tests, Windows adversarial tests, .orbit/SQLite inspection or signed-in host acceptance occurred. Orbit ChatGPT plugin connector is not exposed; GitHub and Notion integrations were used.
- No merge, install, deployment, paid API spend or v0.34 publication. Main remains unprotected with no rulesets returned; branch-protection API 403. Keep v0.34.0 on HOLD and Orbit Commander paused.


## 2026-11-29 23:00 IST — PR #194 integration correction

- Current [PR #194](https://github.com/samjuniors/Orbit-Core/pull/194) head is `0888b5b587eb73fd6680296aef3d4f3ee7491cfe` (8 commits / 6 files), based on PR #191 head `cdc7647`.
- In addition to POSIX/Windows aggregate byte accounting, the branch now synchronizes `plugins/claude-code/orbit-core/runtime/orbit_source_audit.py` to the exact canonical source blob. The explicit `--rebuild-content-drift` candidate-preparation option remains default-off and is passed explicitly by CI.
- Exact-head run [#46289548717](https://github.com/samjuniors/Orbit-Core/actions/runs/46289548717): all four Ubuntu matrix jobs passed; the Python 3.12 log confirms the new invalid-UTF-8 budget regression passed and reports 941 tests / 23 skips. Windows Python 3.12 and both MCP stress jobs were still in progress at this snapshot; do not claim 7/7.
- Superseded run [#46289349595](https://github.com/samjuniors/Orbit-Core/actions/runs/46289349595) failed one Claude Code plugin parity test because the packaged snapshot lagged canonical source. The current head synchronizes that snapshot; exact-head CI must confirm the correction.
- Superseded run [#46289283414](https://github.com/samjuniors/Orbit-Core/actions/runs/46289283414) failed compileall due the new test's invalid doubled line-continuation; fixed before the current head.
- PR #193's documentation head is `7a5bb065d679e554500f7ace1e6fd1d7c27750ff`; its latest run [#46289421594](https://github.com/samjuniors/Orbit-Core/actions/runs/46289421594) has four Ubuntu jobs passed and Windows Python 3.12 still in progress.
- Keep PRs #191, #193 and #194 draft. No merge, v0.34.0 publication, install, deployment or host permission change.


## 2026-11-29 23:04 IST — release workflow parity and current source-audit PR

- Current [PR #194](https://github.com/samjuniors/Orbit-Core/pull/194) head `b87da46953c8d79b9f368ba1deeed2ddf5a13013` (11 commits / 9 files), based on PR #191 head `cdc7647`.
- The current fix caps aggregate source reads on POSIX/Windows, charges invalid UTF-8/unstable bytes, synchronizes the Claude Code runtime snapshot, and adds cross-platform regression coverage.
- Candidate packaging now uses explicit `--rebuild-content-drift` in CI, manual release and exact-tag recovery workflows. The preparer remains fail-closed by default; tests verify explicit opt-in and prior immutable bundle preservation.
- Exact-head CI [#46289956270](https://github.com/samjuniors/Orbit-Core/actions/runs/46289956270) is queued. Previous head #0888 run #46289548717 had 4 Ubuntu matrix jobs + 2 MCP stress jobs passing; Windows Python 3.12 was still in progress at last check. Python 3.12 logged 941 tests / 23 skips, including the new invalid-UTF-8 budget regression.
- Stress artifacts for Python 3.10 and 3.13 were downloaded and inspected: 100 updater-enabled + 100 updater-disabled iterations per version, four MCP child processes each; all 1,600 child processes and 400 parent invocations returned 0. Evidence is recorded in [issue #188 comment #7259719587](https://github.com/samjuniors/Orbit-Core/issues/188#issuecomment-7259719587); root cause remains unproven.
- PR #193 current documentation head is `bc10b4d8d0c82fdc6f64c39601af35449a663e8b`; its exact-head CI [#46289748202](https://github.com/samjuniors/Orbit-Core/actions/runs/46289748202) is still running at this snapshot. Prior docs head `7a5bb06` passed 5/5.
- Keep #191, #193 and #194 draft. No merge, v0.34.0 publication, installation, deployment or host permission change.


## 2026-11-30 06:57 IST — exact-head revalidation

**Evidence snapshot only; not authorization to merge, install or release.**

### Main and release
- Main: `fae73b3027c7ac88d1386754093014c960e1b321`; `VERSION=0.33.1`, `NEXT_VERSION=0.34.0`.
- [v0.33.1](https://github.com/samjuniors/Orbit-Core/releases/tag/v0.33.1) remains the latest prerelease; v0.30.0 remains latest stable. No v0.34.0 release exists.
- Main reports `protected=false`, protection disabled and required checks enforcement off. No rulesets were returned in the previous governance read; branch-protection administration read returned 403.

### PR #194 — source-audit byte budget and reproducible packaging
- [Draft PR #194](https://github.com/samjuniors/Orbit-Core/pull/194), branch `fix/v034-source-audit-budget-20261129`, head `b87da46953c8d79b9f368ba1deeed2ddf5a13013`, 11 commits / 9 files, based on #191 head `cdc764762c06774293dad5e8e341e79b4a632661`.
- Exact-head [CI #46289956270](https://github.com/samjuniors/Orbit-Core/actions/runs/46289956270) completed **7/7 PASS**: Ubuntu Python 3.10–3.13, Windows Python 3.12, MCP stress Python 3.10 and 3.13.
- Windows job ran 942 tests / 37 skips. The four Ubuntu jobs ran 942 tests / 23 skips in the recorded nightly output. Both stress jobs report 200/200 iterations passed (100 update-check enabled + 100 disabled per Python version), four child processes per iteration: 400 iterations / 1,600 child processes total, all successful in this sample.
- POSIX and Windows source-audit reads are capped by remaining aggregate bytes; actual bytes are charged immediately including invalid UTF-8/unstable reads; scan stops before the next file when exhausted. The Claude Code runtime snapshot is synchronized.
- Candidate/release/recovery workflows explicitly pass `--rebuild-content-drift`; helper default remains fail-closed. Strict source/package parity was not weakened.
- PR #194 remains draft/unmerged. CI is not security approval or release authorization.

### PR #191 — integrated candidate
- [Draft PR #191](https://github.com/samjuniors/Orbit-Core/pull/191), branch `claude/funny-bell-sxccz9`, head `cdc764762c06774293dad5e8e341e79b4a632661`, base main, 220 commits / 95 files, 59 MCP tools.
- Exact-head [CI #46170262153](https://github.com/samjuniors/Orbit-Core/actions/runs/46170262153) passed 7/7. All 19 total review threads: 7 resolved, 12 unresolved; no independent human security sign-off or signed-in host acceptance.
- Residual review risks: Windows descendant opens remain pathname-based with final-path checks, not fully handle-relative. POSIX `openat2` confines lookup/create location but cannot prevent a same-user post-open directory rename before writing; post-write revalidation is best-effort detection, not prevention. These need explicit threat-model decision and adversarial acceptance.
- #183 filesystem, #184 privacy/key-storage, #189 mission-lock issues remain open. #188's original native crash root cause remains unknown.

### PR #192 / #193
- [PR #192](https://github.com/samjuniors/Orbit-Core/pull/192) remains open but is superseded by #194. Close only with a cross-reference after owner review of #194.
- [Draft PR #193](https://github.com/samjuniors/Orbit-Core/pull/193), branch `docs/live-handoff-20261128`, prior head `47961697bb19e8eb80105b9f86f3717677c20194`, base main. Exact-head push [#46290013518](https://github.com/samjuniors/Orbit-Core/actions/runs/46290013518) and PR [#46290018744](https://github.com/samjuniors/Orbit-Core/actions/runs/46290018744) both passed 5/5. This checkpoint adds a new docs commit and will trigger fresh CI.

### Previous nightly — actual execution
- Orbit Nightly Build run `35fdf6cd-2d40-8330-b682-3570ee857d64` actually executed: scheduled 2026-11-29 16:30 UTC, started 17:17:25.889 UTC, completed 17:34:16.859 UTC; recorded `completed`, matching result, no failure message, no user action, not truncated; delivery status unknown.
- Its final report snapshot showed PR #194 at 4/7 with Windows and both stress jobs still running. The GitHub run subsequently completed 7/7. Automation completion did not wait for CI completion.

### Environment and guardrails
- Remote Arc DESKTOP-AND1FUJ remains offline (last seen 2026-11-27 11:51 UTC); container Git clone failed GitHub DNS. No local Windows tests, signed-in host acceptance, or `.orbit`/SQLite inspection occurred in this report.
- GitHub and Notion integrations were available; Orbit ChatGPT plugin connector remains unexposed.
- No merge, v0.34 publication, installation, deployment, paid spend or host permission change. Keep v0.34.0 on HOLD and Orbit Commander paused.

### Next actions
1. Resolve/review all 19 #191 threads; independently assess POSIX post-open rename/write and Windows descendant pathname-open boundaries.
2. Complete independent #183/#184/#189 security acceptance and signed-in Claude Code/Codex/Antigravity host acceptance.
3. Review #194's green exact-head CI and integrate only through the approved #191 stack; close stale #192 with a cross-reference after review.
4. Keep #188 open for root-cause/recurrence monitoring despite clean stress samples.
5. Enable main branch protection and required CI/human review.


### 2026-11-30 07:06 IST — release tag verification
- [v0.33.1 release](https://github.com/samjuniors/Orbit-Core/releases/tag/v0.33.1) is still a prerelease with eight package/checksum assets. Its annotated tag object is `6c2af9f0659c577850381e78bcbbc22c2a229c66`, targeting main commit `fae73b3027c7ac88d1386754093014c960e1b321`.
- GitHub's tag verification result is `verified=false`, reason `unsigned`. The target main commit itself is signed/verified. Record the unsigned tag as a supply-chain/release-process risk; do not confuse a verified commit signature with a signed tag.

## 2026-12-01 06:54 IST — live v0.34 security-stack and host-adoption checkpoint

### Canonical baseline and release decision
- Canonical main remains `fae73b3027c7ac88d1386754093014c960e1b321`; no v0.34 runtime change has merged to main.
- v0.33.1 remains the published prerelease; v0.30.0 remains latest stable. v0.34.0 is not published and remains **HOLD**.
- Main CI was previously verified 5/5 in run [#46105318966](https://github.com/samjuniors/Orbit-Core/actions/runs/46105318966). The v0.33.1 annotated tag remains unsigned although its target commit is signed; tag object `6c2af9f0659c577850381e78bcbbc22c2a229c66`.

### Provider adoption — PR #195
- [Draft PR #195](https://github.com/samjuniors/Orbit-Core/pull/195), branch `feat/v034-claude-code-adoption-20261130`, current head `6b6c14fe8aaeef85d100d263d66c4ef8befbd638`, based on #194 head `b87da46953c8d79b9f368ba1deeed2ddf5a13013`.
- The default Claude Code `UserPromptSubmit` context router is verified for the tested scope: Windows Claude Code 2.1.332 / Opus 5.5, project-scoped plugin, multi-file prompt automatically received Orbit context and invoked ToolSearch → project resume → scan → read-only plan preview; no files were edited. A one-step factual prompt bypassed Orbit. Local Windows suite: 949 tests, 67 skipped, 0 failures. Plugin validation passed with a warning (marketplace icon missing; network-host declarations not analyzed).
- Exact-head GitHub Actions CI and combined status for #195 are **NOT VERIFIED** (no PR-triggered runs/statuses returned).
- Codex CLI 0.166.0 isolated read-only attempt returned 401 Unauthorized; global Codex MCP still points to v0.32.0 and no Orbit Codex plugin is installed. No global Codex config/auth was changed.
- Antigravity candidate was only partially tested: one temporary candidate run resumed an existing project; opt-out passed; multi-step headless execution was blocked by command denial; 2/5 candidate runs had an unattributed Gemini 400 schema error while two Orbit servers were connected. Signed-in Antigravity acceptance is **NOT VERIFIED**. Temporary MCP config was restored byte-identical. Do not claim provider-neutral automatic routing is proven.

### Focused security/reliability stack — all draft, no merges
All PRs #196–#204 are open/draft and stacked; no branch in this stack is merged to main.

| PR | Current branch / head | Exact-head evidence and boundary |
|---|---|---|
| [#196](https://github.com/samjuniors/Orbit-Core/pull/196) | `fix/v034-183-windows-source-containment` / `c9aa2a0bf402ebeeac815bc3e36c5beb1cd32902` | CI [#46360497726](https://github.com/samjuniors/Orbit-Core/actions/runs/46360497726) 7/7; Windows 952 tests, 915 passed, 37 skipped. Windows source reads use held local NTFS handles, no pathname fallback. |
| [#197](https://github.com/samjuniors/Orbit-Core/pull/197) | `codex/v034-183-windows-inventory` / `d72f3875075da6c1810ca8fd870b3e74ece0cfd6` | CI [#46362928306](https://github.com/samjuniors/Orbit-Core/actions/runs/46362928306) 7/7. Structural inventory/checkpoint reads use held NTFS handles; candidate writes are separate. |
| [#198](https://github.com/samjuniors/Orbit-Core/pull/198) | `fix/v034-183-windows-candidate` / `d69d1457c12da8d6b6a12295fb011ec9fa3694ee` | CI [#46362959976](https://github.com/samjuniors/Orbit-Core/actions/runs/46362959976) 7/7. Candidate writes use held local NTFS handles, exclusive create and handle-based rollback; independent review still required. |
| [#199](https://github.com/samjuniors/Orbit-Core/pull/199) | `fix/v034-184-source-digest` / `1901ae5d768a3fac1f92569daa5c9ad9dcc7ff87` | CI [#46363160087](https://github.com/samjuniors/Orbit-Core/actions/runs/46363160087) 7/7. Canonical versioned HMAC transcript includes stable non-UTF-8 reads; process-only fallback is not persisted as confirmed state. Key storage/path trust remains separate. |
| [#200](https://github.com/samjuniors/Orbit-Core/pull/200) | `fix/v034-189-mission-lock-parent` / `759009985eaef9f1c8afff0ed6d58d8a59c8fdb3` | CI [#46363709397](https://github.com/samjuniors/Orbit-Core/actions/runs/46363709397) 7/7. POSIX temporary ancestors are validated/pinned before relative lock creation; Windows mutex DACL/cross-user behavior unchanged. |
| [#201](https://github.com/samjuniors/Orbit-Core/pull/201) | `fix/v034-windows-setup-python-discovery` / `aebadd403d294282776965b03973a040e024f329` | Prior head `de98599e61e43af41005063940fdbb1695e8a77e` CI [#46394654632](https://github.com/samjuniors/Orbit-Core/actions/runs/46394654632) 7/7; latest head has native focused setup/policy tests 8/8, but exact latest-head CI is not verified. Local full suite had 57 Git fixture setup failures (`GIT_CONFIG_VALUE_0`); do not claim a full-suite pass. Child-only PowerShell `-ExecutionPolicy Bypass` is used only when MachinePolicy/UserPolicy are not configured; no persistent policy change. Actual GPO-managed/fresh-profile test remains absent. |
| [#202](https://github.com/samjuniors/Orbit-Core/pull/202) | `fix/v034-184-posix-key-publication` / `4dfa7be02f5530ae341f757fd4193853f7e8f6c0` | Earlier implementation head `930bccf7e86a40261500cb40a3d8fa3f8abc3190` CI [#46395271896](https://github.com/samjuniors/Orbit-Core/actions/runs/46395271896) 7/7; current stack-sync head has no exact-head CI. POSIX key staging/fsync/no-replace publication and legacy-safe reads; SQLite's own DB-open path is unchanged. Darwin `renameatx_np(RENAME_EXCL)` runtime/race tests are not verified. |
| [#203](https://github.com/samjuniors/Orbit-Core/pull/203) | `fix/v034-189-windows-mission-interop` / `dd0011c4a6d6728f6f19d0b684225344b9a37cb2` | Earlier implementation head `5076426d81bab1fdd8771ecbd21c56d69525f107` CI [#46395653500](https://github.com/samjuniors/Orbit-Core/actions/runs/46395653500) 7/7; native Windows interop tests 2/2 in same account/session. Current sync head has no exact-head CI. Cross-user/session and effective Global mutex DACL remain unverified. |
| [#204](https://github.com/samjuniors/Orbit-Core/pull/204) | `fix/v034-184-windows-dpapi-key-20261130` / `2a4d61152e14eb14c15b26b8e925ef1d5232add9` | DPAPI CurrentUser key envelope, atomic legacy 32-byte key migration preserving key identity, exclusive/no-replace new-key publication, local-NTFS/reparse/hard-link/owner/DACL checks. Native disposable Windows focused tests: DPAPI/key 13/13; source audit 12 pass/3 skips; filesystem 30/30; protocol 10/10; mission interop 2/2; release CLI 11/11; plugin 5/5; universal 31 pass/2 skips. Full unittest exceeded 120s. These constituent tests preceded final stack sync; paired PC then went offline. **No exact-current-head CI** and no existing Orbit DB/key/profile was modified. Fresh-profile/second-user acceptance and independent DPAPI/DACL/crash-durability review remain open. |

Stack order: #195 → #196 → #197 → #198 → #199 → #200 → #201 → #202 → #203 → #204, above #194 → #191 → main. The latest #204 head is `2a4d611...`; an earlier Notion checkpoint's `3715e316...` is superseded by this docs-only head. Treat PR metadata as current truth.

### Integrated candidate, byte-budget fix and handoff
- [PR #191](https://github.com/samjuniors/Orbit-Core/pull/191) remains draft at `cdc764762c06774293dad5e8e341e79b4a632661`, 220 commits / 95 files / 59 tools; exact-head CI [#46170262153](https://github.com/samjuniors/Orbit-Core/actions/runs/46170262153) 7/7. Review threads: 19 total, 7 resolved, 12 unresolved (6 outdated); open threads include owner sign-off and are not all confirmed defects. No independent human security approval.
- [PR #194](https://github.com/samjuniors/Orbit-Core/pull/194) remains draft at `b87da46953c8d79b9f368ba1deeed2ddf5a13013`; exact-head CI [#46289956270](https://github.com/samjuniors/Orbit-Core/actions/runs/46289956270) 7/7. POSIX/Windows aggregate byte accounting and explicit reproducible bundle rebuild are green.
- [PR #192](https://github.com/samjuniors/Orbit-Core/pull/192) is superseded by #194 but remains open; close only with a cross-reference after review.
- [PR #193](https://github.com/samjuniors/Orbit-Core/pull/193), docs branch `docs/live-handoff-20261128`, head `b6f76635949c03b57cf86bb07bb62a45cdf0c45c`: both exact-head workflows completed 5/5 — push [#46335842059](https://github.com/samjuniors/Orbit-Core/actions/runs/46335842059), PR [#46335844911](https://github.com/samjuniors/Orbit-Core/actions/runs/46335844911). New checkpoint commits will trigger fresh CI.

### Reliability and security disposition
- #183 remains open: Windows read, inventory and candidate-write slices now have green exact-head CI, but NTFS-only scope and independent security acceptance remain; do not imply universal ReFS/SMB or full host certification.
- #184 remains open: canonical HMAC, POSIX atomic key publication and Windows DPAPI CurrentUser work are in stacked drafts; current combined #204 head lacks CI, independent review and fresh-profile/second-user acceptance. SQLite DB opening path is unchanged.
- #189 remains open: POSIX parent pinning has 7/7 CI; Windows legacy/new mutex interoperability was tested only in the same account/session; DACL/cross-user/session behavior remains unverified.
- #188 remains open. The sampled stress artifacts are clean (400 iterations / 1,600 child processes), but the original Python 3.10 abort / Python 3.13 SIGSEGV root cause is unknown.

### Previous nightly execution
- Last Orbit Nightly Build run: `35fdf6cd-2d40-8330-b682-3570ee857d64`, scheduled 2026-11-29 16:30 UTC, started 17:17:25.889 UTC, completed 17:34:16.859 UTC, recorded `completed`, no failure message, no user action, not truncated; delivery status unknown.
- Automation's live `last_run_time` remains 2026-11-29 17:34:18 UTC. **No nightly run executed on 2026-11-30**; next scheduled occurrence is 2026-12-01 22:00 IST. The Nov 29 run ended while #194 CI was 4/7; CI later completed 7/7.

### Environment / unperformed checks
- Remote Arc `DESKTOP-AND1FUJ` is offline; last seen 2026-11-30 11:51:20 UTC. No local Windows repo tests, current owner-profile install, `.orbit`/SQLite inspection, fresh-profile/second-user or signed-in host acceptance were performed in this checkpoint.
- GitHub and Notion connectors are available. Orbit ChatGPT plugin connector is not exposed. No merge, v0.34 release, install, deployment, paid spend or host permission change occurred. Orbit Commander remains paused.

### Next actions
1. Independently review the entire #196–#204 stack and reconcile it with #191; do not merge a stack of drafts as one unreviewed change.
2. Run exact-current-head CI for #201–#204, especially combined #204; add native macOS coverage or fail closed/document unsupported Darwin behavior.
3. Resolve #183 filesystem guarantees, #184 key storage/SQLite path boundary and #189 mutex DACL/cross-user/session acceptance.
4. Complete actual signed-in Claude Code, Codex and Antigravity acceptance. Claude tested scope passes; Codex 401 and Antigravity headless denial remain blockers.
5. Keep #188 open for root-cause/recurrence disposition; enable main branch protection and required review/CI.
6. Keep v0.34.0 on HOLD until all gates and explicit owner go/no-go pass.


## 2026-12-01 — Nightly run 8 live reconciliation

Verified live against the canonical `samjuniors/Orbit-Core` repository and the Orbit Core Notion handoff, roadmap, decisions and research pages.

### Repository / release truth
- Main HEAD: `fae73b3027c7ac88d1386754093014c960e1b321`; main CI [#46105318966](https://github.com/samjuniors/Orbit-Core/actions/runs/46105318966) passed 5/5.
- Main reports `protected=false`; the repository rulesets endpoint returned no rulesets. Do not assume required checks or human review are enforced.
- Branch inventory: 177; open PRs: 60; open issues: 11.
- Latest published prerelease: [v0.33.1](https://github.com/samjuniors/Orbit-Core/releases/tag/v0.33.1), published 2026-11-28. Latest stable: v0.30.0. No v0.34.0 release exists.
- The v0.33.1 annotated tag remains unsigned; the target commit signature is not equivalent to a signed tag.

### Exact current PR / CI state
- [#193 docs/handoff](https://github.com/samjuniors/Orbit-Core/pull/193), head `84f10f05da872e4dd88b930f0fa3e0a1a7cd7692`: push [#46705335840](https://github.com/samjuniors/Orbit-Core/actions/runs/46705335840) and PR [#46705342829](https://github.com/samjuniors/Orbit-Core/actions/runs/46705342829) both passed 5/5.
- [#194 source-audit byte budget/package rebuild](https://github.com/samjuniors/Orbit-Core/pull/194), head `b87da46953c8d79b9f368ba1deeed2ddf5a13013`: exact-head CI [#46289956270](https://github.com/samjuniors/Orbit-Core/actions/runs/46289956270) passed 7/7. #192 remains open but is superseded by #194.
- [#201 Windows Setup discovery](https://github.com/samjuniors/Orbit-Core/pull/201), head `03a84fd28b6d37e138b5b799ec25c7ba9f8a7f6e`: rerun [#46704871612](https://github.com/samjuniors/Orbit-Core/actions/runs/46704871612) passed 7/7. Windows Python 3.12 ran 971 tests, 39 skipped. The first attempt on the same head had one intermittent mission cold-resume failure (`PLANNED` observed where the fixture expected `REPORTED_DONE`); the rerun passed. This is not a proven root-cause fix.
- [#202 POSIX key publication](https://github.com/samjuniors/Orbit-Core/pull/202), current stack head `4dfa7be02f5530ae341f757fd4193853f7e8f6c0`: predecessor CI passed 7/7; current stack-sync head still needs exact-head CI and Darwin runtime/race coverage.
- [#203 Windows mission mutex interoperability](https://github.com/samjuniors/Orbit-Core/pull/203), current stack head `dd0011c4a6d6728f6f19d0b684225344b9a37cb2`: predecessor CI passed 7/7; current stack-sync head still needs exact-head CI. Cross-user/session and effective Global mutex DACL are unverified.
- [#204 Windows DPAPI source key](https://github.com/samjuniors/Orbit-Core/pull/204), head `6b090000cff3bc634f81eef8288bd174e183e198`: exact-head CI [#46703217478](https://github.com/samjuniors/Orbit-Core/actions/runs/46703217478) passed 7/7. Windows Python 3.12 ran 995 tests, 44 skipped. CurrentUser DPAPI and atomic legacy-key migration are implemented in the draft; fresh-profile/second-user acceptance and independent DPAPI/DACL/crash-durability review remain open.
- [#205 explicit Setup policy consent](https://github.com/samjuniors/Orbit-Core/pull/205), head `07a057d1a7e63b45486ae0b4f906872987a6ae70`: draft stacked on #201; exact-head CI [#46708628448](https://github.com/samjuniors/Orbit-Core/actions/runs/46708628448) was in progress at this checkpoint. It adds a default-deny `Y` prompt before the process-scoped PowerShell policy override; `N`/empty input cancel before the bootstrap. No local Windows execution was available.
- [#191 integrated v0.34 candidate](https://github.com/samjuniors/Orbit-Core/pull/191) remains draft; exact-head CI previously passed 7/7, but its 19 review threads include 12 unresolved (6 outdated). No independent human security approval is recorded.

### Security / reliability disposition
- #183 filesystem containment, #184 HMAC/key storage, #185 bounded mission supervisor, #188 MCP native crash investigation and #189 mission lock parent/Windows mutex remain open.
- #204 static hardening lead: `orbit_windows_key._read_file` currently opens the key with `share_delete=True`, while the underlying Win32 helper still includes `FILE_SHARE_WRITE`; the pinned database-directory chain and relative directory opens also allow write sharing. A DACL snapshot does not revoke a pre-existing write-capable handle. This is a static threat-model lead, not a reproduced exploit. Microsoft documents that `FILE_SHARE_WRITE` allows subsequent write opens and that omitting it blocks new write access but fails when an existing write handle conflicts. See [CreateFile sharing modes](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createfilea) and [ReOpenFile sharing compatibility](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-reopenfile). Add key-specific sharing/handle tests or document an explicit accepted same-user threat boundary before security sign-off.
- #201 policy behavior: Group Policy scopes are checked and not overridden; `-ExecutionPolicy Bypass` still overrides CurrentUser/LocalMachine for the child process. It does not persistently modify saved settings. #205 adds per-launch explicit consent but is only a draft proposal; it is not signed publisher provenance and still needs owner/security review. See [PowerShell execution-policy precedence](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_execution_policies?view=powershell-5.1).
- #188 stress evidence remains 400 iterations / 1,600 child processes clean in the sampled artifacts; the original Python 3.10 abort / Python 3.13 SIGSEGV root cause remains unknown.
- #183 Windows filesystem guarantees remain scoped to verified local NTFS paths; do not claim ReFS/SMB or universal Windows certification.
- #189 Windows named-mutex cross-user/session DACL behavior remains unverified.

### Environment and safety
- Remote Arc `DESKTOP-AND1FUJ` is offline (last seen 2026-11-30 11:51:20 UTC). No local Windows tests, current owner-profile host acceptance, `.orbit`/SQLite inspection, fresh-profile or second-user test was performed.
- GitHub and Notion integrations were used. Orbit ChatGPT plugin connector is not exposed; do not claim it was used.
- No merge, v0.34 release, install, deployment, paid spend or host permission change occurred. Orbit Commander remains paused.

### Next actions
1. Finish exact-head CI and review for #205; preserve default-deny behavior and explicit user consent.
2. Reconcile/retest #202 and #203 current stack heads, then run exact combined-stack CI.
3. Resolve #204 key-file and parent-directory write-sharing concern with adversarial existing-writer/new-writer tests; complete fresh-profile/second-user and independent DPAPI review.
4. Obtain independent security review of #183/#189 and resolve #184 without changing the existing key identity or SQLite data.
5. Keep #188 open until root cause or a documented recurrence disposition is established.
6. Complete signed-in Claude Code, Codex and Antigravity owner-profile acceptance; no cross-host production claim yet.
7. Enable main branch protection/required checks/review and sign release tags.
8. Keep v0.34.0 HOLD until every acceptance gate passes.


## 2026-12-01 — Nightly run 8 final reconciliation correction

This section supersedes stale status snapshots above; older dated sections are retained as history.

- Live inventory after cleanup: 177 branches, **59 open PRs**, 11 open issues. [PR #192](https://github.com/samjuniors/Orbit-Core/pull/192) is now closed unmerged as superseded by [#194](https://github.com/samjuniors/Orbit-Core/pull/194); all three changed files were confirmed present in #194 with stronger cross-platform actual-byte accounting and invalid-UTF-8 coverage.
- Main remains `fae73b3027c7ac88d1386754093014c960e1b321`, `protected=false`, no repository rulesets returned. Main CI [#46105318966](https://github.com/samjuniors/Orbit-Core/actions/runs/46105318966) passed 5/5.
- Latest release remains v0.33.1 prerelease; v0.30.0 latest stable. No v0.34.0 release.

### Current exact-head workflow disposition
- [#193 docs/handoff](https://github.com/samjuniors/Orbit-Core/pull/193), prior head `c761becd15ec446a75b99e26d028981876ae418b`: push [#46709066320](https://github.com/samjuniors/Orbit-Core/actions/runs/46709066320) and PR [#46709083290](https://github.com/samjuniors/Orbit-Core/actions/runs/46709083290) both passed 5/5. This checkpoint creates a new documentation head; its CI must be checked separately.
- [#201 Setup discovery](https://github.com/samjuniors/Orbit-Core/pull/201), head `03a84fd28b6d37e138b5b799ec25c7ba9f8a7f6e`: exact-head rerun [#46704871612](https://github.com/samjuniors/Orbit-Core/actions/runs/46704871612) passed 7/7; Windows 971 tests, 39 skipped. One first-attempt mission cold-resume failure passed on rerun; root cause remains unknown.
- [#204 Windows DPAPI key](https://github.com/samjuniors/Orbit-Core/pull/204), head `6b090000cff3bc634f81eef8288bd174e183e198`: exact-head [#46703217478](https://github.com/samjuniors/Orbit-Core/actions/runs/46703217478) passed 7/7; Windows 995 tests, 44 skipped. Independent DACL/share-mode, DPAPI durability and fresh-profile/second-user review remain.
- [#205 explicit Setup policy consent](https://github.com/samjuniors/Orbit-Core/pull/205), current head `8fa4c221c37bcaa64790cf81e5f4e15582ede216`: exact-head [#46709498437](https://github.com/samjuniors/Orbit-Core/actions/runs/46709498437) is still running. It uses absolute in-box System32 `choice.exe` for single-key Y/N consent; N, Ctrl+C, invalid/EOF input and choice errors fail closed. Earlier run #46708628448 is on superseded head `07a057d` and is not acceptance evidence.
- [#194](https://github.com/samjuniors/Orbit-Core/pull/194) source-audit budget/package rebuild: exact-head [#46289956270](https://github.com/samjuniors/Orbit-Core/actions/runs/46289956270) passed 7/7.
- [#191](https://github.com/samjuniors/Orbit-Core/pull/191) remains draft; 19 review threads total, 7 resolved and 12 unresolved. No independent human security approval.
- #202/#203 current stack-sync heads still need exact-head CI and Darwin / cross-user Windows acceptance.

### Open blockers
- #183 filesystem boundary and platform identity/reparse guarantees.
- #184 HMAC key storage, DACL/handle-sharing and profile-bound DPAPI acceptance.
- #185 bounded mission supervisor native-host permission/recovery evidence.
- #188 original native crash root cause remains unknown despite clean sampled stress.
- #189 mission lock parent and Windows mutex DACL/cross-user/session acceptance.
- Process-only PowerShell Bypass remains security-sensitive; #205 is a default-deny consent proposal, not signed publisher provenance or owner/security approval.
- Main branch protection/required checks and signed annotated release tags are not established.

No merge, v0.34 release, install, deployment, paid spend or host permission change. Remote Arc DESKTOP-AND1FUJ remains offline; no local Windows tests, owner-profile host acceptance or .orbit/SQLite inspection. Orbit ChatGPT plugin connector remains unavailable; GitHub and Notion were used.


## 2026-12-02 — Morning report reconciliation

This checkpoint supersedes stale 2026-12-01 workflow-progress snapshots below; historical evidence is retained.

### Live repository truth

- Canonical repository: https://github.com/samjuniors/Orbit-Core
- Main remains `fae73b3027c7ac88d1386754093014c960e1b321`; commit signature verified. Main CI [#46105318966](https://github.com/samjuniors/Orbit-Core/actions/runs/46105318966) passed 5/5.
- Main remains unprotected (`protected=false`); rulesets endpoint returned `[]`. Required CI/review enforcement is not configured.
- Live inventory: 59 open PRs and 11 open issues. PR #192 is closed unmerged as superseded by #194.
- Latest prerelease remains v0.33.1 (2026-11-28); latest stable remains v0.30.0. No v0.34.0 release exists. The v0.33.1 annotated tag remains unsigned even though its target commit is signed.

### Current exact-head PR and CI disposition

- [#193 docs/handoff](https://github.com/samjuniors/Orbit-Core/pull/193), branch `docs/live-handoff-20261128`, current head `0a7777d23f77725528e186d4ae1593b3afd1a1c7`: push [#46710179535](https://github.com/samjuniors/Orbit-Core/actions/runs/46710179535) and PR [#46710193849](https://github.com/samjuniors/Orbit-Core/actions/runs/46710193849) both completed 5/5 PASS, including Windows Python 3.12. PR remains draft pending human documentation review.
- [#205 explicit Setup consent](https://github.com/samjuniors/Orbit-Core/pull/205), branch `fix/v034-setup-explicit-policy-consent-20261201`, head `8fa4c221c37bcaa64790cf81e5f4e15582ede216`: exact-head [#46709498437](https://github.com/samjuniors/Orbit-Core/actions/runs/46709498437) completed 7/7 PASS. Windows Python 3.12: 973 tests, 39 skipped; 12 disposable upgrade rehearsals v0.24.1 through v0.33.1 passed. Default-deny Y/N consent uses absolute in-box System32 `choice.exe`; refusal, Ctrl+C, invalid/EOF input and errors fail closed. This is not publisher-signature provenance or owner/security approval. PR remains draft.
- [#201 Windows Setup discovery](https://github.com/samjuniors/Orbit-Core/pull/201), branch `fix/v034-windows-setup-python-discovery`, head `03a84fd28b6d37e138b5b799ec25c7ba9f8a7f6e`: exact-head rerun [#46704871612](https://github.com/samjuniors/Orbit-Core/actions/runs/46704871612) completed 7/7 PASS; Windows 971 tests, 39 skipped. One earlier cold-resume test failure passed on rerun; root cause remains unknown.
- [#204 Windows DPAPI key](https://github.com/samjuniors/Orbit-Core/pull/204), branch `fix/v034-184-windows-dpapi-key-20261130`, head `6b090000cff3bc634f81eef8288bd174e183e198`: exact-head [#46703217478](https://github.com/samjuniors/Orbit-Core/actions/runs/46703217478) completed 7/7 PASS; Windows 995 tests, 44 skipped; 12 upgrade rehearsals passed. PR remains draft; DACL/share-mode, DPAPI durability, fresh-profile and second-user acceptance remain.
- [#194 source-audit byte budget/package rebuild](https://github.com/samjuniors/Orbit-Core/pull/194), head `b87da46953c8d79b9f368ba1deeed2ddf5a13013`: exact-head [#46289956270](https://github.com/samjuniors/Orbit-Core/actions/runs/46289956270) passed 7/7.
- [#191 integrated v0.34 candidate](https://github.com/samjuniors/Orbit-Core/pull/191), head `cdc764762c06774293dad5e8e341e79b4a632661): exact-head [#46170262153](https://github.com/samjuniors/Orbit-Core/actions/runs/46170262153) passed 7/7. Review inventory is 19 threads: 7 resolved, 12 unresolved. No independent human security approval.
- Windows filesystem slices #196–#198 and HMAC #199 and POSIX mission-lock parent #200 remain open drafts at heads `c9aa2a0bf402ebeeac815bc3e36c5beb1cd32902`, `d72f3875075da6c1810ca8fd870b3e74ece0cfd6`, `d69d1457c12da8d6b6a12295fb011ec9fa3694ee`, `1901ae5d768a3fac1f92569daa5c9ad9dcc7ff87`, and `759009985eaef9f1c8afff0ed6d58d8a59c8fdb3`. Their prior exact-head 7/7 CI evidence remains recorded; no merge is authorized.
- #202 head `4dfa7be02f5530ae341f757fd4193853f7e8f6c0` and #203 head `dd0011c4a6d6728f6f19d0b684225344b9a37cb2` still need exact-current-head CI and Darwin / cross-user-session acceptance. #202's base snapshot is older than current #201 head `03a84fd28b6d37e138b5b799ec25c7ba9f8a7f6e`; re-synchronize #202–#204 to the current stack before treating them as one combined candidate.

### Security, reliability and host acceptance

- Issues #183, #184, #185, #188 and #189 remain open. The Windows DPAPI CurrentUser implementation is profile-bound; its DACL snapshot does not revoke pre-existing write-capable handles when the underlying share mode allows write sharing. This remains a static hardening/threat-model lead, not a reproduced exploit.
- #201/#205 still use a process-only PowerShell execution-policy override after Group Policy checks; #205 adds per-launch consent but does not establish publisher provenance or a signed-bootstrap trust chain.
- #188 stress evidence remains 400 iterations / 1,600 MCP child-process starts with no recurrence in the sampled CI harness. Original native abort/SIGSEGV root cause remains unknown.
- Claude Code automatic routing has scoped acceptance evidence from PR #195. Codex adoption remains blocked by 401 authentication; Antigravity multi-step signed-in acceptance remains incomplete. Do not claim cross-host autonomous operation.

### Environment and automation evidence

- Remote Arc `DESKTOP-AND1FUJ` is offline; last seen 2026-11-30 11:51:20 UTC. Desktop Commander reports no connected devices. No local Windows tests, owner-profile acceptance, fresh-profile/second-user tests, or `.orbit`/SQLite inspection were run in this checkpoint.
- Orbit ChatGPT plugin connector is not exposed; GitHub and Notion integrations were used.
- Previous Orbit Nightly Build run ID `6d1890f6-5244-8327-96ba-98e1cb376774` genuinely executed: scheduled 2026-12-01 16:30 UTC, started 17:44:55 UTC, completed 18:07:58 UTC, recorded `completed`, no failure message and no user action required. The stored result is marked truncated. It recorded #205, #201 and #204 7/7; it reported #193 Windows still running at completion, but live GitHub subsequently confirms both #193 workflows 5/5. Next nightly occurrence is 2026-12-02 22:00 IST.

### Next actions

1. Rebase/synchronize #202–#204 on the current #201 head, then run exact-head CI for each stacked commit; add Darwin and Windows cross-user/session tests.
2. Complete independent review of #183/#184/#189, including Windows handle-sharing/reparse and DPAPI crash-durability boundaries.
3. Obtain owner/security review of #205's process-only Bypass plus explicit consent and publisher-provenance design.
4. Resolve Codex 401 and complete signed-in Antigravity multi-step acceptance; keep claims host-specific.
5. Keep #188 open until root cause or a documented recurrence disposition is established.
6. Configure main branch protection/required CI and human review; require signed annotated release tags.
7. Keep v0.34.0 HOLD until combined-stack CI, security review, platform/host acceptance, package parity and explicit owner go/no-go are complete.

No merge, release, installation, deployment, paid spend, persistent execution-policy change or host permission change occurred.


## 2026-12-02 22:45 IST — live stack reconciliation

### Canonical live state

- Main HEAD remains `fae73b3027c7ac88d1386754093014c960e1b321`; live inventory is 177 branches, 59 open PRs and 11 open issues.
- Main CI [#46105318966](https://github.com/samjuniors/Orbit-Core/actions/runs/46105318966) is 5/5, but main remains unprotected and no repository rulesets were returned.
- Latest prerelease is v0.33.1; latest stable is v0.30.0. No v0.34.0 release exists. The v0.33.1 annotated tag is unsigned.
- Orbit ChatGPT plugin connector is not exposed in this session; GitHub and Notion integrations were used.

### Current exact-head evidence

- [#193 docs/handoff](https://github.com/samjuniors/Orbit-Core/pull/193), head `7eb523348126c9b6714dbb59a49a270171c8696e`: push [#46786882800](https://github.com/samjuniors/Orbit-Core/actions/runs/46786882800) and PR [#46786887587](https://github.com/samjuniors/Orbit-Core/actions/runs/46786887587) both completed 5/5, including Windows Python 3.12.
- [#205 Setup consent](https://github.com/samjuniors/Orbit-Core/pull/205), head `8fa4c221c37bcaa64790cf81e5f4e15582ede216`: [#46709498437](https://github.com/samjuniors/Orbit-Core/actions/runs/46709498437) 7/7. Draft; owner/security review and publisher provenance remain.
- [#201 Setup discovery](https://github.com/samjuniors/Orbit-Core/pull/201), head `03a84fd28b6d37e138b5b799ec25c7ba9f8a7f6e`: [#46704871612](https://github.com/samjuniors/Orbit-Core/actions/runs/46704871612) 7/7. One earlier cold-resume failure passed on rerun; root cause unknown.
- [#204 Windows DPAPI key](https://github.com/samjuniors/Orbit-Core/pull/204), head `6b090000cff3bc634f81eef8288bd174e183e198`: [#46703217478](https://github.com/samjuniors/Orbit-Core/actions/runs/46703217478) 7/7 for that exact historical head only.
- [#194 source-audit budget](https://github.com/samjuniors/Orbit-Core/pull/194), head `b87da46953c8d79b9f368ba1deeed2ddf5a13013`: [#46289956270](https://github.com/samjuniors/Orbit-Core/actions/runs/46289956270) 7/7.
- [#191 integrated candidate](https://github.com/samjuniors/Orbit-Core/pull/191), head `cdc764762c06774293dad5e8e341e79b4a632661`: [#46170262153](https://github.com/samjuniors/Orbit-Core/actions/runs/46170262153) 7/7; 19 review threads, 7 resolved and 12 unresolved.

### Newly verified #202–#204 stack divergence

A live GitHub compare shows #202 is **diverged** from current #201:

- #201 base: `03a84fd28b6d37e138b5b799ec25c7ba9f8a7f6e`.
- #202 head: `4dfa7be02f5530ae341f757fd4193853f7e8f6c0`.
- Compare: 2 ahead / 2 behind; merge base `aebadd403d294282776965b03973a040e024f329`.
- #202 exact-head push [#46414253527](https://github.com/samjuniors/Orbit-Core/actions/runs/46414253527) failed.
- Downstream #203 exact-head push [#46414309504](https://github.com/samjuniors/Orbit-Core/actions/runs/46414309504) failed. #204 is downstream of #203.

This supersedes earlier notes claiming the stack was synchronized. #204's 7/7 run is valid only for its historical head, not a rebased combined stack. Comments with exact evidence were added to [#202](https://github.com/samjuniors/Orbit-Core/pull/202#issuecomment-7353240369) and [#204](https://github.com/samjuniors/Orbit-Core/pull/204#issuecomment-7353240833). No branch refs were changed.

### #204 handle-sharing review

Exact source inspection confirms `orbit_windows_fs._open_handle` shares `FILE_SHARE_WRITE`; strict relative opens use share mode 3 (read + write); key reads and staging writes inherit write-sharing behavior. DACL inspection does not revoke pre-existing writer handles. Do not simply remove write sharing: current `_move_file` uses path-based `MoveFileExW` while the parent is held, which can conflict with stricter parent sharing. A defensible fix likely requires key-specific handle-relative stage creation and rename/replacement against the pinned parent handle, with fail-closed sharing violations and adversarial tests for both existing and subsequent writer handles. This is a static hardening finding, not a reproduced exploit. Preserve key identity and the unchanged SQLite DB-open path.

### Environment and next actions

- Remote Arc DESKTOP-AND1FUJ last seen 2026-12-02 04:28:16 UTC and is offline; Desktop Commander is also offline. No local Windows, fresh-profile/second-user, owner-profile host, or .orbit/SQLite tests were run.
- Rebase/recreate #202 on current #201; replay #203 then #204; run exact-head push and PR CI on every synchronized branch; add Darwin and Windows cross-user/session acceptance.
- Complete independent #183/#184/#189 review; disposition all 12 unresolved #191 review threads.
- Keep v0.34.0 HOLD. No merge, release, install, deployment, paid spend or host permission change. Orbit Commander remains paused.


## 2026-12-02 — research delta for acceptance and autonomy

- [SWE-Gate (2026-09-03)](https://arxiv.org/abs/2609.04167), [replication repo](https://github.com/DeepSoftwareAnalytics/SWE-Gate): 303 repairs across 75 Python repositories; 221 of 644 functionally passing repairs failed review constraints. The released README reports standalone validation matrices for 255/303 instances. Add reviewer-constraint acceptance tests alongside functional tests; treat the incomplete optional matrices as a dataset limitation.
- [SWE-Skills-Bench (2026-03-16)](https://arxiv.org/abs/2603.15401), [repo](https://github.com/GeniusHTX/SWE-Skills-Bench): 39/49 skills had zero pass-rate gain, mean +1.2%, three degraded performance up to 10%, and seven specialized skills gained up to 30%. The authors mark this a preliminary preprint. Keep project-aware skill selection selective; measure paired skill-on/off pass rates, review-constraint compliance and token overhead.
- [MCP Tasks extension 2026-07-28](https://tasks.extensions.modelcontextprotocol.io/specification/2026-07-28/tasks): task handles are optional and require per-request capability negotiation; task IDs require sufficient entropy and each task request must be authorized; cancellation is cooperative and does not guarantee worker termination. Do not make async tasks mandatory for current hosts; retain foreground/synchronous fallback and reconcile stop state with the actual worker.
- [Apple exclusive rename capability](https://developer.apple.com/documentation/foundation/urlresourcekey/volumesupportsexclusiverenamingkey): Foundation exposes whether a target volume supports `renamex_np(RENAME_EXCL)`. Probe the actual volume; do not assume all Darwin filesystems support exclusive rename. Native Darwin acceptance remains NOT VERIFIED.
- [Claude Code hooks](https://code.claude.com/docs/en/hooks): PreToolUse can allow/deny/ask/defer tool calls but does not intercept injected commands or prompt @-file insertion. Hooks are orchestration controls, not a complete security boundary. [Subagents](https://code.claude.com/docs/en/sub-agents) support per-agent tool allowlists/denylists and MCP scoping; keep least privilege and treat their outputs as untrusted.
- [OpenAI self-hosted sandbox guidance](https://developers.openai.com/api/docs/guides/agents-api/environments/self-hosted): isolate environments per user/workload because shared environments expose files, credentials and resources. This is Agents API guidance, not a claim about Codex CLI's exact policy surface.
- [GitHub Advisory GHSA-rp7h-crm7-h5qj / CVE-2026-112346](https://github.com/advisories/GHSA-rp7h-crm7-h5qj): OpenHands Software Agent SDK before 1.52.0 exposed a Docker/Apptainer agent server on 0.0.0.0 with empty session API keys, enabling unauthenticated remote command execution. For any future Orbit remote worker, require private/loopback binding, per-task authentication/authorization and strict separation of control-plane credentials from sandbox contents.

These are research findings and design recommendations, not evidence that Orbit has implemented or passed the corresponding controls.

## 2026-12-02 23:05 IST — documentation head and CI correction

This entry supersedes the #193 head recorded in the 22:45 checkpoint above. The documentation update itself advanced `docs/live-handoff-20261128` to `992bd93386d17da6420b03461237239686fa4a19`.

- Latest exact-head push [#46933214443](https://github.com/samjuniors/Orbit-Core/actions/runs/46933214443) completed **5/5 PASS**, including Windows Python 3.12.
- Intermediate documentation commits [#2003101177](https://github.com/samjuniors/Orbit-Core/commit/2003101177e60be739c90a2ea253fc2465004fb4) and [#11191ba71](https://github.com/samjuniors/Orbit-Core/commit/11191ba71ccaa38efaf8a49c16c2c777e082be9e) are ancestors of the latest head; their duplicate push runs were not used as the final gate. The #11191 intermediate run was still in progress at this checkpoint; the latest #992bd run is the authoritative complete result.
- The prior PR-event CI [#46786887587](https://github.com/samjuniors/Orbit-Core/actions/runs/46786887587) passed 5/5 on the immediately preceding docs head `7eb523348126c9b6714dbb59a49a270171c8696e`. No separate PR-event run was returned yet for #992bd; the latest-head push workflow is green.
- PR #193 remains draft and no merge was performed.


## 2026-12-02 23:15 IST — Windows stack-failure root cause

The failed Windows jobs for #202 [#46414253527](https://github.com/samjuniors/Orbit-Core/actions/runs/46414253527) and #203 [#46414309504](https://github.com/samjuniors/Orbit-Core/actions/runs/46414309504) were inspected from original logs. The #202 Windows job ran 976 tests and failed 8 tests plus 1 error because `Get-ExecutionPolicy` could not auto-load `Microsoft.PowerShell.Security` (`CouldNotAutoloadMatchingModule`). The two commits missing from stale #202 relative to current #201, `0a684edd` and `03a84fd`, explicitly import the in-box module manifest from `$PSHOME` before querying Group Policy. This explains the #202/#203 Windows failure and confirms the rebase must bring in the current #201 correction.

The #204 branch already contains equivalent explicit-import changes in `40d15aae` and `c0693bd` plus diagnostics in `2b513c23`. When replaying #202 → #203 → #204, retain one canonical `Orbit Setup.cmd` and regression-test implementation; avoid duplicate/conflicting patches. Follow-up evidence was posted on [#202](https://github.com/samjuniors/Orbit-Core/pull/202#issuecomment-7353378392) and [#204](https://github.com/samjuniors/Orbit-Core/pull/204#issuecomment-7353379142).

This is CI-log diagnosis only. No branch rebase or code change was made because the authorized remote execution device is offline and the connected GitHub integration cannot run the repository's native Windows tests locally.


## 2026-12-03 00:15 IST — live repository checkpoint and Windows DPAPI share-mode correction

This checkpoint supersedes older inventory counts and #208 progress notes above. The canonical repository was re-read from GitHub at the start of this run.

### Live baseline

- Repository: [samjuniors/Orbit-Core](https://github.com/samjuniors/Orbit-Core), default branch `main`, HEAD `fae73b3027c7ac88d1386754093014c960e1b321`.
- Live inventory: 180 branches (100 on page 1 + 80 on page 2), 60 open PRs, 11 open issues.
- Latest release: [v0.33.1](https://github.com/samjuniors/Orbit-Core/releases/tag/v0.33.1), prerelease; latest stable v0.30.0. No v0.34.0 release.
- Last verified main CI: [#46105318966](https://github.com/samjuniors/Orbit-Core/actions/runs/46105318966), 5/5. This is historical evidence for the unchanged main HEAD, not a run of the current draft stack.
- Rulesets endpoint returned an empty list; branch-protection read returned 403. Main protection/required checks remain unverified and should be treated as absent until proven.
- [PR #193](https://github.com/samjuniors/Orbit-Core/pull/193) documentation branch head before this checkpoint was `e238f3a0bfc8ea42774eccf71aa3b171176ef84a`; its latest verified push run [#46933644147](https://github.com/samjuniors/Orbit-Core/actions/runs/46933644147) passed 5/5 including Windows.

### PR #208 — current Windows DPAPI key slice

- [PR #208](https://github.com/samjuniors/Orbit-Core/pull/208) remains OPEN / DRAFT, based on #207 head `26cf7ef1990e15f927f7849740601fd31468c43d`. #207 exact-head push CI [#46935343851](https://github.com/samjuniors/Orbit-Core/actions/runs/46935343851) passed 7/7; #206 base CI [#46935017342](https://github.com/samjuniors/Orbit-Core/actions/runs/46935017342) passed 7/7.
- Previous #208 head `3352efb3801ed0ca08c1ce7545d484bcba1b4d65` failed Windows Python 3.12 in [#46940913309](https://github.com/samjuniors/Orbit-Core/actions/runs/46940913309): 1,000 tests, 44 skipped, 4 failures and 4 errors. All four Ubuntu Python jobs and both MCP stress jobs passed. The Windows job's PowerShell diagnostic successfully imported the in-box Microsoft.PowerShell.Security manifest; GroupPolicy scopes were Undefined, Process/CurrentUser Undefined and LocalMachine Unrestricted, so module autoload was not the cause of these test failures.
- Failure review found test doubles that did not accept the new optional keyword, and a concurrent-migration test that incorrectly required immediate replacement even when a competing no-delete reader can legitimately defer migration. The key-load failures also exposed an overbroad no-write share policy applied to every ancestor; this was narrowed to the final database directory, while ancestors retain no-delete identity pins. This is a corrective hypothesis until exact-head Windows CI passes; root cause is not yet confirmed.
- Follow-up commit `30c6b57cb01da7ee5fd1c3020a42cdd1067a64d5` updates `source/runtime/orbit_windows_fs.py`, `tests/test_windows_fs.py`, and `tests/test_windows_source_key.py`. It adds a regression ensuring the final DB parent blocks writer opens while an ancestor remains compatible with unrelated writes, updates mocked callbacks to accept keyword extensions, and validates deferred-then-retried legacy migration.
- New-head CI is NOT VERIFIED. GitHub returned no Actions runs or combined status for `30c6b57`, including after a close/reopen attempt on the draft PR. No local execution was available. Do not claim the correction passes.
- PR #208 has no inline review threads. CodeRabbit's bot comment states draft PRs are not automatically reviewed; independent human security review is still required.

### Research and platform limits

- Microsoft [CreateFile sharing modes](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createfilea) and [NtCreateFile ShareAccess](https://learn.microsoft.com/en-us/windows/win32/api/winternl/nf-winternl-ntcreatefile) define compatible read/write/delete sharing and ERROR_SHARING_VIOLATION behavior. These docs justify the design, not filesystem-independent proof of the implementation.
- Scope remains local fixed NTFS only. No ReFS, SMB, Darwin, cross-user/session, or cross-platform guarantee is claimed. DPAPI CurrentUser fresh-profile, second-user, recovery, and crash-durability acceptance remain open. SQLite DB-open behavior is unchanged. Final stage publication still uses path-based MoveFileExW; handle-relative rename remains separate work.
- Issue #184 remains OPEN pending exact-head CI and independent review. #183, #188 and #189 remain open. #189's Windows mutex cross-user/session DACL and squatting behavior remain separate from the key-file boundary.
- Remote Arc DESKTOP-AND1FUJ and Desktop Commander DESKTOP-AND1FUJ are offline. Fleet sync reported no online permitted device. No local Windows tests, fresh-profile tests, host-owner-profile acceptance, or `.orbit`/SQLite inspection occurred. Orbit ChatGPT plugin connector is not exposed; GitHub and Notion integrations were used.

### Next actions

1. Obtain an exact-head Windows Python 3.12 run and complete 7/7 CI for `30c6b57`; if Actions remains unavailable, do not merge and hand the exact command/commit to an online Windows host.
2. Inspect any new Windows failure logs before further code changes; confirm key loading, concurrent creator/migration, parent sharing and package parity separately.
3. Obtain independent review of the key/parent handle-sharing design, DPAPI recovery and the path-based MoveFileExW publication limitation.
4. Complete fresh-profile/second-user acceptance, #183 filesystem containment, #189 mutex namespace/DACL review, and #188 original crash disposition.
5. Reconcile #206–#208 on the current stack and run exact-head CI on each synchronized branch; do not treat historical component PR runs as integrated-candidate evidence.
6. Keep v0.34.0 HOLD until exact CI, independent security review, signed-in Claude Code/Codex/Antigravity acceptance, package parity, release notes, signed annotated tag provenance and explicit owner go/no-go are complete.

No merge, release, installation, deployment, paid spend, existing-profile migration or host permission change occurred. Orbit Commander remains paused and out of scope.


### Windows key-stage rename research addendum — 2026-12-03

- Microsoft Win32 [FILE_RENAME_INFO](https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-file_rename_info) documents that a relative destination name may use `RootDirectory` as the target-directory handle with `SetFileInformationByHandle`.
- Microsoft WDK [FILE_RENAME_INFORMATION](https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/ntifs/ns-ntifs-_file_rename_information) says the target directory handle is used by `IopOpenLinkOrRenameTarget` and describes an internal relative open requesting `FILE_WRITE_DATA | SYNCHRONIZE`.
- This is a promising handle-relative replacement for path-based `MoveFileExW`, but the internal target open may conflict with the current final-parent handle's no-`FILE_SHARE_WRITE` mode. It is a research lead, not a proven fix. Test `FileRenameInfo` / `FileRenameInfoEx` on disposable local NTFS while the pinned parent is held, for both no-replace creation and legacy-key replacement; capture exact Win32/NTSTATUS errors. Do not remove the parent sharing gate or claim handle-relative safety without that evidence.



## 2026-12-03 — integrated candidate and security-stack reconciliation

- Integrated candidate [PR #191](https://github.com/samjuniors/Orbit-Core/pull/191) is at `5c0e8c64f7b34e62d54e7cea9ac7bcb65236fe00` on `claude/funny-bell-sxccz9`. Exact-head workflow [#46938484022](https://github.com/samjuniors/Orbit-Core/actions/runs/46938484022) passed 7/7 (Ubuntu Python 3.10–3.13, Windows Python 3.12, and both MCP stress jobs).
- PR #191 remains OPEN / DRAFT with 19 review threads: 7 resolved, 12 unresolved; 11 are marked outdated. This is not independent security acceptance. Several unresolved threads concern POSIX candidate containment, source-snapshot digest privacy, and audit resource bounds.
- The newer Windows Setup / key-storage stack is separate: #206 → #207 → #208. #206 exact-head CI [#46935017342](https://github.com/samjuniors/Orbit-Core/actions/runs/46935017342) passed 7/7; #207 exact-head CI [#46935343851](https://github.com/samjuniors/Orbit-Core/actions/runs/46935343851) passed 7/7. #208 current head `30c6b57cb01da7ee5fd1c3020a42cdd1067a64d5` has no Actions run/status and is NOT TESTED. These security slices have not been integrated into #191.
- Do not treat #191's green CI as evidence for #206–#208, and do not treat component PR green CI as evidence for the integrated #191 candidate. Reconcile the stack only after #208 exact-head Windows CI and independent review; then rerun all relevant exact-head jobs on the resulting integrated candidate.
- v0.34.0 remains HOLD. No merge, release or install occurred.


## 2026-12-03 22:12 IST — live nightly reconciliation

### Canonical repository and release state

- Revalidated the canonical repository [samjuniors/Orbit-Core](https://github.com/samjuniors/Orbit-Core); default branch is `main`, current main SHA remains `fae73b3027c7ac88d1386754093014c960e1b321`.
- Live search returned 59 open pull requests and 11 open issues. The repository is public and the connected GitHub integration has admin/push permissions. Main branch metadata reports `protected=false`; branch protection is disabled and the rulesets endpoint returned an empty list. Do not assume required CI/review enforcement.
- Latest published prerelease remains v0.33.1; latest stable remains v0.30.0. No v0.34.0 release exists.

### Integrated candidate — PR #191

- [PR #191](https://github.com/samjuniors/Orbit-Core/pull/191) is OPEN / DRAFT, head `1e00fecd048804f6fd05255c80e34710f9b2665a`, base `main` at `fae73b3027c7ac88d1386754093014c960e1b321`.
- Exact-head workflow [#47079582630](https://github.com/samjuniors/Orbit-Core/actions/runs/47079582630) is complete and PASS 7/7: Ubuntu Python 3.10–3.13, Windows Python 3.12, and MCP subprocess stress Python 3.10/3.13. Windows ran 1,004 tests with 44 skipped and zero failures; release ZIP/MCP stdio smoke and 12 disposable upgrade rehearsals passed.
- Live review-thread query returns 19 threads: 7 resolved, 12 unresolved. The unresolved threads remain a release/security gate; do not auto-resolve them or equate outdated status with acceptance.
- [PR #191 review quota attempt](https://github.com/samjuniors/Orbit-Core/pull/191) previously returned the Codex review usage-limit message. No new independent Codex review or human security sign-off is recorded.

### Windows key-storage stack — corrected reconciliation

- [PR #208](https://github.com/samjuniors/Orbit-Core/pull/208) remains OPEN / DRAFT as a component PR at head `4ec7d295c5ea5f986753c41ebdb70be8c60a04aa`. Its exact-head workflow [#47061256712](https://github.com/samjuniors/Orbit-Core/actions/runs/47061256712) passed 7/7, including Windows Python 3.12 and both MCP stress jobs. Its earlier failure on `30c6b57` is superseded by this later head; do not describe the current #208 head as untested.
- The #206 → #207 → #208 repair stack was integrated into the PR #191 candidate through merge commit `e7de9299f2c4422b14018882a9a326ca4b77b24d` (parents `5c0e8c6` and `4ec7d29`), then candidate head `90f3d1b8bcb35d1890007ba5f45a747fd93707cd`; documentation-only follow-ups advanced #191 to `1e00fecd`. The integrated candidate's own exact-head CI is separately green as recorded above. The component PRs remain open drafts; their historical runs are not substitutes for candidate CI.
- #208 support is explicitly limited to local fixed NTFS. DPAPI CurrentUser fresh-profile/second-user/recovery, downgrade/source-snapshot continuity policy, and independent security review remain open.

### Remaining security stack and release blockers

- Issues #183, #184, #188 and #189 remain OPEN.
- PRs #196–#198 (Windows source/structural/candidate containment), #199 (source-audit HMAC evidence), and #200 (POSIX mission-lock parent trust) are a separate draft stack based on #195; do not imply those changes are integrated into #191. Their PR bodies do not establish current exact-head hosted CI for the latest heads. Revalidate each before integration.
- #191's remaining review findings include POSIX candidate-directory replacement, source-audit aggregate enumeration/read budgets, and findings-ledger path-contract consistency. Verify each against the current candidate before marking resolved.
- #188's 400-iteration / 1,600-child-process stress evidence remains useful but does not establish the original native crash root cause; keep the issue open for lifecycle review and recurrence monitoring.
- Keep v0.34.0 HOLD until independent human security review, the remaining #183/#184/#189 decisions, #188 disposition, fresh-profile/second-user/recovery acceptance, signed-in Claude Code/Codex/Antigravity acceptance, package/release provenance checks, and explicit owner go/no-go are complete.

### Environment and connector limitations

- Desktop Commander reports DESKTOP-4MRHICM and DESKTOP-AND1FUJ both OFFLINE. Remote Arc lists DESKTOP-AND1FUJ offline; its registered workspace roots do not include the Orbit Core F: workspace. No local source execution or owner-profile host acceptance was possible in this run.
- Orbit ChatGPT plugin connector is not exposed. GitHub and Notion integrations were used; do not claim Orbit plugin execution.
- Existing primary Microsoft/Windows API research for file sharing, DPAPI and handle-relative rename remains in the Notion research page. No new external research or benchmark claim was added in this run.

No merge, release, installation, deployment, paid spend, host permission change, or existing-profile migration occurred. Orbit Commander remains paused and out of scope.

## 2026-12-06 — live reconciliation: PR #209 containment and mutex hardening

- Canonical repository revalidated: https://github.com/samjuniors/Orbit-Core, default branch main at fae73b3027c7ac88d1386754093014c960e1b321. Live search returned 60 open PRs and 11 open issues. Latest published prerelease remains v0.33.1; latest stable remains v0.30.0. No v0.34.0 release exists.
- PR #209 is OPEN / DRAFT, branch fix/v034-183-security-review-containment, head f55bf7dfee6d08d6488f420addb1ce175f118b57, based on PR #191 branch at 1e00fecd048804f6fd05255c80e34710f9b2665a. Exact-head workflow #47514521994 completed 7/7 PASS on 2026-12-05. This is a stacked PR: #209 is NOT merged into #191.
- #209 contains Windows project-root containment for #183; pinned-handle-relative DB/key admission and DPAPI CurrentUser behavior for #184; least-privilege CreateMutexExW(MUTEX_SYNCHRONIZE) for #189; and Windows Setup/runtime/package synchronization. Connected Windows evidence in its PR body: full suite 1,023 tests / 74 skipped / 0 failures; mutex 7/7; source-key 29/29; MCP shared-DB stress 40/40. These are PR-recorded owner/device results plus exact-head CI, not independent security certification.
- PR #191 remains OPEN / DRAFT at 1e00fecd048804f6fd05255c80e34710f9b2665a, base main fae73b3. Its own exact-head workflow #47079582630 passed 7/7. It does not contain descendant #209 changes. Its review-thread reconciliation is not independent human security sign-off.
- Open issue search returned 11 issues; #183, #184, #188 and #189 remain OPEN. #188 original native crash root cause is not established despite clean stress sampling. #184 second-user DPAPI/recovery is blocked/not run; #189 cross-user/session/UAC acceptance is blocked/not run. Owner policy: fresh DPAPI-only profiles cannot downgrade to pre-DPAPI releases; no plaintext fallback; provide backup/restore guidance.
- Separate #196–#200 filesystem stack remains distinct and must not be assumed integrated. Review ancestry and exact-head CI before reconciliation.
- Host acceptance remains incomplete: Antigravity CLI package validation reported PASS but IDE GUI is unverified; authenticated Codex acceptance is blocked/not verified; Claude Code CLI was previously reported PASS but was unavailable in the later connected shell. No fresh host acceptance occurred in this run.
- PR #193 is OPEN / DRAFT, branch docs/live-handoff-20261128, prior head 35da7330ccead45289d1ff08451a0cdb7fac9bdd; previous exact-head CI #47154203286 passed 5/5. This update creates a new docs head and requires new exact-head CI.
- Main protection could not be verified; prior checks report unprotected main/no rulesets, while branch-protection API access was restricted. Require owner/admin verification and configure required CI/review before release.
- No connected local Windows execution or .orbit/SQLite inspection in this run. Orbit ChatGPT plugin connector is not exposed; GitHub and Notion integrations were used instead.
- Decision: keep #209, #191 and #193 draft. Keep v0.34.0 HOLD. No merge, tag, release, install, deployment, paid spend, profile migration or host permission change. Orbit Commander remains paused.

### Next actions
1. Obtain independent security review of #209, especially Windows root/ancestor handle identity, DPAPI/key/database admission, and named-mutex DACL/namespace behavior.
2. Run second-user DPAPI/recovery and cross-user/session/UAC acceptance on disposable Windows accounts/VMs.
3. Capture a native crash backtrace for #188 or document a defensible monitoring/disposition plan.
4. Reconcile #209 onto #191 deliberately; run fresh exact-head CI on the resulting integrated SHA.
5. Review #196–#200 ancestry and CI independently; do not bulk-merge.
6. Complete authenticated Codex and interactive Antigravity IDE acceptance; verify Claude Code again on the current package.
7. Verify main protection/rulesets and release provenance before v0.34.0 promotion.
