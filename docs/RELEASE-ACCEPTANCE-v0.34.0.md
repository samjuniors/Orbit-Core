# v0.34.0 — Release candidate acceptance record


## 2026-12-01 — failure-only PowerShell diagnostics

- CI commit [`843254c`](https://github.com/samjuniors/Orbit-Core/commit/843254cf585cee57f4c6d366225396bccfe80bbb) adds a Windows-only, failure-only diagnostic step after the unit suite. It reports PowerShell version, PSHOME, PSModulePath, process policy preference, current identity, available `Microsoft.PowerShell.Security` module paths, explicit `Import-Module` error details, and LOCALAPPDATA/TEMP ACLs.
- The diagnostic step is `continue-on-error`; it does not alter the Setup launcher, skip the Group Policy check, or bypass execution policy. It runs only after a Windows test failure.
- Exact-head push [#46701405197](https://github.com/samjuniors/Orbit-Core/actions/runs/46701405197) is queued. Use its diagnostic output to resolve the remaining #201 module-load failure, then rerun all seven jobs on one exact combined head.
- v0.34.0 remains HOLD; no merge or release.


## 2026-12-01 — TokenOwner correction result (release HOLD)

- Code commit [`bef8e043`](https://github.com/samjuniors/Orbit-Core/commit/bef8e0431c6e78ec3eddc043faa74c9e6e1c36a4) queries both TOKEN_USER and TOKEN_OWNER. Object ownership is accepted only when it is the current user or matches the token default owner and that owner is an explicitly trusted BUILTIN\\Administrators/SYSTEM SID. Arbitrary group owners remain rejected; the full DACL write-principal check remains. Four platform-independent policy tests were added and passed in the Windows run.
- Exact-head Windows job in [push run #46700139868](https://github.com/samjuniors/Orbit-Core/actions/runs/46700139868) completed: **995 tests, 8 failures, 1 error, 44 skips**. The previous four DPAPI key-storage failures and two source-audit integration failures are gone. The remaining eight failures plus one error are only the inherited #201 Setup policy tests because `Microsoft.PowerShell.Security` cannot load `Get-ExecutionPolicy`.
- Ubuntu Python 3.10–3.13 and MCP stress Python 3.10 passed; MCP stress Python 3.13 was still in progress at this snapshot. Overall CI is not green.
- This strongly supports the TOKEN_OWNER correction on the hosted runner, but actual TokenUser/TokenOwner/object-owner telemetry was not captured. Keep the exact cause as inferred, not directly observed.
- Next P0: fix the #201 PowerShell module-loading issue without bypassing policy, then rerun all seven jobs on the latest combined head. PR #204 remains OPEN / DRAFT; v0.34.0 remains HOLD. No merge or release.


## 2026-12-01 — exact combined-head CI and DPAPI review (release HOLD)

**Current PR:** [#204](https://github.com/samjuniors/Orbit-Core/pull/204)  
**Previously inspected head:** `2a4d61152e14eb14c15b26b8e925ef1d5232add9`  
**Exact-head CI:** [#46414685604](https://github.com/samjuniors/Orbit-Core/actions/runs/46414685604)

The exact combined head has **6/7 jobs passed**: four Ubuntu Python jobs and both MCP stress jobs passed; Windows Python 3.12 failed. The Windows unit job ran 991 tests and reported **13 failures, 2 errors, 44 skips**. Do not reuse constituent-commit local Windows results as acceptance for the combined head.

### Windows failure group A — inherited Setup policy probe
- Eight test failures plus one error recur on exact-head runs for #201 [#46409121637](https://github.com/samjuniors/Orbit-Core/actions/runs/46409121637), #202 [#46414253527](https://github.com/samjuniors/Orbit-Core/actions/runs/46414253527), #203 [#46414309504](https://github.com/samjuniors/Orbit-Core/actions/runs/46414309504), and #204 #46414685604.
- PowerShell finds `Get-ExecutionPolicy` in `Microsoft.PowerShell.Security` but cannot load the module (`CouldNotAutoloadMatchingModule`). The Mark-of-the-Web test's baseline `Get-ExecutionPolicy -List` command also exits 1.
- Diagnose hosted-runner PowerShell version, `PSModulePath`, module manifest path and explicit `Import-Module Microsoft.PowerShell.Security -ErrorAction Stop` error. Preserve fail-closed Group Policy behavior; do not skip the policy check.

### Windows failure group B — CurrentUser DPAPI key path
- Four `test_windows_source_key` tests receive `None` for new-key creation, legacy raw-key migration, concurrent creation and concurrent migration.
- `test_source_snapshot_key_persists_privately` errors on `len(None)`; confirmed source reconciliation returns `HOLD_SOURCE_SNAPSHOT_KEY_UNAVAILABLE`.
- The public loader catches `OSError`, `ValueError` and `ctypes.ArgumentError`, collapsing the root cause to `None`. Static review found `_validate_security` compares the object owner with `TOKEN_USER`, but Microsoft documents that new-object ownership follows the token default owner SID (`TOKEN_OWNER`), which can differ and implicitly has `WRITE_DAC` ([owner semantics](https://learn.microsoft.com/en-us/windows/win32/secauthz/owner-of-a-new-object), [TOKEN_OWNER](https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-token_owner)). The implementation now allows either the current user or an object owner matching the token default owner only when that default owner is an explicitly trusted built-in SID (Administrators/System); it still rejects arbitrary group owners and retains the full DACL check. Platform-independent policy tests cover user, trusted group, untrusted group and owner/token mismatch. The hosted runner's actual TokenUser/TokenOwner/object-owner telemetry is still required to confirm this resolves the CI failure.
- Do not weaken path, owner or DACL checks to make CI green. Add an explicit hosted-runner security-descriptor test and preserve refusal of untrusted write principals.

### DPAPI and filesystem guarantee wording
- Current code uses CurrentUser DPAPI: no `CRYPTPROTECT_LOCAL_MACHINE`, `CRYPTPROTECT_UI_FORBIDDEN`, NULL prompt structure, same optional entropy for protect/unprotect, and `LocalFree` for DPAPI buffers. Microsoft documents same-logon-credential / usually same-computer behavior with a roaming-profile exception; this is profile-bound protection, not absolute machine binding. Fresh-profile, second-user and roaming-profile recovery remain NOT VERIFIED.
- The prompt-based DPAPI flow is deprecated for removal in April 2027; NULL prompt structure is the documented non-interactive path. Do not introduce prompt-based protection.
- Microsoft documents that `GetSecurityInfo` returns a security-descriptor snapshot from a handle but does not handle concurrent descriptor-change races; keep failures fail-closed and do not describe the call as freezing the DACL.
- `MOVEFILE_WRITE_THROUGH` documents waiting for the move and a flush guarantee for copy-and-delete moves; the API page does not state a universal atomic-rename guarantee. Keep atomicity and durability as separate claims. Validate same-directory/same-volume local NTFS behavior with concurrent-reader and forced-termination tests; do not generalize to ReFS/SMB.

References: [CryptProtectData](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata), [CryptUnprotectData](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptunprotectdata), [GetSecurityInfo](https://learn.microsoft.com/en-us/windows/win32/api/aclapi/nf-aclapi-getsecurityinfo), [MoveFileExW](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-movefileexw).

**Disposition:** PR #204 remains OPEN / DRAFT. The combined head is not CI-green, independent security review is not complete, and fresh-profile/second-user acceptance is not verified. v0.34.0 remains HOLD; no merge or release.

## 2026-11-30 - Windows DPAPI key and Setup policy follow-ups (release HOLD)

- Draft PR #204 implementation commit `e4dfebc95a7a2533f6c37fa83ad25b3a05d5781b`, code stack-sync commit `3715e316cce5991801c38d0ffc4bd2146dfd51e7`, current head `a2ad2cb9ea7de2a8808411906589861f479f3770` adds Windows CurrentUser DPAPI storage for the source-audit key, atomic legacy raw-key migration preserving the exact key bytes, exclusive staging and write-through publication. Original configured DB path admission requires absolute local NTFS, pinned ancestors, regular single-link files, current-user ownership and no untrusted DACL write access. SQLite's database-open path remains unchanged.
- Native Windows CPython 3.12.10 constituent-commit evidence: Windows DPAPI/key 13/13; source audit 12 pass/3 skips; Windows filesystem 30/30; protocol 10/10; mission interop 2/2; release CLI 11/11; plugin suite 5/5; universal 31 pass/2 skips. Strict bundle and readiness passed; ZIP verification and disposable 59-tool stdio smoke passed on the pre-sync candidate only. Combined-head rerun and ZIP regeneration are pending. MCPB SHA-256: `139aea5fe60b3e9ab3fcab640e0748950c93fd9a9ad329c00297f38824527eb5`.
- Focused tests were run on the constituent commits before stack-sync head `3715e31`; combined-head rerun is pending because the paired Windows device went offline. Full local unittest suite timed out at 120 seconds; exact-head CI and independent review are pending. DPAPI is bound to the current Windows user profile. Fresh-profile and second-user acceptance are NOT VERIFIED. The SQLite opening path is not changed.
- Stack now includes PR #201 head `aebadd403d294282776965b03973a040e024f329`, PR #202 head `4dfa7be02f5530ae341f757fd4193853f7e8f6c0`, and PR #203 head `dd0011c4a6d6728f6f19d0b684225344b9a37cb2`. PR #201 adds a Group Policy refusal and disclosed child-process-only PowerShell Bypass. Native discovery/policy tests 8/8 pass; actual GPO-managed host and fresh-profile tests are not run. Combined-head rerun is pending because the paired device went offline.
- PRs #200–#204 remain draft/unmerged. Notion hub and cross-agent handoff were updated 2026-11-30. Exact-head hosted CI and independent review remain pending; issues #183/#184/#188/#189 remain open as applicable. v0.34.0 **HOLD**; no merge, release, install or deployment is authorized.


## 2026-11-30 - Later draft stack evidence (release HOLD)

- #200 POSIX lock-parent exact-head CI: [46363709397](https://github.com/samjuniors/Orbit-Core/actions/runs/46363709397), 7/7 PASS at `759009985eaef9f1c8afff0ed6d58d8a59c8fdb3`.
- Later drafts: #201 (`de98599e61e43af41005063940fdbb1695e8a77e`) narrows Windows one-click Setup interpreter discovery. #202 (`930bccf7e86a40261500cb40a3d8fa3f8abc3190`) atomically publishes the POSIX source-audit key. The Windows interop follow-up keeps old and new supervisors on the same Global lock protocol. Do not substitute any older package or CI result for the exact final head.
- Native Windows CPython 3.12.10: Setup discovery 5/5; same-account Windows upgrade exclusion 2/2; source audit 12 passed/8 skipped (including Linux-only source key tests); MCP protocol 10/10. Local full suite on #201: FAIL (968 collected, 57 failures, 68 skips; Git fixture setup reported missing `GIT_CONFIG_VALUE_0`). Disposable ZIP/MCP stdio smoke exposed 59 tools; does not certify IDE behavior.
- Open: Windows audit-key migration, staging and original-path admission, Windows lock DACL and other-account/session verification, independent #183 review, #188 original crash root cause, fresh Windows profile and all candidate native-host acceptance. Notion was not reverified. Release remains HOLD.

**Status:** REVIEW HOLD — draft PR #191; not merged or published
**Repository:** samjuniors/Orbit-Core
**Branch:** claude/funny-bell-sxccz9
**Reviewed source HEAD:** `a306a3025288b6a625e6ef15acf873b2a8ddeaec`
**Version metadata:** VERSION=0.34.0, NEXT_VERSION=0.35.0
**Decision authority:** Owner approval is required for PR/merge, release version bump, installation, host configuration and publication.

This record separates implementation evidence from security certification, native-host acceptance and publication. It does not authorize those actions.

## Current gate summary — 2026-11-28

- Exact-head GitHub Actions run [#46134522074](https://github.com/samjuniors/Orbit-Core/actions/runs/46134522074): Linux Python 3.10/3.11/3.12/3.13 unit jobs and both MCP subprocess stress jobs **PASS**; Windows Python 3.12 unit/MCP and historical-upgrade job **IN PROGRESS** at this record update.
- Local Windows Python 3.13 full suite on the immediately preceding code head `f8aea07`: **922 tests passed, 67 skipped, 0 failures** in 233.746 seconds. The exact current head `beda7af` then passed the focused filesystem/agent-factory/Windows adapter set: **51 tests, 21 skipped, 0 failures**; this includes the platform-independent openat2 ABI allowlist test.
- `prepare_release_candidate.py` on `beda7af`: **PASS**, `generated=false`, bundle SHA-256 `ad138047fdb21795d66489c836cb664017927755c36476742ee80d023c7ca1c6`.
- `check_release_readiness.py`: **PASS**.
- `check_version.py --strict-bundle`: **PASS**.
- Antigravity plugin and Plugin Suite rebuilt from current source; `build_release.py --verify`: **PASS**. Universal Setup SHA-256 `9a4643eb3b61f56f26a36dd16053f4ff48de1af91de787d5968192fd6c8c602f`; Antigravity ZIP SHA-256 `08b76778e1f02c9ea4c15fe0289303117401b3ec577ea48265d221c6f7c4c282`; Plugin Suite ZIP SHA-256 `ad62c1c1601dcdc089a89943bf89f06908a2006634ac13a51af6c2c6755f1964`.
- `smoke_release_zip.py`: **PASS**, 59 tools; this is a disposable install/stdio smoke test, not a real IDE, desktop UI or browser test.
- POSIX confirmed candidate writes now fail closed unless Linux 5.6+ `openat2` is available on an allowlisted 64-bit ABI. The project root must be owned by the effective user and not group/other writable; `.orbit`, `.orbit/agent-candidates` and the candidate directory must be owned by that user with mode 0700. Existing projects with a 0755 `.orbit` need its permissions corrected before confirmed candidate writes; previews remain available. Same-UID post-create renames are explicitly outside the OS security boundary and are reported by a best-effort post-write check.
- CodeRabbit's review of prior head `6538313` reported 22 Major findings. The owner recorded fixes for three Codex findings and selected CodeRabbit findings, but 19 Major findings and lower-severity comments from that review remain untriaged. A fresh CodeRabbit review request was rate-limited; Codex review could not run because a repository review environment is not configured.
- Open privacy follow-up: `orbit_source_audit.inventory_snapshot_sha256` remains an unkeyed content-derived digest persisted in the readiness ledger. It needs a locally persisted key or a redesigned non-content-derived identifier; the per-process HMAC in the security-review planner does **not** fix this separate field.
- Independent human security review: **NOT DONE**. Signed-in native-host acceptance (Codex, Claude Code, Antigravity): **NOT VERIFIED**.
- Publication and merge: **NOT APPROVED**. Keep PR #191 in draft; do not publish while security/review gates remain open.

The full-suite result above is one commit behind the exact current head; the latest head has focused local validation plus the exact-head CI matrix in progress.

## Capability acceptance

| Capability | Current result | Evidence / limitation |
|---|---|---|
| Project structure discovery | IMPLEMENTED / Windows adapter tested | Win32 directory handles are pinned without delete sharing; child reparse points are rejected. A raced/unsafe path makes the scan INCOMPLETE. |
| Source-content audit | IMPLEMENTED / Windows adapter tested; POSIX adapter added | Windows reads use pinned ancestors and no-delete-share leaf handles. POSIX reads use a pinned root descriptor, descriptor-relative directory traversal and O_NOFOLLOW leaf opens. Both reject multiply-linked files; raw source is not returned or persisted. POSIX regression tests passed in exact-head Linux CI. |
| Findings ledger and reconciliation | IMPLEMENTED / TESTED | Stable finding identity, scope separation, review/disposition and revision-guarded task linking; no automatic task creation from unreviewed findings. |
| Audit-to-plan preview | IMPLEMENTED / TESTED | Read-only planning and dependency previews; consequential task creation requires review/confirmation. |
| Specialist candidate | IMPLEMENTED / Windows tested; POSIX adapter added | Windows uses pinned Win32 handles. POSIX uses root-relative openat2 exclusive creation on allowlisted 64-bit Linux ABIs, with private-directory ownership/mode checks; unsupported systems remain preview-only. Same-UID post-create renames are outside the OS boundary and are reported as unverified. POSIX regression tests passed in exact-head Linux CI; no host agent is registered, installed or activated. |
| Claude Code lifecycle adapter | Adapter IMPLEMENTED / synthetic smoke PASS | Optional hooks are not auto-loaded. Actual native Claude Code event delivery remains NOT VERIFIED. |
| Model selection | ADVISORY ONLY | Host-reported model names inform recommendations. Orbit does not switch the active model, provider or account. |
| Quota/capacity | ADVISORY / UNKNOWN without host evidence | Caller-reported context/rate/worker signals are not authoritative subscription quota or billing telemetry. |
| Checkpoint/recovery context | IMPLEMENTED / TESTED | Readiness, finding and resume state are revision/scope-aware. |

## Verification matrix

| Gate | Result | Evidence |
|---|---|---|
| Windows filesystem adapter | PASS | Nine Windows-specific tests cover junction swaps, hard-link insertion, directory rename denial, safe scanning and exclusive candidate creation. |
| Focused Windows integration | PASS | 56 tests across filesystem adapter, project/source audit, readiness, installer and protocol validation; four skips are OS symlink-creation restrictions. |
| Installer runtime inventory | PASS | Installer includes orbit_windows_fs.py and orbit_posix_fs.py; disposable install planning verifies both are shipped. |
| Python / GUI compilation | PASS | Focused py_compile completed without errors. |
| Full Windows test suite | PASS | Python 3.12: 858 tests, 46 skipped, zero failures after the plugin README and canonical package-inventory changes. POSIX-only tests are skipped on Windows; remaining skips are platform-specific or require symlink privileges. |
| Exact-head GitHub CI | PASS | Review head `92d9eb961f24725ef090bd3b3c89e786b0e4a790`; run [#45992428500](https://github.com/samjuniors/Orbit-Core/actions/runs/45992428500) passed 5/5: Ubuntu Python 3.10/3.11/3.12/3.13 and Windows Python 3.12. |
| Claude Code plugin directory validation | PASS WITH WARNING | Plugin manifest and marketplace validate; plugin-specific README and marketplace install command are included from canonical source. The validator reports only the non-blocking missing listing-icon warning. |
| Independent review packet | PREPARED / REVIEW NOT DONE | [SECURITY-REVIEW-PACKET-v0.34.md](SECURITY-REVIEW-PACKET-v0.34.md) defines the threat model, adversarial checklist and required report. A qualified independent reviewer has not yet returned findings. |
| Release packaging / ZIP smoke | PASS | Disposable copy built the 0.33.1 candidate MCPB, passed readiness and strict bundle parity, generated all three ZIP packages/checksums, and passed extracted ZIP/MCP stdio smoke with 58 tools. No tracked/published artifact was modified; this is not a v0.34 release. |
| Independent security review | REQUIRED | Review Win32 API semantics, POSIX path traversal/writes, network shares, unusual filesystems and concurrent mutation. |
| Claude lifecycle native integration | NOT VERIFIED | Synthetic adapter payload tests pass and the plugin directory validates. A session-only native host smoke did not complete under the current Claude CLI provider configuration; no active plugin or user settings were changed. Hook event delivery remains unverified. |
| Active model switching | NOT IMPLEMENTED | Current router recommends models; it does not switch active host models. |
| Public release / native host certification | NOT APPROVED / NOT VERIFIED | Draft PRs #182, #186 and #187 are open; no merge, version bump, tag, release, plugin install, hook activation or live host certification. |

## Security implementation notes

The Windows adapter pins each traversed directory using a Win32 handle opened without FILE_SHARE_DELETE. Leaf opens use FILE_FLAG_OPEN_REPARSE_POINT; reparse points and files with multiple hard links are rejected. Candidate writes use CREATE_NEW beneath the pinned, resolved parent chain. POSIX candidate writes use an opened root descriptor, dir_fd-relative directory creation, O_NOFOLLOW, and exclusive O_CREAT|O_EXCL leaf creation. POSIX structural inventory and source-content audit now use descriptor-relative traversal. The source audit pins the root, reopens each directory component with O_NOFOLLOW, opens source leaves relative to held directory descriptors, rejects non-regular/multiply-linked files, and enforces a total entry bound. POSIX regression tests passed in exact-head Linux CI; independent security review remains pending.

This is a tested containment design, not a formal proof or independent security certification. Network shares and filesystems with different handle/share semantics have not been certified; keep those environments out of the supported claim until reviewed.

## Remaining exit criteria

1. Obtain independent security review of both platform adapters, including concurrent mutation, reparse-point semantics, hard links, supported filesystem boundaries and failure behavior.
2. Preserve the exact-head Linux/Windows CI evidence; rerun after any source or test change.
3. Validate Claude Code lifecycle hooks in a disposable plugin installation without changing the owner's active plugin.
4. Keep model routing advisory unless a supported host API for observing and switching the active model is verified and separately authorized.
5. Only after those gates, prepare a reviewed release branch: update VERSION/NEXT_VERSION, installer/runtime version declarations, CHANGELOG, README/quickstart and this acceptance record together.

**Historical verdict for the earlier development-hold checkpoint:** Windows structural/source scanning and specialist-candidate creation were enabled through handle-pinning adapters; POSIX structural/source traversal had descriptor-relative implementations. The earlier 858-test Windows suite (46 skipped), 5/5 CI, disposable package/MCP smoke and Claude plugin directory validation passed. The current status is superseded by the dated integrated-candidate and current gate summaries above; do not treat this historical hold as the latest status.

## 2026-11-28 — Integrated v0.34.0 release candidate

Branch `claude/funny-bell-sxccz9`, based on main `fae73b3`. Merges context-aware intelligence, filesystem security (PR #186), mission supervisor with the #189 lock fix (PR #187), security review planner (PR #182), resource-first specialists (PR #181), skill lifecycle (PR #180) and Team Builder model routing (PR #179). Conflicts were additive (installer runtime list, tool inventory, tests); no test was dropped. Adds the 128-bit FileIdInfo root identity for #183 and bumps VERSION to 0.34.0 / NEXT_VERSION to 0.35.0.

Linux cloud container, disposable worktrees:

| Check | Result |
|---|---|
| `check_release_readiness`, `check_version --strict-bundle`, `prepare_release_candidate` (`generated=false` after regeneration) | PASS |
| Full unit suite | PASS (886 passed, 19 skipped; Windows-only tests skipped here) |
| `build_release --verify` (3 ZIPs), `smoke_release_zip` | PASS, 59 tools |
| Upgrade rehearsal from v0.32.0 and v0.33.0 (codex + antigravity) | PASS |
| Exact-head Linux/Windows CI on `841d784` ([run #46105837103](https://github.com/samjuniors/Orbit-Core/actions/runs/46105837103)) | PASS 5/5 |
| Windows FileIdInfo and mission-mutex tests on a real Windows PC (owner's DESKTOP-4MRHICM, Python 3.13, disposable clone of `841d784` in %TEMP%, deleted after) | PASS: `tests.test_windows_fs` 12/12 including both 128-bit file-ID tests; `tests.test_autopilot_mission` 22 run, 0 failed, 7 POSIX-only skipped, including `test_second_supervisor_is_held_by_exclusive_process_lock` on the named-mutex path |
| Independent human security review | NOT DONE |
| Signed-in host acceptance (Codex, Claude Code, Antigravity) | NOT VERIFIED |

Historical checkpoint note: this entry predates publication of v0.33.1 and the current `16ec829` head. The v0.33.1 publication prerequisite and disposable upgrade rehearsal are now satisfied; the current review/security hold and owner decision remain as stated in the summary above.

## 2026-11-28 — v0.33.1 to v0.34.0 upgrade rehearsal

The immutable v0.33.1 tag is now available, so scripts/smoke_upgrade_previous.py recognizes 0.33.1 as a supported prior source version.

Windows disposable rehearsal on DESKTOP-4MRHICM (Python 3.13.17), using a fresh clone of PR head ece56ff and a detached worktree at tag v0.33.1:

| Check | Result |
|---|---|
| prepare_release_candidate.py | PASS (generated=false; candidate bundle already exact) |
| check_release_readiness.py | PASS |
| build_release.py --verify | PASS (220-file Universal Setup ZIP; Antigravity plugin and plugin suite verified) |
| smoke_upgrade_previous.py --previous-root <v0.33.1> --hosts codex antigravity | PASS: DISPOSABLE_STOCK_UPGRADE_PASS |

The disposable rehearsal verified both Codex and Antigravity installer targets. A customized installed Orbit-managed file correctly blocked the upgrade without being overwritten; the subsequent stock upgrade preserved custom AGENTS.md, .orbit/STATE.md, the existing database bytes, and the v0.33.1 runtime. Preview mode made no changes, and the v0.34.0 runtime matched the candidate package. The Antigravity agent backup/preservation check also passed. The CI matrix now checks out immutable tag v0.33.1 and repeats this rehearsal on Python 3.12 under both Linux and Windows.

All fixtures and the checkout were under the Windows user's temporary directory, not the F: working copy. This is disposable installer/migration evidence only; it does not certify a signed-in IDE session or real user profile.

## 2026-11-28 late checkpoint — exact integrated head a306a30

- Exact-head [CI #46150444393](https://github.com/samjuniors/Orbit-Core/actions/runs/46150444393): **7/7 jobs PASS** — Ubuntu Python 3.10/3.11/3.12/3.13, Windows Python 3.12, and MCP subprocess stress jobs on Python 3.10 and 3.13.
- Artifacts: host-acceptance report [15265936153](https://api.github.com/repos/samjuniors/Orbit-Core/actions/artifacts/15265936153), Python 3.10 stress [15264984686](https://api.github.com/repos/samjuniors/Orbit-Core/actions/artifacts/15264984686), Python 3.13 stress [15265776739](https://api.github.com/repos/samjuniors/Orbit-Core/actions/artifacts/15265776739). Artifact digests are recorded in the GitHub Actions artifact metadata.
- The controlled stress comparison remains 400 iterations / 1,600 child processes with zero reproduced crashes. Issue #188 remains open because the original native crash root cause is not established.
- **Correction to the earlier privacy note:** the current a306a30 source-audit path computes `inventory_snapshot_sha256` as an HMAC using a per-installation `source-snapshot.key`; the earlier statement that this field remains an unkeyed content-derived digest is superseded for this head. The key-file path/permissions and Windows filesystem semantics still require independent review; issue #184 remains open pending review.
- [Draft PR #192](https://github.com/samjuniors/Orbit-Core/pull/192) separately fixes aggregate source-audit byte accounting, including undecodable files and read caps based on remaining bytes. Its exact-head CI [#46168900437](https://github.com/samjuniors/Orbit-Core/actions/runs/46168900437) was in progress at this update; this fix is not yet part of #191 head.
- Current exact-head static review blockers are recorded in [PR #191 comment #7242837087](https://github.com/samjuniors/Orbit-Core/pull/191#issuecomment-7242837087): Windows descendant opens remain pathname-based after directory pinning; mission completion can lack run-bound handoff evidence; rework feedback is not task-key/revision bound; verified stop can be followed by another launch; the local status CLI reads a missing top-level field; updater shutdown can block on the lifecycle lock before its join timeout; and REWORK evidence is not bound to the local runner `run_id`.
- The earlier CodeRabbit report's 22 Major findings reviewed commit `65383134`, not this final head. Several later commits address findings, but there is no fresh human security review of a306a30. Automated review comments are not human approval.
- [Security review packet](SECURITY-REVIEW-PACKET-v0.34.md) now targets the integrated candidate; independent human review is still NOT DONE. Signed-in Claude Code, Codex and Antigravity acceptance remains NOT VERIFIED.

**Disposition remains REVIEW HOLD.** CI is necessary but not sufficient. Do not merge, tag, publish, install or certify v0.34.0 until the exact-head findings above are resolved, the packet is independently reviewed, host acceptance is recorded, and all release gates pass.
