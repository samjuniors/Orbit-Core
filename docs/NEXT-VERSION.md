## 2026-12-01 22:25 IST — current v0.34.0 release gate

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

## 2026-12-01 — P0 Windows Setup module-load fix (verification pending)

The current #204 blocker is isolated to PowerShell module auto-loading in the Windows Setup policy probe, not an observed Group Policy setting.

- Exact diagnostic run [#46701497713](https://github.com/samjuniors/Orbit-Core/actions/runs/46701497713): Windows PowerShell 5.1.26100.33822. Unqualified `Get-ExecutionPolicy` failed with `CouldNotAutoloadMatchingModule`; explicit import of the Microsoft in-box module succeeded and reported MachinePolicy/UserPolicy=Undefined.
- Focused fix on PR #204 current head `6b090000cff3bc634f81eef8288bd174e183e198`: import the manifest from `$PSHOME\Modules\Microsoft.PowerShell.Security\Microsoft.PowerShell.Security.psd1` before policy inspection. Missing or unloadable module still fails closed. Group Policy scopes still block. No persistent policy change or Group Policy override.
- Regression tests use the same explicit manifest for before/after policy snapshots and assert import order. Failure-only diagnostics no longer emit runner identity/groups or temporary-folder ACLs.
- Exact-head push [#46703217478](https://github.com/samjuniors/Orbit-Core/actions/runs/46703217478) was queued at the last check. Await Windows Python 3.12 and all seven jobs before accepting.
- If #204 passes, backport the minimal change to #201 and re-sync #202–#204; then rerun exact-head CI for the combined stack. If it fails, inspect the Windows log; never skip the policy check or weaken fail-closed behavior.

### Remaining P0 release gates

1. Exact-head seven-job CI for the current #204 stack, then backport/re-sync and rerun.
2. Independent security review of #183 project-root containment, #184 source-audit key/digest lifecycle and #189 mission mutex/lock behavior.
3. Fresh Windows profile, second-user/profile, roaming-profile limitations and owner-profile host acceptance.
4. Validate SQLite's own database-open path separately; it is not changed by #204.
5. Claude Code, Codex and Antigravity signed-in acceptance; Codex 401 and Antigravity native acceptance remain unresolved.
6. Human review and release provenance: v0.33.1's annotated tag is unsigned even though its target commit is signed; future release acceptance must verify signed tags and artifact provenance.

**Release decision: v0.34.0 remains HOLD.** Green predecessor CI or constituent-commit local tests are not acceptance for the latest combined head. No merge or publication until all release and security gates are verified.


**Decision: v0.34.0 remains HOLD.** No merge or publication is approved by this checkpoint.

### P0 — fix the Windows stack-wide PowerShell policy test failure
- Exact-head #201 run [#46409121637](https://github.com/samjuniors/Orbit-Core/actions/runs/46409121637), #202 [#46414253527](https://github.com/samjuniors/Orbit-Core/actions/runs/46414253527), #203 [#46414309504](https://github.com/samjuniors/Orbit-Core/actions/runs/46414309504), and #204 [#46414685604](https://github.com/samjuniors/Orbit-Core/actions/runs/46414685604) all fail only in the Windows Python 3.12 unit job.
- The inherited #201 launcher test group fails because `Get-ExecutionPolicy` is discoverable but `Microsoft.PowerShell.Security` cannot be loaded (`CouldNotAutoloadMatchingModule`). Diagnose PowerShell version, module path/manifest and explicit module import on the hosted runner. Preserve the rule that policy verification failure blocks Setup; do not bypass Group Policy or skip the test.
- Exact evidence and diagnostic requests are recorded on [PR #201](https://github.com/samjuniors/Orbit-Core/pull/201) and [PR #204](https://github.com/samjuniors/Orbit-Core/pull/204).

### P0 — repair Windows DPAPI key path in #204
- #204 current branch head `968c1cb48e31d5f537e689203e4b174769eaae21` adds a failure-only Windows PowerShell diagnostic step and acceptance-record update; runtime fix remains `bef8e043`. Code-head Windows run #46700139868 completed with 995 tests, 8 failures, 1 error, 44 skips: all DPAPI key-storage/source-audit integration failures are gone and the four TokenOwner policy tests pass. All four Ubuntu jobs and both MCP stress jobs passed; only Windows failed on the inherited #201 PowerShell module-load tests. New exact-head push #46701497713 is queued; its failure-only step will capture PowerShell module import diagnostics without bypassing policy.
- Four new-key/legacy/concurrent key tests receive `None`; source-audit integration tests then error or return `HOLD_SOURCE_SNAPSHOT_KEY_UNAVAILABLE`.
- `load_windows_key()` swallows the underlying `OSError`/validation cause. Static review found that `_validate_security` compares the object owner to `TOKEN_USER`; Windows new-object ownership follows `TOKEN_OWNER`, which can differ and implicitly has `WRITE_DAC` ([Microsoft owner semantics](https://learn.microsoft.com/en-us/windows/win32/secauthz/owner-of-a-new-object), [TOKEN_OWNER](https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-token_owner)). An elevated CI token may create objects owned by BUILTIN\\Administrators, causing the current comparison to reject them. This is a leading hypothesis, not confirmed runner telemetry. Capture TokenUser, TokenOwner, actual object owner and DACL; if confirmed, accept only an explicitly trusted owner set and retain the DACL checks. Do not accept arbitrary group owners or weaken fail-closed behavior.
- Earlier constituent-commit local Windows results are not evidence for the combined head. Rerun all seven jobs after fixes.

### P0 — review the remaining security stack
- #200 POSIX lock-parent exact-head CI [#46363709397](https://github.com/samjuniors/Orbit-Core/actions/runs/46363709397) passed 7/7.
- #201/#202/#203/#204 are a stacked draft sequence; current heads are recorded in `docs/AGENT-HANDOFF.md`. The downstream stack must be green at its exact combined head before review can advance.
- Keep #183 open for supported-filesystem/descendant-open guarantees, #184 open for key-storage and SQLite-open-path boundary review, and #189 open for named mutex DACL/cross-user/session and POSIX parent trust.
- #191 remains draft with 19 review threads total (7 resolved, 12 unresolved); exact-head CI #46170262153 passed 7/7 but is not security approval.

### P1 — provider adoption and reliability
- #195 exact-head push CI [#46401277376](https://github.com/samjuniors/Orbit-Core/actions/runs/46401277376) passed 7/7. Claude Code 2.1.332/Opus 5.5 has one successful default-router multi-file scenario and one-step bypass; earlier instructions-only experiments failed (0/6), while the explicit slash command passed 3/3. Treat the new hook evidence as narrow, not broad proof.
- Codex CLI 0.166.0 returned 401; Antigravity multi-step headless execution remains blocked. Do not claim provider-neutral automatic adoption until each host has repeatable owner-profile evidence.
- #188 remains open: 400 iterations / 1,600 child processes passed in the prior sample, but the original native crash root cause is unknown.

### Governance and release provenance
- Main `fae73b3027c7ac88d1386754093014c960e1b321`; main CI #46105318966 passed 5/5. v0.33.1 prerelease published; v0.30.0 latest stable.
- Main has no rulesets and is unprotected. Enable required CI and independent human review before production merges.
- v0.33.1 annotated tag is unsigned even though its target commit is signed; add signed-tag verification to release policy.
- PR #193 current head `06f16252f78241e71e7a98d803c7fc8bb0e4c604` passed push and PR CI 5/5; the new handoff checkpoint will require fresh exact-head CI.
- No new product-scope decision, merge, install, deployment, paid spend or v0.34 release. Orbit Commander remains paused.

## 2026-11-29 06:06 IST — current v0.34.0 acceptance gate

**Decision: v0.34.0 remains HOLD.** No merge or publication is authorized by this checkpoint.

### Candidate and evidence
- Integrated draft [PR #191](https://github.com/samjuniors/Orbit-Core/pull/191), branch `claude/funny-bell-sxccz9`, head `cdc764762c06774293dad5e8e341e79b4a632661`, based on main `fae73b3027c7ac88d1386754093014c960e1b321`.
- Exact-head [CI #46170262153](https://github.com/samjuniors/Orbit-Core/actions/runs/46170262153) passed 7/7. The candidate has 59 MCP tools and four package artifacts whose SHA-256 sidecars were checked. Artifacts are not a published release.
- PR #191 remains draft with 12 unresolved of 19 total review threads (7 resolved); automated review comments are not independent human security approval. Signed-in Claude Code/Codex/Antigravity acceptance is not recorded.
- Windows descendant operations still use pathname opens followed by final-path verification. Do not describe this as fully handle-relative.
- Candidate #183 changes use 128-bit `FILE_ID_INFO` and fail closed where unavailable, but filesystem support and descendant-open semantics need independent acceptance.
- Candidate #184 uses locator-only `evidence_ref_sha256`; not merged to main.
- Candidate #189 uses a Windows global named mutex and POSIX per-user pinned directory/flock. Validate named-object namespace/DACL, ownership, temp-directory trust, and cross-user/session behavior.

### PR #192 — BLOCKED
- Head `538807a31cd274da1b3e8bf0c586900adc2288d9`, based on older candidate `a306a3025288b6a625e6ef15acf873b2a8ddeaec`; it diverges from #191 `cdc7647`.
- Exact-head [CI #46169632228](https://github.com/samjuniors/Orbit-Core/actions/runs/46169632228): five unit-matrix jobs fail before tests due to stale MCPB source parity; two stress jobs pass.
- Patch currently changes POSIX byte accounting only; Windows scan loop is unchanged while the regression is Windows-specific. Implement and test both platform paths, rebuild the bundle, reconcile to current #191 and rerun exact-head CI. Do not weaken parity.

### Reliability
- #188 stress artifacts independently show 400 iterations / 1,600 child processes on Ubuntu Python 3.10 and 3.13 with no failures or faulthandler reports. The original native crash root cause is still unknown; keep the issue open.
- #191 contains updater cancellation and bounded shutdown/join hardening, but this does not prove it caused or fully resolves the earlier crash.
- Keep the mission supervisor foreground-only and Codex CLI-only until actual Claude Code/Antigravity host adapters and permission/identity evidence are verified.

### Release channel and next order
- Main is `fae73b3027c7ac88d1386754093014c960e1b321`; `VERSION=0.33.1`, `NEXT_VERSION=0.34.0`. Main CI [#46105318966](https://github.com/samjuniors/Orbit-Core/actions/runs/46105318966) passed 5/5.
- v0.33.1 is published as a prerelease (2026-11-28 06:44:29 UTC); v0.30.0 remains latest stable. No v0.34.0 release exists.
- PR #193 documentation branch push and PR CI [#46171124858](https://github.com/samjuniors/Orbit-Core/actions/runs/46171124858) and [#46171129608](https://github.com/samjuniors/Orbit-Core/actions/runs/46171129608) both passed 5/5; its latest prior head was `d9e846a4f43b0dc20b459406d68e428c81fdf72f`.
- P0 order: repair #192 on both platforms and prove package parity; resolve #191 review threads; independent filesystem/security review of #183/#184/#189; document NTFS/ReFS/SMB support; complete signed-in host acceptance. Then owner go/no-go.
- Main is unprotected and no rulesets were returned; configure required CI and human-review enforcement before production merges.
- Remote Arc DESKTOP-AND1FUJ remains offline. No local tests, host-profile acceptance, `.orbit` or SQLite inspection occurred in this checkpoint. Orbit ChatGPT plugin connector is not exposed.

# Orbit Core — current v0.34 integration and acceptance gate (2026-11-28)

## 2026-11-28 22:53 IST — current release decision

**v0.34.0: HOLD.** The integrated draft [PR #191](https://github.com/samjuniors/Orbit-Core/pull/191) is at `cdc764762c06774293dad5e8e341e79b4a632661`; exact-head CI [#46170262153](https://github.com/samjuniors/Orbit-Core/actions/runs/46170262153) passed 7/7, including Windows Python 3.12 and the two MCP subprocess stress jobs. It remains a large draft with 12 unresolved of 19 total review threads (7 resolved), no human security approval and no signed-in owner-profile acceptance across Claude Code, Codex and Antigravity.

The latest Windows filesystem implementation checks the final path of an opened handle before returning it, but still performs descendant opens by pathname. Do not describe it as fully handle-relative. The accepted threat model and filesystem support matrix require independent review.

[PR #192](https://github.com/samjuniors/Orbit-Core/pull/192) is not ready to merge: exact-head CI [#46169632228](https://github.com/samjuniors/Orbit-Core/actions/runs/46169632228) fails all five test-matrix jobs before tests because the v0.34.0 Claude MCPB is stale relative to source. Its two stress jobs pass. Review comment [#7243062750](https://github.com/samjuniors/Orbit-Core/pull/192#issuecomment-7243062750) identifies an additional functional gap: the patch changes the POSIX byte-budget loop only, while its regression test runs on Windows and the Windows scan loop remains unchanged. Fix both implementations or split the platform-specific tests; rebuild the MCPB from exact source; never bypass strict package parity. PR #192 is based on the older `a306a30` candidate and diverges from current PR #191 head `cdc7647`; reconcile before integration.

Issue [#188](https://github.com/samjuniors/Orbit-Core/issues/188) has a verified clean sample of 400 iterations / 1,600 MCP child processes across Python 3.10 and 3.13 (100 enabled + 100 disabled per interpreter). This is not a root-cause determination; keep the issue open.

### Release channel

- v0.33.1 is now published as a prerelease (2026-11-28 06:44:29 UTC); latest stable remains v0.30.0.
- Main is `fae73b3027c7ac88d1386754093014c960e1b321`; main CI [#46105318966](https://github.com/samjuniors/Orbit-Core/actions/runs/46105318966) passed 5/5.
- No v0.34.0 release has been published. Candidate artifacts are not releases.
- Main is unprotected and no repository rulesets were returned. Do not assume CI or human-review enforcement at the repository level.

### Next execution order

1. Correct PR #192 Windows and POSIX aggregate byte accounting and test placement; rebuild the MCPB and prove strict source parity.
2. Reconcile PR #192 to current PR #191 head and rerun exact-head CI.
3. Close the 19 unresolved PR #191 review threads and obtain independent human security review.
4. Decide and document the Windows descendant-open threat model and supported NTFS/ReFS/SMB/filesystem matrix.
5. Complete signed-in Claude Code, Codex and Antigravity owner-profile acceptance.
6. Keep v0.34.0 on HOLD until all release acceptance, security, compatibility, package and human review gates are satisfied.

**Live release state:** main is `fae73b3027c7ac88d1386754093014c960e1b321`, `VERSION=0.33.1`, `NEXT_VERSION=0.34.0`. v0.33.1 is a published prerelease (2026-11-28); v0.30.0 remains stable. v0.34.0 is an unpublished draft candidate.

## Integrated candidate

[draft PR #191](https://github.com/samjuniors/Orbit-Core/pull/191), branch `claude/funny-bell-sxccz9`, head `a306a3025288b6a625e6ef15acf873b2a8ddeaec`, integrates project-aware audits/findings/readiness, resource-first specialists, skill lifecycle, Team Builder model recommendations, filesystem adapters, cybersecurity review planning, Claude lifecycle hooks and a foreground bounded mission supervisor. Exact-head [CI #46150444393](https://github.com/samjuniors/Orbit-Core/actions/runs/46150444393) passed seven jobs, including Windows Python 3.12 and Linux MCP stress jobs on Python 3.10/3.13. The PR remains draft; the green matrix does not certify the host adapters or security model.

[Draft PR #192](https://github.com/samjuniors/Orbit-Core/pull/192) is a focused stacked fix for source-audit aggregate byte accounting. It charges unreadable bytes before decoding, caps reads by the remaining budget, and reports `source_contents_read` from actual bytes read. PR #192 is stacked on #191 at head `538807a31cd274da1b3e8bf0c586900adc2288d9`. Its first CI run failed because the canonical runtime differed from the Claude plugin mirror; that text mirror is now byte-identical. The second exact-head run [#46169632228](https://github.com/samjuniors/Orbit-Core/actions/runs/46169632228) still fails the five test-matrix jobs before tests because the checked-in `ORBIT-Claude-Desktop-v0.34.0.mcpb` binary contains the old runtime. The two stress jobs were still running. The MCPB must be rebuilt from exact source and committed; no local build environment is available because the paired device is offline. Do not bypass strict package parity.

## v0.34 acceptance remains HOLD

- Windows descendant opens in `orbit_windows_fs.py` remain pathname-based after pinning; the reparse state is checked at pin time, not bound to every descendant open.
- Mission completion must require a run-bound verified source handoff, not merely `REVIEW_ACCEPTED` task status.
- The Codex adapter must bind rework feedback to the expected task key/revision at claim time.
- A verified STOPPED worker must not be followed by an automatic replacement while the charter remains active.
- The local `status` action needs a top-level status or a dedicated exit path.
- Updater shutdown must not block on a lifecycle lock held across cache filesystem I/O.
- REWORK verdict/evidence must be bound to the exact local runner `run_id`.
- Refresh `docs/RELEASE-ACCEPTANCE-v0.34.0.md` and `docs/SECURITY-REVIEW-PACKET-v0.34.md` to the exact integrated head; the current packet still scopes review to PR #186 rather than the complete candidate.
- Independent human security review and signed-in Claude Code/Codex/Antigravity acceptance are NOT DONE / NOT VERIFIED.

## Reliability gate

Issue [#188](https://github.com/samjuniors/Orbit-Core/issues/188) remains open. The controlled comparison passed 400 iterations / 1,600 MCP child processes with update checks enabled and disabled, and the updater now has explicit cancellation/join handling. The earlier native crash's root cause remains unknown. Keep the issue open for lifecycle review and recurrence monitoring.

## Execution and governance

The paired Remote Arc device is offline and the isolated workspace sync returned no eligible online device. No local `.orbit`/SQLite inspection or native host acceptance was possible. The Orbit ChatGPT plugin connector is not exposed; GitHub and Notion integrations were used. Rulesets returned empty and the branch-protection endpoint returned 403, so enforcement is unverified. Keep Orbit Commander paused.

## Next priorities

1. Fix and test the #191 security/correctness blockers.
2. Complete #192 CI and independent review.
3. Qualify Windows filesystem behavior on supported NTFS/ReFS/network-share configurations; fail closed where guarantees are unavailable.
4. Prove mission completion, stop, recovery and task-binding invariants with adversarial tests.
5. Resolve #188 with root-cause evidence or keep the limitation explicit.
6. Obtain human security review and owner acceptance before any v0.34 merge/release.

---

# Orbit Core — historical v0.33 integration and acceptance gate (2026-11-18)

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


## 2026-11-29 22:47 IST — v0.34 execution checkpoint

**Release decision: v0.34.0 remains HOLD.**

### P0 — source-audit aggregate byte budget

- [PR #194](https://github.com/samjuniors/Orbit-Core/pull/194) is the current fix, based on #191 head `cdc7647`; current head `c7b0abf3bd897c234c9ea64fd17a7a9a34f2f835` (7 commits / 5 files).
- POSIX and Windows loops now cap each read to the remaining aggregate budget and charge actual bytes immediately, including invalid UTF-8 or unstable files. `source_contents_read` reflects actual bytes read. A cross-platform regression uses three invalid UTF-8 files and an 8-byte budget; only 8 bytes should be consumed.
- CI now explicitly invokes `prepare_release_candidate.py --rebuild-content-drift`. The option is opt-in; default preparation still rejects content drift. The new test checks explicit opt-in and verifies the previous immutable bundle is unchanged.
- Exact-head CI [#46289349595](https://github.com/samjuniors/Orbit-Core/actions/runs/46289349595) is queued. Earlier run #46289283414 failed compile due a doubled line-continuation in the new test; corrected in current head. Do not claim pass until #46289349595 completes all 7 jobs.

### P0 — integrated candidate review

- [PR #191](https://github.com/samjuniors/Orbit-Core/pull/191) remains draft at `cdc764762c06774293dad5e8e341e79b4a632661`; exact-head CI [#46170262153](https://github.com/samjuniors/Orbit-Core/actions/runs/46170262153) passed 7/7.
- Nineteen review threads remain unresolved. Require independent human security review, filesystem/lock threat-model acceptance and signed-in Claude Code/Codex/Antigravity owner-profile acceptance.

### Superseded work and reliability

- [PR #192](https://github.com/samjuniors/Orbit-Core/pull/192) is based on stale #191 ancestor `a306a30`, with platform/test mismatch and failed strict MCPB parity. Keep open until #194 passes, then close as superseded with a cross-reference.
- [Issue #188](https://github.com/samjuniors/Orbit-Core/issues/188) remains open. The 400-iteration / 1,600-child sample is clean but does not identify the original native crash root cause.

### Governance / environment

- Main `fae73b3027c7ac88d1386754093014c960e1b321`; `VERSION=0.33.1`, `NEXT_VERSION=0.34.0`; main CI [#46105318966](https://github.com/samjuniors/Orbit-Core/actions/runs/46105318966) 5/5. v0.33.1 prerelease published; v0.30.0 latest stable.
- Main has no rulesets; branch-protection API returned 403. Remote Arc Windows device offline; no local tests or .orbit/SQLite inspection. Orbit ChatGPT plugin connector not exposed; GitHub and Notion were used.
- No merge, release, deployment, installation or paid spend. Keep Orbit Commander paused.


## 2026-11-29 23:00 IST — current PR #194 CI checkpoint

- [PR #194](https://github.com/samjuniors/Orbit-Core/pull/194) current head `0888b5b587eb73fd6680296aef3d4f3ee7491cfe`, 8 commits / 6 files, based on #191 head `cdc7647`.
- Four Ubuntu matrix jobs in [exact-head CI #46289548717](https://github.com/samjuniors/Orbit-Core/actions/runs/46289548717) passed; Python 3.12 log confirms the invalid-UTF-8 aggregate-budget regression passed (941 tests, 23 skips). Windows Python 3.12 and two MCP subprocess stress jobs were still running at this snapshot.
- Current branch also synchronizes the Claude Code plugin runtime snapshot to canonical source after prior run #46289349595 exposed a stale snapshot. Current-head CI must verify the fix.
- Earlier run #46289283414 failed Python compilation due test syntax, corrected before current head. Preserve these superseded failures in the evidence trail.
- [PR #193](https://github.com/samjuniors/Orbit-Core/pull/193) documentation head `7a5bb065d679e554500f7ace1e6fd1d7c27750ff`; run #46289421594 has four Ubuntu jobs passed and Windows still running.
- Keep v0.34.0 on HOLD; no merge or release until all exact-head jobs, human security review and host acceptance are complete.


## 2026-11-29 23:04 IST — v0.34 source-budget and release workflow checkpoint

- [PR #194](https://github.com/samjuniors/Orbit-Core/pull/194) head `b87da46953c8d79b9f368ba1deeed2ddf5a13013` (11 commits / 9 files), stacked on #191 head `cdc7647`.
- POSIX/Windows source audit now charges actual bytes immediately, caps reads to remaining budget, and has an invalid-UTF-8 regression. Claude Code plugin runtime snapshot is synchronized to canonical source.
- Candidate preparer has explicit `--rebuild-content-drift`; CI, manual release and exact-tag recovery workflows pass it explicitly. Default remains fail-closed. Tests cover explicit opt-in and immutable prior bundle preservation.
- Exact-head CI [#46289956270](https://github.com/samjuniors/Orbit-Core/actions/runs/46289956270) queued. Previous head #0888 run #46289548717 had four Ubuntu matrix jobs and both stress jobs passed; Windows was still running. Stress artifacts prove 400 iterations / 1,600 child processes across Python 3.10/3.13 returned 0, but do not prove original native crash root cause (issue #188).
- PR #193 current docs head `bc10b4d8d0c82fdc6f64c39601af35449a663e8b`; run #46289748202 in progress. Prior docs head `7a5bb06` passed 5/5.
- Keep all draft PRs pending exact-head CI and human review. v0.34.0 remains HOLD.


## 2026-11-30 06:57 IST — v0.34 acceptance checkpoint

**Release decision: v0.34.0 remains HOLD.**

### P0 — integrated candidate security review
- [PR #191](https://github.com/samjuniors/Orbit-Core/pull/191) remains draft at `cdc764762c06774293dad5e8e341e79b4a632661`; exact-head CI [#46170262153](https://github.com/samjuniors/Orbit-Core/actions/runs/46170262153) passed 7/7, but of 19 total review threads, 7 are resolved and 12 remain unresolved.
- Review the POSIX `openat2` post-open rename/write window: lookup confinement and post-write revalidation do not prevent a same-user move between open and write. Decide whether best-effort detection meets the accepted threat model or stronger write semantics are required.
- Review Windows descendant pathname opens/final-path verification; do not call this fully handle-relative. Validate NTFS/ReFS/SMB behavior and fail closed where guarantees are unavailable.
- Independently accept #183 filesystem identity/reparse behavior, #184 digest/key storage and #189 mutex namespace/DACL plus POSIX parent trust. Automated review comments are leads, not human security approval.

### P0 — source-audit budget and package parity
- [PR #194](https://github.com/samjuniors/Orbit-Core/pull/194) head `b87da46953c8d79b9f368ba1deeed2ddf5a13013`, based on #191. Exact-head [CI #46289956270](https://github.com/samjuniors/Orbit-Core/actions/runs/46289956270) passed **7/7**, including Windows and both MCP stress jobs.
- Cross-platform aggregate byte accounting, invalid-UTF-8 regression, Claude Code runtime snapshot sync and explicit candidate rebuild workflow are green. Keep strict package parity enabled. PR remains draft; review and stack integration still required.
- [PR #192](https://github.com/samjuniors/Orbit-Core/pull/192) is superseded but still open; close with a cross-reference only after #194 review.

### P1 — reliability, host acceptance and governance
- [Issue #188](https://github.com/samjuniors/Orbit-Core/issues/188) remains open. #194 stress jobs each passed 200/200 iterations on Python 3.10 and 3.13 (400 iterations / 1,600 child processes total); this sample does not establish the original native crash root cause.
- [PR #193](https://github.com/samjuniors/Orbit-Core/pull/193) docs head `47961697bb19e8eb80105b9f86f3717677c20194`; exact-head push/PR CI #46290013518 and #46290018744 passed 5/5. This checkpoint adds documentation commits; wait for their new exact-head CI.
- Complete signed-in Claude Code, Codex and Antigravity owner-profile acceptance. Disposable upgrade rehearsals are not native host acceptance.
- Main is `fae73b3027c7ac88d1386754093014c960e1b321`; v0.33.1 prerelease is published, v0.30.0 latest stable. Main reports protection disabled; configure required CI and human-review enforcement.
- Remote Arc is offline; no local Windows tests or `.orbit`/SQLite inspection occurred.

No v0.34 merge, publication, installation, deployment, paid spend or host permission change.


### 2026-11-30 07:06 IST — release tag verification
- [v0.33.1 release](https://github.com/samjuniors/Orbit-Core/releases/tag/v0.33.1) is still a prerelease with eight package/checksum assets. Its annotated tag object is `6c2af9f0659c577850381e78bcbbc22c2a229c66`, targeting main commit `fae73b3027c7ac88d1386754093014c960e1b321`.
- GitHub's tag verification result is `verified=false`, reason `unsigned`. The target main commit itself is signed/verified. Record the unsigned tag as a supply-chain/release-process risk; do not confuse a verified commit signature with a signed tag.

## 2026-12-01 06:54 IST — current acceptance order and release gate

**Release decision remains HOLD.** Do not merge the integrated v0.34 candidate or publish v0.34.0.

### P0 — review the stacked security work
- Review PR #196 (Windows source reads), #197 (structural inventory), #198 (candidate writes), #199 (canonical HMAC), #200 (POSIX lock parent), #201 (Windows Setup policy), #202 (POSIX key publication), #203 (Windows mutex interoperability), and #204 (Windows DPAPI key storage) in stack order. All are draft and none is merged.
- Exact current heads and evidence are recorded in `docs/AGENT-HANDOFF.md`. In particular, #201 current head `aebadd4`, #202 current `4dfa7be`, #203 current `dd0011c`, and #204 current `2a4d611` do not all have current-head CI. Earlier green runs on predecessor commits must not be represented as current-head green.
- #196 current head CI 7/7 (#46360497726); #197 7/7 (#46362928306); #198 7/7 (#46362959976); #199 7/7 (#46363160087); #200 7/7 (#46363709397).
- #201 predecessor head CI 7/7 (#46394654632); latest head has targeted native tests 8/8 but exact-head CI is unverified.
- #202 predecessor head CI 7/7 (#46395271896); current stack-sync head is not rerun. Linux review is narrow; Darwin `renameatx_np` race tests remain absent and SQLite open path is out of scope.
- #203 predecessor head CI 7/7 (#46395653500); current sync head is not rerun. Native 2/2 interop is same-account/session only; DACL/cross-user/session remain unverified.
- #204 current head `2a4d61152e14eb14c15b26b8e925ef1d5232add9` has no exact-head CI. Focused constituent Windows tests pass, but the combined stack was not rerun after the paired device went offline.

### P0 — integrate only after review
- PR #195 automatic Claude Code router is proven only for the tested Claude Code 2.1.332 / Opus 5.5 project-scoped case. Exact-head CI is absent. Codex is blocked by 401; Antigravity candidate multi-step run is blocked. Do not claim cross-host automatic orchestration.
- PR #194 source budget / package regeneration is exact-head CI 7/7. Keep strict parity. PR #192 is superseded; close with cross-reference only after #194 review.
- PR #191 is 7/7 but remains draft, with 12 of 19 review threads unresolved (6 outdated) and no independent security sign-off.
- PR #193 documentation head `b6f7663` has completed 5/5 on both push and PR workflows; this checkpoint will create a new docs head and require fresh CI.

### P1 — reliability, governance and release provenance
- #188 remains open: 400 iterations / 1,600 child processes passed in the sampled artifacts, but original native abort/SIGSEGV root cause remains unknown.
- Enable main branch protection and required CI + human review; prior API evidence showed protection disabled.
- Add signed annotated tag verification to release process. v0.33.1's annotated tag is unsigned even though target commit is signed.
- Complete signed-in owner-profile host acceptance and fresh-profile/second-user checks before release.

### Owner decision boundary
- Decision 002 (Helm retired; Orbit Core focus) remains ADOPTED.
- Decision 001 (release/versioning policy amendment) remains PROPOSED.
- No new product-scope decision and no v0.34 release authorization were made.


## 2026-12-01 — v0.34.0 acceptance order

**Release remains HOLD.** Do not merge the integrated candidate or publish v0.34.0 on the basis of green CI alone.

### Current verified progress
- #194 source-audit byte-budget enforcement and explicit reproducible bundle rebuild: exact-head CI 7/7.
- #201 Windows Setup discovery and PowerShell module-loading path: exact-head rerun 7/7; one first-attempt mission cold-resume failure passed on rerun and remains a flakiness lead.
- #204 Windows DPAPI source-key implementation: exact-head CI 7/7 (Windows 995 tests, 44 skipped); independent DPAPI/DACL/crash-durability and fresh-profile/second-user review remain.
- #205 proposes explicit per-launch consent before the process-scoped PowerShell policy override; exact-head CI is pending. This is a draft, not an accepted policy decision.
- #202 and #203 have predecessor green CI, but their current stack-sync heads still require exact-head CI.
- #193 documentation/handoff head passes 5/5 on both push and PR workflows.
- #191 integrated candidate has 19 review threads, 12 unresolved, and no independent human security approval.

### P0 — security and installer acceptance
1. Finish #205 exact-head Windows/Linux/stress CI; inspect the refusal/empty-input tests. Preserve Group Policy fail-closed behavior and make the local-policy override explicit and default-deny. Do not describe process-only Bypass as enforcing CurrentUser/LocalMachine.
2. Resolve #204 pre-existing/new write-handle sharing risk for the DPAPI key and its parent directory; add Windows adversarial tests and independent review. CurrentUser DPAPI is profile-bound; verify fresh profile and second-user behavior.
3. Re-run #202/#203 after stack synchronization; add Darwin atomic-publication tests and cross-user/session Windows mutex/DACL tests or explicitly fail closed/document unsupported scope.
4. Complete #183 project-boundary/reparse/identity review and #189 mission-lock parent/DACL review.
5. Keep #184 key identity and SQLite database data intact through migration; no migration of an owner's existing profile during CI.

### P1 — reliability, host compatibility and governance
1. Keep #188 open: 400 iterations / 1,600 child-process exits were clean in the sampled artifacts, but the original native crash root cause remains unknown.
2. Reconcile the full #196–#205 stack into #191 only through focused, reviewable changes; do not merge the 220-commit candidate as one unreviewed unit.
3. Complete signed-in owner-profile acceptance for Claude Code, Codex and Antigravity. Claude's tested scope is limited; Codex 401 and Antigravity headless denial remain blockers in the handoff.
4. Enable main branch protection and required CI/human review. Main currently reports `protected=false` and no repository rulesets.
5. Sign annotated release tags and verify tag provenance; v0.33.1's annotated tag is unsigned.

### Release gate
No v0.34.0 release until exact combined-head CI, Windows/macOS/Linux compatibility or explicit platform fail-closed limits, strict source/package parity, release asset/checksum verification, independent security review, owner-profile host acceptance, release notes, signed tag provenance, and explicit owner go/no-go are all evidenced. No paid services, deployments, installations or persistent host changes are part of this acceptance work.


## 2026-12-01 — Current v0.34 acceptance correction

This section supersedes earlier stale status snapshots; older dated entries remain historical.

- PR #192 is closed unmerged as superseded by #194. Keep review on #194, whose exact-head CI is 7/7.
- PR #201 exact-head rerun is 7/7 (Windows 971 tests, 39 skipped); one first-attempt mission cold-resume failure passed on rerun and remains a flakiness lead.
- PR #204 exact-head CI is 7/7 (Windows 995 tests, 44 skipped); independent key/parent write-sharing, DPAPI durability and fresh-profile/second-user acceptance remain.
- PR #205 current head `8fa4c221` adds a default-deny single-key consent prompt using absolute System32 `choice.exe`; exact-head workflow [#46709498437](https://github.com/samjuniors/Orbit-Core/actions/runs/46709498437) is running. Do not accept the superseded `07a057d` workflow as current-head evidence.
- PR #193 prior head `c761becd` passed both push and PR CI 5/5; this correction creates a new docs head and requires fresh exact-head CI.

### Release gate
v0.34.0 remains HOLD until exact current stack CI, independent security review, signed-in Claude Code/Codex/Antigravity owner-profile acceptance, supported-platform or explicit fail-closed evidence, strict source/package parity, release notes, signed annotated tag provenance and explicit owner go/no-go are complete. No deployment or paid spend.


## 2026-12-02 — Morning acceptance checkpoint

**Release decision: v0.34.0 remains HOLD.** This checkpoint supersedes the 2026-12-01 workflow-progress snapshot; older entries remain historical.

### Verified live baseline

- Main: `fae73b3027c7ac88d1386754093014c960e1b321`; main CI [#46105318966](https://github.com/samjuniors/Orbit-Core/actions/runs/46105318966) 5/5. Main remains unprotected; rulesets returned none.
- Inventory: 59 open PRs, 11 open issues. #192 closed unmerged as superseded by #194.
- v0.33.1 remains latest prerelease; v0.30.0 latest stable; no v0.34.0 release. v0.33.1 annotated tag is unsigned.

### Current exact-head evidence

- #193 docs head `0a7777d23f77725528e186d4ae1593b3afd1a1c7`: push #46710179535 and PR #46710193849 each completed 5/5, including Windows.
- #194 head `b87da46953c8d79b9f368ba1deeed2ddf5a13013`: CI #46289956270 7/7.
- #201 head `03a84fd28b6d37e138b5b799ec25c7ba9f8a7f6e`: rerun #46704871612 7/7; Windows 971 tests / 39 skips. One cold-resume failure passed on rerun; root cause unknown.
- #204 head `6b090000cff3bc634f81eef8288bd174e183e198`: CI #46703217478 7/7; Windows 995 tests / 44 skips; 12 disposable upgrades through v0.33.1.
- #205 head `8fa4c221c37bcaa64790cf81e5f4e15582ede216`: CI #46709498437 7/7; Windows 973 tests / 39 skips; 12 disposable upgrades through v0.33.1. Default-deny per-launch consent is a draft; not owner/security approved and not publisher provenance.
- #191 head `cdc764762c06774293dad5e8e341e79b4a632661`: CI #46170262153 7/7; 19 review threads, 7 resolved / 12 unresolved.
- #202/#203 exact current-head CI and Darwin/cross-user acceptance remain outstanding. #202's base is older than current #201 head; synchronize #202–#204 before combined-candidate acceptance.

### P0 acceptance actions

1. Synchronize #202–#204 onto current #201 head `03a84fd28b6d37e138b5b799ec25c7ba9f8a7f6e`, then run exact-head CI on the synchronized chain.
2. Independently review #183 filesystem containment, #184 DPAPI/key persistence and #189 mission-lock namespace/DACL/parent trust. Test existing and subsequent Windows write handles; distinguish static threat leads from reproduced exploits.
3. Review #205 process-only PowerShell Bypass consent and publisher provenance. Group Policy remains fail-closed; no persistent policy change.
4. Complete signed-in Codex and Antigravity acceptance. Claude Code acceptance is scoped to the tested PR #195 scenario only.
5. Keep #188 open: 400 iterations / 1,600 child processes were clean in sampled CI, but the original native crash root cause is unknown.
6. Enable main branch protection and mandatory checks/review; require signed annotated tags.

Remote Arc DESKTOP-AND1FUJ remains offline (last seen 2026-11-30 11:51:20 UTC); Desktop Commander has no connected device. No local Windows, fresh-profile, second-user or `.orbit`/SQLite test was run. v0.34.0 remains HOLD pending combined CI, independent security review, host acceptance, strict package parity and explicit owner go/no-go.


## 2026-12-02 — P0 stack integrity correction

**v0.34.0 remains HOLD.** This entry supersedes the earlier claim that #202–#204 were synchronized.

### P0 — repair the stacked branch lineage

1. Rebase/recreate [#202](https://github.com/samjuniors/Orbit-Core/pull/202) on current #201 head `03a84fd28b6d37e138b5b799ec25c7ba9f8a7f6e`. Live compare against #202 head `4dfa7be02f5530ae341f757fd4193853f7e8f6c0` is diverged (2 ahead / 2 behind); exact-head run [#46414253527](https://github.com/samjuniors/Orbit-Core/actions/runs/46414253527) failed.
2. Replay [#203](https://github.com/samjuniors/Orbit-Core/pull/203) on updated #202 and [#204](https://github.com/samjuniors/Orbit-Core/pull/204) on updated #203. Current #203 head run [#46414309504](https://github.com/samjuniors/Orbit-Core/actions/runs/46414309504) failed. Do not count #204's historical 7/7 as current combined-stack acceptance.
3. Run exact-head push and PR CI on each synchronized commit; verify Windows/Ubuntu, strict source/package parity and native host acceptance.
4. Add Darwin exclusive/no-replace publication tests and Windows cross-user/session mutex/DACL tests or document explicit fail-closed platform limits.

### P0 — DPAPI key storage boundary

Exact source inspection confirms write sharing remains enabled on the Windows parent and key-file handles. A DACL snapshot does not revoke pre-existing write handles. Do not simply flip a share flag while retaining path-based `MoveFileExW`: the rename may conflict with the held strict parent handle. Evaluate key-specific handle-relative stage creation and rename/replacement against the pinned parent, with fail-closed behavior. Add adversarial tests for an already-open writer and a subsequent writer open. Preserve existing key bytes/identity, legacy migration and SQLite DB-open behavior. This is a static hardening lead, not a reproduced exploit.

### Other gates

- #193 latest head `7eb523348126c9b6714dbb59a49a270171c8696e`: push and PR workflows both 5/5.
- #205 exact-head CI 7/7; explicit Setup consent remains draft pending owner/security review and publisher provenance.
- #191 exact-head CI 7/7; 19 review threads, 12 unresolved.
- #188 remains open: sampled stress is clean, but original native crash root cause is unknown.
- Main is unprotected; branch protection/required checks need a separate governance change.
- No merge/release/install/deployment/paid spend occurred. Keep v0.34.0 HOLD.

## 2026-12-02 23:05 IST — latest documentation CI correction

The preceding checkpoint's #193 head `7eb523348126c9b6714dbb59a49a270171c8696e` was superseded by this documentation update. Current branch head is `992bd93386d17da6420b03461237239686fa4a19`; exact-head push workflow [#46933214443](https://github.com/samjuniors/Orbit-Core/actions/runs/46933214443) completed **5/5 PASS**, including Windows Python 3.12. The previous PR-event run [#46786887587](https://github.com/samjuniors/Orbit-Core/actions/runs/46786887587) passed 5/5 on the prior head; no new PR-event run was returned yet. PR #193 remains draft.


## 2026-12-03 00:15 IST — P0 Windows key-storage acceptance checkpoint

**Release decision: v0.34.0 remains HOLD.** This section supersedes the earlier #208 “in progress” wording.

### Current exact state

- Main remains `fae73b3027c7ac88d1386754093014c960e1b321`; latest prerelease v0.33.1, latest stable v0.30.0; main CI [#46105318966](https://github.com/samjuniors/Orbit-Core/actions/runs/46105318966) 5/5.
- Live inventory: 180 branches, 60 open PRs, 11 open issues. No rulesets were returned; main branch-protection read returned 403.
- [PR #208](https://github.com/samjuniors/Orbit-Core/pull/208) is OPEN / DRAFT on #207 head `26cf7ef`. New code head is `30c6b57cb01da7ee5fd1c3020a42cdd1067a64d5`.
- Previous #208 head `3352efb` exact-head CI [#46940913309](https://github.com/samjuniors/Orbit-Core/actions/runs/46940913309) failed Windows Python 3.12 (1,000 tests, 44 skips, 4 failures, 4 errors); four Ubuntu jobs and two MCP stress jobs passed.
- Follow-up `30c6b57` narrows no-write sharing to the final DB parent, retains no-delete pins on ancestors, corrects mock callback signatures and concurrent legacy-migration expectations, and adds an ancestor-write compatibility test. **No exact-head CI or combined status is available for this commit; it is NOT TESTED.**
- Remote Arc and Desktop Commander devices are offline; no local Windows test run occurred. GitHub API commit/ref writes plus PR close/reopen did not produce a new Actions run in this session.

### P0 next steps

1. Run full Windows CPython 3.12 suite on exact commit `30c6b57cb01da7ee5fd1c3020a42cdd1067a64d5`, then verify all seven jobs and strict MCPB/package parity.
2. If tests fail, preserve logs and diagnose the underlying key-load exception without returning sensitive filesystem paths or DPAPI data.
3. Independently review the sharing boundary and path-based MoveFileExW publication. Keep the stated local-NTFS-only support boundary.
4. Test fresh profile, second user, recovery and crash interruption; do not migrate an existing user key until those gates pass.
5. Keep #184 open and v0.34.0 HOLD pending all gates. No merge or release based on source inspection alone.


### Windows DPAPI publication — handle-relative rename experiment

Microsoft's Win32 [FILE_RENAME_INFO](https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-file_rename_info) permits a directory handle in `RootDirectory` when the destination name is relative, through `SetFileInformationByHandle`. The WDK [FILE_RENAME_INFORMATION](https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/ntifs/ns-ntifs-_file_rename_information) documents an internal target-directory open requesting `FILE_WRITE_DATA | SYNCHRONIZE`. This may conflict with #208's final-parent no-write sharing mode. Test on disposable NTFS before changing implementation; keep path-based `MoveFileExW` as an unresolved limitation until exact behavior is proven.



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

## 2026-12-06 — v0.34 security stack checkpoint

- PR #209 head f55bf7d passed exact-head CI 7/7 (workflow #47514521994); it remains draft and is stacked on PR #191, not integrated into it.
- PR #191 head 1e00fecd independently passed 7/7 (workflow #47079582630); it does not include #209.
- #209 records Windows containment, DPAPI/key admission and least-privilege mission mutex work. PR-recorded Windows results are 1,023 tests / 74 skips / 0 failures; focused mutex 7/7; source-key 29/29; MCP stress 40/40. Independent review, second-user/recovery and cross-user/session/UAC acceptance remain incomplete.
- #183/#184/#188/#189 remain open. Separate #196–#200 stack is not integrated.
- Next: independent security review, disposable second-user/session acceptance, native #188 backtrace/disposition, deliberate #209-to-#191 integration with fresh exact-head CI, authenticated Codex and Antigravity IDE acceptance, and branch protection.
- v0.34.0 remains HOLD; no merge or release.
