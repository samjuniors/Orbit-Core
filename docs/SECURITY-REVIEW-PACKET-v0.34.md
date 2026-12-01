# ORBIT v0.34 Filesystem Security Review Packet

**Purpose:** Prepare an independent reviewer to assess the integrated v0.34.0 candidate in draft PR #191 at exact head `a306a3025288b6a625e6ef15acf873b2a8ddeaec`. This document is a review brief, not a security approval or certification.

**PR:** https://github.com/samjuniors/Orbit-Core/pull/191  
**Issue:** https://github.com/samjuniors/Orbit-Core/issues/183  
**Review head:** a306a3025288b6a625e6ef15acf873b2a8ddeaec  
**Implementation/test commit:** integrated candidate head a306a3025288b6a625e6ef15acf873b2a8ddeaec

## Scope under review

1. Windows project filesystem adapter and its pinned directory/file handle operations.
2. POSIX descriptor-relative filesystem adapter, including candidate creation and project inventory.
3. POSIX source-content audit traversal and its no-follow file reads.
4. Structural inventory and source-audit integration, including incomplete-scan behavior.
5. Canonical runtime-to-Claude-plugin synchronization and installer inventory.
6. Adversarial regression tests for reparse points, symlinks, hard links, directory replacement and leaf replacement.

The separate source-derived finding-reference change in PR #182 is not included in this packet and should be reviewed against its own issue and diff.

## Threat model

Treat the scanned project tree as untrusted. It may contain or be changed concurrently to contain:

- Windows reparse points, junctions or symbolic links.
- POSIX symbolic links and hard links.
- Directory and leaf replacements between enumeration, validation and open.
- Special files, unreadable entries, oversized files and unrepresentable names.
- A tree that changes while a scan or candidate write is in progress.

The security objective is fail-closed containment: do not follow an untrusted redirect, do not read outside the selected project root, do not overwrite an existing target, and do not mark a partial scan as complete/current.

## Implementation areas to inspect

### Windows

Inspect the handle-pinning implementation in source/runtime/orbit_windows_fs.py and all callers.

Verify:

- Directory ancestors are pinned before descendant operations.
- Sharing flags prevent a pinned directory from being renamed/deleted during the operation.
- Leaf opens do not follow reparse points.
- Reparse-point and multiple-hard-link leaves are rejected.
- File identity is checked against the pinned parent/expected entry.
- Handles are closed on every success and failure path.
- Unsupported or ambiguous filesystem behavior fails closed rather than falling back to ordinary path-based access.

### POSIX

Inspect source/runtime/orbit_posix_fs.py and the descriptor-relative callers.

Verify:

- The selected root is opened and pinned once.
- Descendant traversal and file opens remain relative to pinned directory descriptors.
- O_NOFOLLOW and appropriate directory/file flags are used at every relevant boundary.
- Hard-linked files are rejected where the policy requires a single link.
- Candidate creation is exclusive and cannot follow a leaf symlink.
- No fallback silently reverts to path-based traversal when a platform lacks required dir_fd or no-follow semantics.

### Source and structural audits

Inspect source/runtime/orbit_source_audit.py and source/runtime/orbit_specialists.py.

Verify:

- Source bytes are used only transiently for bounded analysis and are not returned or persisted as raw source.
- Persisted snapshots contain only the intended metadata/digests.
- Oversized, unreadable, redirected or truncated scans report incomplete status.
- Incomplete scans do not replace the last complete snapshot or resolve stale findings.
- Structural inventory and source-content audit have consistent root and link policies.

### Candidate writes

Inspect the candidate-write path and verify:

- Parent directories are anchored to the approved root.
- Leaf creation is exclusive; an existing target is not overwritten.
- Symlink/reparse-point substitution is rejected.
- A failure after partial directory creation cannot escape the approved root or leave an apparently successful candidate.

## Adversarial review checklist

For every item, record PASS, FAIL or NOT TESTED and cite the exact file and line range.

1. Can an attacker replace an ancestor directory after validation but before open?
2. Can an attacker replace a leaf with a symlink, junction or hard link between enumeration and open?
3. Can an attacker rename or delete a pinned directory while an operation is active?
4. Can a file handle refer to a different volume/file identity than the entry validated by the scanner?
5. Are all POSIX opens and traversals descriptor-relative, including error and fallback paths?
6. Can a special file block the scanner or cause unbounded reads?
7. Does any incomplete or truncated scan accidentally become a complete/current snapshot?
8. Can raw source content, credentials or unbounded path data enter the database, event journal or tool response?
9. Can candidate creation overwrite an existing file or escape through a replaced parent?
10. Are unsupported filesystem types and network-share semantics explicitly held rather than implicitly trusted?
11. Do the tests reproduce the races they claim to reproduce, and assert that no outside file was opened or changed?
12. Do the installed/packaged Claude runtime copies exactly match canonical source files?

## Verification evidence already available

- Exact-head GitHub Actions run #45982332996 passed 5/5 on review head 5205549a309eaf9b13232b578e1093d21eda0df0: Ubuntu Python 3.10, 3.11, 3.12, 3.13 and Windows Python 3.12.
- The implementation/test commit a8910328208fec8a3af12dc7e33e336878edca4e also passed 5/5 in run #45981481552.
- The Windows worktree full suite previously reported 857 passed, 46 skipped, 0 failures. Skips include POSIX-only tests on Windows and host-permission-dependent symlink tests.
- Exact CI runs execute the POSIX-only regression tests on Ubuntu and the Windows reparse/junction/hard-link regression tests on Windows.
- Plugin parity, Python compilation and git diff --check were verified on the implementation branch.

CI success proves that the checked-in tests passed on the listed runners. It does not prove the absence of untested races or replace source-level review.

## Supported-boundary questions

Do not assume coverage for macOS, network shares, removable media, cloud-synchronized folders, unusual filesystems, or Windows filesystems with semantics not exercised by the tests. The reviewer must identify which local filesystem/platform combinations are actually supported and whether unsupported combinations fail closed.

## Required independent review report

Return:

- Overall decision: APPROVE, REQUEST CHANGES or INSUFFICIENT EVIDENCE.
- Findings ordered by severity.
- For each finding: exact file/line, preconditions, impact, reproducible test or exploit sketch, and required remediation.
- Explicit list of platform/filesystem combinations reviewed and not reviewed.
- Residual risks and tests that remain unverified.

Do not issue a blanket security certification. Do not close issue #183 solely because CI is green.



## Integrated v0.34 candidate scope — 2026-11-28

This review now covers the combined PR #191, not only the earlier filesystem-only PR #186. In addition to the original filesystem scope, inspect:

1. `source/runtime/orbit_security_review.py`, `source/runtime/orbit_source_audit.py`, `source/runtime/orbit_readiness.py`, `source/runtime/orbit_findings.py` and `source/runtime/orbit_mcp.py`: HMAC snapshot semantics, per-installation key creation/storage, finding evidence, stale-scan behavior and atomicity between readiness and finding reconciliation.
2. `scripts/orbit_autopilot_mission.py`, `source/runtime/orbit_autopilot_runner.py`, `source/runtime/orbit_autopilot.py`: charter immutability, process locks, stop/recovery, task-key/revision binding, REWORK run provenance, verified source handoff and mission completion claims.
3. `source/runtime/orbit_updates.py` and MCP shutdown: cancellation, lock ordering, cache filesystem I/O and bounded shutdown behavior.
4. Canonical runtime and Claude plugin mirrors, installer inventory, release package parity and 59-tool MCP protocol inventory.
5. CI stress harness and issue #188: the clean 400-iteration / 1,600-child sample is evidence against frequent recurrence, not proof of root cause or absence of a rare native crash.

### Windows source-audit key storage — draft PR #204 (2026-11-30)

Review `source/runtime/orbit_windows_key.py`, the Windows branch of `orbit_mcp.source_snapshot_key`, the Windows filesystem adapter changes and the installer/runtime inventory.

Verify:

- DPAPI uses CurrentUser scope only, forbids UI prompts, does not set the machine-wide flag, binds the intended entropy/format, and releases every DPAPI allocation with LocalFree.
- Existing legacy raw 32-byte keys are read only after file validation, protected without changing their bytes, and atomically replaced. A crash before publication leaves the legacy key intact; a crash after publication leaves a complete DPAPI blob. New creation is exclusive/no-replace and concurrent creators validate the winner.
- Staging uses a unique CREATE_NEW leaf, flush/fsync, and same-directory write-through publication. Inspect sharing behavior, concurrent readers/migrators, orphan staging files after forced process termination and MoveFileExW replacement semantics on supported NTFS.
- The original configured DB path is admitted before key access: absolute local NTFS only, pinned original ancestor chain, no reparse/junction or hard-linked DB/key leaf, current-user ownership, and no untrusted DACL write ACE. Review the ACL parser's supported ACE types and fail-closed behavior.
- The SQLite database-open path itself is unchanged; do not infer that this PR fixes all path risks in db_connect().
- DPAPI blobs are user-profile-bound. Confirm backup/recovery expectations and explicitly test the intended behavior after account/profile migration or on a second Windows user.
- The new module is present in the universal installer inventory, canonical runtime, Claude plugin mirror, MCPB and plugin packages.

Native Windows CPython 3.12.10 disposable tests report 13/13 in `test_windows_source_key.py`, including round-trip, legacy migration with stable snapshot digest, concurrent creation/migration, injected publication failures, corrupt files, hard links, junctions and DACL refusal. These focused tests were run before the final stack-sync head `3715e31`; combined-head rerun is pending because the paired Windows device went offline. This is implementation evidence, not independent approval. Full-suite local execution timed out at 120 seconds; exact-head CI and independent review are pending.

### Current exact-head review findings to resolve

- Windows descendant opens are still pathname-based after directory pinning. `FILE_FLAG_OPEN_REPARSE_POINT` does not by itself bind intermediate path components to the pinned directory handle. Review the Microsoft API limitations and require handle-relative opens or a documented fail-closed boundary.
- Mission completion can be inferred from `REVIEW_ACCEPTED` status without a per-run durable source handoff record.
- Rework feedback is not passed with an expected task key/revision into the runner claim.
- A verified STOPPED worker can be followed by another launch while the charter remains ACTIVE.
- The local `status` CLI result lacks the top-level status read by its common exit path.
- Updater shutdown acquires a lock held across cache filesystem I/O before the join timeout.
- REWORK evidence is not bound to the exact local runner `run_id`.
- Aggregate source-audit byte accounting is being fixed separately in stacked draft PR #192; review its exact-head CI before treating it as accepted.

### Current verification and limits

- Exact-head PR #191 CI [#46150444393](https://github.com/samjuniors/Orbit-Core/actions/runs/46150444393): 7/7 jobs PASS (Linux Python 3.10–3.13, Windows Python 3.12, and Linux MCP stress on Python 3.10/3.13).
- The 400-iteration / 1,600-child MCP stress sample passed, but issue #188 remains open because the earlier libc abort/SIGSEGV root cause is not proven.
- No independent human security review has been completed. CodeRabbit and Codex connector comments are automated review evidence only.
- Signed-in native host acceptance for Claude Code, Codex and Antigravity is NOT VERIFIED. A CI artifact or synthetic hook payload is not a live host session.
- The paired Remote Arc device is offline; no local `.orbit`/SQLite inspection or native filesystem adversarial run was possible in this automation environment.

**Historical note:** the earlier PR #186-only packet scope below is retained as history, but it is no longer sufficient by itself for approval of integrated PR #191.
