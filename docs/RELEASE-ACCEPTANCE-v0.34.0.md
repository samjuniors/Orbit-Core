# v0.34.0 — Release candidate acceptance record

## 2026-12-05 — Phase 3 Windows verification (local working tree; release HOLD)

- `Orbit.ps1` launcher path validation now checks a fixed drive **and** NTFS format before walking/rejecting reparse components. This matches the documented fixed-NTFS local launcher policy; it does not change the separate volume-pinning policy used by runtime source scanners.
- Replaced the ineffective child-process reacquisition test for #189 with a direct check of the actual production mutex handle's `HANDLE_FLAG_INHERIT` via `GetHandleInformation`. This proves the created handle is not marked inheritable; it does not establish cross-user DACL safety, cross-session behavior, UAC split-token behavior, or prevent a same-account process from opening the named mutex.
- Native Windows Python 3.13: focused mutex **7/7 PASS**; Python discovery **3/3 PASS**; full suite **1,022 tests, 74 skipped, 0 failures** (218.782 s). Skips are platform/environment-specific; Windows symlink cases requiring privileges and optional Playwright/Chromium tests were not exercised.
- `git diff --check` PASS. These results apply to the local uncommitted working tree based on PR #209 baseline `de5459f25c753d0a11138d8985466b210a764027`; strict bundle, release readiness, release build verification and disposable ZIP install/MCP stdio smoke **PASS**; commit, push and exact-head CI are **NOT RUN**.
- **Disposition:** this is not release acceptance. PR #209 and #191 remain draft/open; #184/#188/#189 and independent review/host acceptance gates remain open. **v0.34.0 HOLD**; no merge or publication authorized.


## 2026-12-04 — Phase 2 security verification, Windows Python discovery & host acceptance (release HOLD)

Continued from Phase 1 (`a27454222c0511391938b4a1f06ba1d5a0618fc2`) on draft branch `fix/v034-183-security-review-containment` ([PR #209](https://github.com/samjuniors/Orbit-Core/pull/209), targeting PR #191 `claude/funny-bell-sxccz9`). No `source/runtime/` files required modification in Phase 2; hardening targeted `Orbit.ps1`, `installer.py`, regression/adversarial coverage in `tests/`, independent CLI/host acceptance, and verification evidence. **PR #209 / PR #191 remain DRAFT and unmerged; v0.34.0 remains HOLD.**

### Phase 2 Gate, Security & Host Acceptance Matrix

| Workstream / Gate | Classification | Verified Evidence & Limits |
|---|---|---|
| `#184` DPAPI key protection, legacy migration & fail-closed guarantees | **PARTIAL PASS (Single-user PASS / Multi-user BLOCKED)** | `tests/test_windows_source_key.py` (`28` tests PASS after Phase 2 additions): verified existing legacy key migration -> simulated downgrade -> re-upgrade preserves key identity & `inventory_snapshot_sha256`; DPAPI `_protect` unavailable and wrong-user `_unprotect` failures fail closed via `orbit_mcp.execute` (`HOLD_SOURCE_SNAPSHOT_KEY_UNAVAILABLE`, `data_written=False`, zero plaintext `source-snapshot.key` fallback); live WAL SQLite write/read compatibility; writer-handle & parent-dir sharing exclusions. **Downgrade distinction:** existing-legacy-key profiles preserve continuity across downgrade/re-upgrade; **fresh DPAPI-only profiles** downgraded to a pre-DPAPI release create a mismatched raw key and fail closed (`None`) on re-upgrade (owner-approval tradeoff). **BLOCKED / NOT RUN:** live second-user Windows DPAPI decryption test (`Admin` / `Bharat raman` exist on host; credentials unavailable). |
| `#189` Global mission mutex DACL, crash recovery, handle non-inheritance & interop | **PARTIAL PASS (Same-account PASS / Cross-user & UAC BLOCKED)** | `tests/test_windows_mission_interop.py` (`7` tests PASS): legacy/upgraded exclusion + release recovery; pre-created `CreateEventW` (`LOCK_UNSAFE`); restrictive DACL `D:(D;;GA;;;WD)(A;;0x120001;;;WD)` (`LOCK_UNSAFE`); permissive-DACL `D:(A;;GA;;;WD)` squatting (`LOCK_HELD`, refuses dual start); crashed child `TerminateProcess`/`kill()` immediate release (`LOCK_ACQUIRED`); child subprocess `close_fds=False` non-inheritance (`LOCK_ACQUIRED` upon parent exit). Host `TokenElevationType: 1 Default`. **BLOCKED / NOT RUN:** independent second Windows account, Terminal Services multi-session (`Session 1` vs `Session 2`), and UAC split-token (`Full` vs `Limited`) tests; cross-user object-squatting DoS remains a documented design limitation. |
| Windows Python discovery & Microsoft Store `WindowsApps` stub handling | **PASS (Launchers & Installer) / RISK OPEN (Static JSON plugins)** | `Orbit.ps1` hardened to match `orbit_setup_launcher.ps1` security discipline (validates `ORBIT_PYTHON`, rejects `WindowsApps` & reparse/workspace interpreters, checks `3.10–3.13`, falls back to PEP 514 registry). `installer.py` rejects `WindowsApps` in `python_binary()`, whitelists prior `py -3` batch SHA-256s in `OLD_STOCK_SHA256`, and writes `ORBIT_PYTHON`-aware / resolved-interpreter `orbit.cmd` & `Orbit Update Manager.cmd`. `tests/test_windows_python_discovery.py` + `tests/test_windows_setup_launcher.py` (`11` tests PASS, covering Store alias, invalid `ORBIT_PYTHON`, paths with spaces, legacy batch upgrades). Static `build_antigravity_plugin.py` (`mcp_config.json`) & Codex `mcp.json` retain `"command": "python"` (Store-stub exposed on unconfigured fresh Windows PATH without Universal Setup or manual `ORBIT_PYTHON`). |
| Claude Code CLI (`2.1.332`) plugin acceptance | **PASS (Headless CLI)** | Isolated disposable run with `--plugin-dir plugins/claude-code/orbit-core --setting-sources project`, `ORBIT_PYTHON`, and disposable `ORBIT_LOCAL_DB`: `--permission-mode default` denied unapproved MCP & out-of-workspace `Glob` while loading ~60 tools/agents/skill; scoped `--allowedTools` executed `orbit_project_scan` (`SCANNED`, `findings_count=3`, `source_contents_read=false`) and `orbit_project_resume(compact=true)` (`COMPACT_PROJECT_CONTEXT`, `data_written=false`). Interactive Desktop UI not tested (**NOT RUN**). |
| Antigravity CLI (`1.5.23`) & Antigravity IDE GUI | **CLI PARTIAL PASS / IDE GUI NOT VERIFIED** | `agy mcp list` & `agy agent` show configured `orbit-core-native` (`0.32.0`) and `orbit`. Default headless `agy -p` denied unapproved `McpTool` (`denied_actions`, `Exit=0`); `--settings` allow-rule experiment did not unlock headless MCP without `--dangerously-skip-permissions`. Antigravity IDE directory exists; `~/.gemini/antigravity-ide/mcp_config.json` has no Orbit server configured; interactive desktop IDE UI remains **NOT VERIFIED / BLOCKED**. |
| Codex CLI (`codex-cli 0.166.0`) | **BLOCKED (Auth)** | `codex exec --ignore-user-config --skip-git-repo-check --ephemeral -s read-only -c mcp_servers.orbit_core_test...` parsed `source/runtime/orbit_mcp.py` flags cleanly, then failed at `https://api.openai.com/v1/responses` with `401 Unauthorized: Missing bearer or basic authentication in header`. |
| `#188` MCP subprocess/SQLite teardown & stress | **PASS (Stress) / ROOT CAUSE NOT VERIFIED** | Inspected `orbit_mcp.main()` (`orbit_updates.shutdown_background_check()` + `orbit_preview.shutdown_all()` + `conn.close()`). Local Windows `scripts/stress_mcp_subprocess.py --iterations 25 --modes enabled disabled`: `50/50 passed; 0 failed`. Local Linux/Ubuntu stress **BLOCKED** (no WSL distro installed); exact-head CI runs Ubuntu Python 3.10 & 3.13 stress (`200/200` each on Phase 1, re-triggered on Phase 2 commit). Keep `#188` **OPEN**. |
| Owner host config preservation | **VERIFIED** | Pre/post SHA-256 unchanged for `~/.gemini/config/mcp_config.json`, `~/.gemini/antigravity-ide/mcp_config.json`, and `~/.codex/config.toml`; owner DB untouched. (Note: `claude` updated its own `~/.claude.json` runtime state.) |

### Exact Reproduction Instructions for Blocked Windows Multi-Account / Session / UAC Checks

1. **Second-user DPAPI (`#184`) & Cross-user Mutex (`#189`):** Log into a separate Windows local user (e.g., `Admin` or `Bharat raman`), create/load a DB under Session A with User A, attempt `orbit_windows_key.load_windows_key(<UserA_DB>)` (if readable) or inspect failure behavior as User B (`#184`: must fail closed `None` without plaintext fallback), and hold `Global\orbit-mission-<digest>` as User A while running User B's mission script against a shared-root digest (`#189`: verify `LOCK_HELD` vs cross-user pre-creation squatting DoS behavior).
2. **UAC Split-Token & Multi-Session (`#189`):** Run one Python mission lock holder unelevated (`TokenElevationTypeLimited=3`) or in RDP Session 1, and a second holder elevated (`TokenElevationTypeFull=2`) or in Session 2, verifying `Global\` mutex exclusion (`LOCK_HELD`) across integrity levels and sessions.
3. **Interactive Antigravity IDE GUI & Authenticated Codex:** Install v0.34.0 via `Orbit Setup.cmd` into a disposable profile/workspace or test profile, approve the interactive MCP tool consent prompt in Antigravity IDE GUI, and run authenticated `codex exec` against a disposable workspace.

## 2026-12-04 — Phase 1 security review of PR #209 & follow-up hardening (release HOLD)

Independent Phase 1 security review of draft [PR #209](https://github.com/samjuniors/Orbit-Core/pull/209) (branch `fix/v034-183-security-review-containment`, inspected at `5e9762ae8e0d7f39bf6552885f66c3c3bd129271`, targeting PR #191 `claude/funny-bell-sxccz9`) identified **4 verified containment/reporting defects** in `5e9762a` and adjacent boundaries, all resolved in the follow-up hardening commit on `fix/v034-183-security-review-containment`. **PR #209 / PR #191 remain DRAFT and unmerged; v0.34.0 remains HOLD.**

### PR #209 Phase 1 Security Findings & Remediations

| Severity | Finding (verified on `5e9762a`) | Location | Remediation on `fix/v034-183-security-review-containment` |
|---|---|---|---|
| **HIGH** | `_visual_pin_root` opened UNC/SMB paths (`\\127.0.0.1\C$\Windows`) and skipped `DRIVE_FIXED`, `NTFS`, final-path anchor, and `VolumeSerialNumber` checks while claiming `network_accessed: false` | `source/runtime/orbit_specialists.py` | Enforced `[A-Za-z]:\` + `GetDriveTypeW == DRIVE_FIXED` + `_visual_win_final_path(anchor)` + `GetVolumeInformationByHandleW == "NTFS"` + `FileIdInfo` `VolumeSerialNumber` continuity |
| **HIGH** | `".."` segments in `project_root` / `windows_requested_root` (`j_alias\..\proj`) were normalized lexically by `.abspath`/`.resolve` before component-by-component reparse inspection | `source/runtime/orbit_mcp.py`, `orbit_security_review.py`, `orbit_specialists.py` | Rejected `..` path parts in `project_root()`, `_visual_pin_root()`, `scan_project()`, and `scan_visual_project()` |
| **MEDIUM** | `_visual_pin_root`, `_visual_walk`, and `_open_visual_source` used `strict=False` (permissive `share=7`, no `OBJ_DONT_REPARSE`); Windows `_visual_walk` swallowed child `OSError`; `scan_project` & `scan_visual_project` dropped `skipped`/`unreadable` from `partial_reasons` | `source/runtime/orbit_specialists.py`, `orbit_security_review.py` | Switched internal Windows opens to `strict=True` (`0x1000` `OBJ_DONT_REPARSE`, `FILE_SHARE_DELETE` denied), recorded Windows `unreadable` dirs, emitted `SYMLINK_OR_REPARSE_SKIPPED` & `UNREADABLE_DIRECTORY` in `partial_reasons`, and updated `test_visual_inventory.py` swap guard for delete-share refusal |
| **HIGH** | Adjacent containment escape: `orbit_project_checkpoint` & `snapshot()` checked only `.is_symlink()` (`False` for NTFS junctions), writing/reading `STATE.md` outside the project when `.orbit` is an NTFS junction | `source/runtime/orbit_mcp.py` | Validated/pinned `requested_root` -> `.orbit` -> `STATE.md` via `orbit_windows_fs` on Windows before snapshot reads and around `atomic_write` |

### Blocker, Windows Acceptance & Compatibility Matrix

| Workstream / Gate | Classification | Verified Evidence & Limits |
|---|---|---|
| Local fixed NTFS reparse/UNC/`..`/`.orbit`-junction containment (`#183`) | **PASS** | `tests/test_windows_fs.py`, `tests/test_visual_inventory.py`, `tests/test_security_review_plan.py`, `tests/test_audit_regressions.py`, `tests/test_walk_budget.py`, `tests/test_windows_source_key.py`, `tests/test_windows_mission_interop.py`: `Ran 127 tests in 12.594s — OK (skipped=4)`; plus post-final-edit full Windows suite & CI run recorded below. POSIX ancestor symlinks still resolve inside `orbit_mcp.project_root`; ReFS/SMB and non-Linux POSIX writes remain fail-closed/unsupported. |
| `#184` DPAPI single-user fresh profile, WAL & mismatch fail-closed | **PASS** | Single-user probe on live SQLite WAL creates `source-snapshot.key.dpapi` (32-byte key); 0-byte corrupt blob fails closed (`None`); downgrade-created raw `source-snapshot.key` mismatches `.dpapi` and fails closed (`None`). **NOT RUN / BLOCKED:** second Windows user account DPAPI isolation test (`Admin` / `Bharat raman` exist on host; credentials unavailable). |
| `#189` Global mission mutex DACL/collision/interop | **PARTIAL PASS** | Live Win11 SDDL `O:S-1-5-21-...-1002D:(A;;0x1f0001;;;S-1-5-21-...-1002)(A;;0x1f0001;;;SY)(A;;0x120001;;;S-1-5-5-0-356509)`. Pre-created `CreateEventW` & restrictive DACL fail closed (`LOCK_UNSAFE`). **NOT RUN / BLOCKED:** independent second Windows account, multi-session Terminal Services, and UAC split-token elevation tests; cross-user pre-creation squatting DoS remains an open design limitation. |
| `#188` MCP subprocess/shared SQLite crash | **PASS (stress) / ROOT CAUSE NOT VERIFIED** | Local Windows `stress_mcp_subprocess.py --iterations 10 --modes enabled disabled` passed `20/20` (`80` children, `0` failed); Linux CI stress passed `400/400`. `_COMMIT_GATE` + `shutdown_background_check(timeout=8.5)` mitigates daemon teardown in C extensions, but original Linux `-6`/`-11` native backtrace was never captured (`>8.5s` fetches still detach). Keep `#188` **OPEN**. |
| Windows Python discovery & Store alias | **PARTIAL PASS / RISK OPEN** | `where.exe py`, `python3`, `python` all hit Microsoft Store `WindowsApps` stub first on default PATH. `Orbit Setup.cmd --check-python` (`orbit_setup_launcher.ps1`) skipped Store stub and resolved `pythoncore-3.12-64\python.exe` (`Exit=0`). `Orbit.ps1`, `build_antigravity_plugin.py` (`"command": "python"`), and `codex` `mcp.json` remain vulnerable without `ORBIT_PYTHON`/path resolution. |
| Antigravity CLI vs Antigravity IDE GUI | **CLI PASS / IDE GUI NOT VERIFIED** | `agy plugin validate --strict --json` exit 0; disposable `agy -p` tested 11/12 CLI criteria (`59` tools, `instructions.md`, `request-review` fail-closed denial, multi-step plan/scope-check/fix/test/checkpoint, cold restart resume, opt-out, `../` & junction rejection, owner DB untouched). `~/.gemini/antigravity-ide/mcp_config.json` has no Orbit server configured; interactive **Antigravity IDE GUI** remains **NOT VERIFIED**. Claude Code plugin runtime mirrors & MCPB rebuilt/parity-checked; live interactive Claude Code / Codex desktop sessions remain **NOT RUN**. |

## 2026-12-04 — security review, #183 containment fix, Antigravity acceptance & release HOLD

Independent live security review and adversarial probing on PR #191 (`claude/funny-bell-sxccz9`, head `1e00fecd048804f6fd05255c80e34710f9b2665a`, CI [#47079582630](https://github.com/samjuniors/Orbit-Core/actions/runs/47079582630) 7/7 PASS) reproduced a genuine Windows `#183` junction-bypass defect and probed `#184`, `#189`, `#188`, `#185` and signed-in Antigravity CLI host behavior. Fixes and regression tests are prepared on draft branch `fix/v034-183-security-review-containment` (based on `1e00fecd`, targeting PR #191). **PR #191 is NOT merged; v0.34.0 remains HOLD.**

| Gate / Workstream | Result | Observed Evidence & Limits |
|---|---|---|
| PR #191 19 review threads | AUDITED (12 remain open) | 7 already resolved (`#2, #4, #5, #10, #16, #18, #19`); 12 unresolved (2 current-position duplicates `#8, #14` on `orbit_specialists.py:466`; 10 outdated). `#9/#15` missing Windows `MAX_TOTAL_ENTRIES` empty-dir test now added. `#4, #5, #11, #17` require owner/security sign-off. |
| `#183` Windows containment fix | FIXED & REGRESSION-TESTED | **Reproduced defect on `1e00fecd`:** `orbit_mcp.py` called `project_root(a)` (`.resolve()`) before `orbit_security_review.scan_project` and `orbit_specialists.scan_visual_project`, allowing a Windows junction inside `project_root` (`proj\junc\nested -> outside\nested`) to be resolved and `outside/nested/secret.py` scanned (`STATIC_REVIEW_HINTS_FOUND`). Fixed by passing unresolved `windows_requested_root`, verifying `_visual_win_final_path` against `expected_path`, and failing closed (`HOLD_UNSAFE_PROJECT_PATH`, 0 files scanned). Local fixed NTFS only; ReFS/SMB unsupported/untested. |
| `#184` DPAPI key protection | PASS (local single-user) / OWNER RISK OPEN | Live Windows probe confirmed fresh profile with SQLite WAL + lowercase DB path returns 32-byte key and creates only `source-snapshot.key.dpapi`; 0-byte corrupt sidecar fails closed (`None`). **Confirmed downgrade hazard:** downgrading to a pre-DPAPI release creates a mismatched raw `source-snapshot.key`, causing permanent fail-closed (`None`) upon re-upgrade. Second-user Windows profile test remains NOT RUN (requires separate local account). |
| `#189` Global mission mutex | PARTIAL PASS / MULTI-USER OPEN | Live Windows 11 SDDL observed: `O:S-1-5-21-...-1002D:(A;;0x1f0001;;;S-1-5-21-...-1002)(A;;0x1f0001;;;SY)(A;;0x120001;;;S-1-5-5-0-356509)`. Pre-created wrong kernel object type (`CreateEventW`) and restrictive DACL both fail closed (`LOCK_UNSAFE`), now regression-tested in `tests/test_windows_mission_interop.py`. Cross-user squatting DoS and UAC split-token/cross-session interaction remain open limitations. |
| `#188` MCP subprocess exit crash | MITIGATED / MONITORED | Local Windows `stress_mcp_subprocess.py --iterations 3 --modes enabled disabled` passed `6/6` cleanly; CI Linux stress passed `400` iterations (`1,600` children). Tracked `_COMMIT_GATE` + `shutdown_background_check(timeout=8.5)` mitigates Python shutdown races in C extensions (`_ssl`/`getaddrinfo`), though an original native core dump was never captured and fetches exceeding 8.5s can still outlive the join. |
| `#185` Autopilot mission supervisor | IMPLEMENTED (Codex CLI only) | Foreground sequential Codex CLI supervisor enforces charter/revision/path bounds, daily launch cap (`12`), time/output limits, `STOP_REQUESTED` retirement and SHA-256 append-only SQLite events (`host_native=false`). Lacks Antigravity/Claude native adapters and detached OS job cleanup. |
| Antigravity host acceptance (12 items) | PARTIAL PASS (CLI disposable workspace) | `agy plugin validate ... --strict --json` (`agy 1.5.20`): exit 0 (`16` agents, `1` skill, `1` mcpServer, 1 non-blocking `no logo` note). Signed-in `agy -p` in disposable workspace with `.agents/mcp_config.json` discovered all `59` `orbit-core-v034` tools (vs `57` in installed v0.32.0 `orbit-core-native`), loaded `instructions.md`, auto-denied `orbit_project_scan` in default `request-review` mode, executed scoped multi-step workflow (`scan` -> `resume` -> `task_plan` preview & confirmed `fix-discount-calc` rev 1 -> `scope_check` -> fix & `1/1` unittest pass -> `checkpoint` rev `338d12...` in disposable SQLite), recovered state in a fresh `agy -p` restart, honored plain-text opt-out (`0` MCP calls), rejected `../` in `orbit_task_scope_check`, and excluded junction `outside_link` from `orbit_security_review_plan` without touching `C:\Users\Sumit\.orbit-universal\orbit_memory.sqlite3`. **Limits:** `build_antigravity_plugin.py` emits `"command": "python"` (hits Windows Store stub without `ORBIT_PYTHON`/path override); Antigravity IDE GUI interactive UI and multi-agent UI delegation were not exercised. |
| Full Windows suite & packaging | PASS (post-edit verification) | Re-verified after source, test and documentation updates on `fix/v034-183-security-review-containment` (commands, exact test counts and CI run ID recorded in the draft PR and `docs/AGENT-HANDOFF.md`). |

## 2026-12-03 — integrated repair-stack verification (release HOLD)

The current #206 → #207 → #208 repair stack has been merged into [draft PR #191](https://github.com/samjuniors/Orbit-Core/pull/191), whose base is `main` at `fae73b3`, and pushed as source merge commit `e7de9299f2c4422b14018882a9a326ca4b77b24d` (parents `5c0e8c6` and `4ec7d29`). The latest documentation-only branch head is `3949b40db3eaf23700c8e9b3ce81ea9de0eaacc5`. Merge-tree preview and actual merge completed without conflicts. PR #191 remains a draft; it is not merged to `main`.

| Gate | Result | Evidence |
|---|---|---|
| Full Windows suite | PASS | Python 3.13: 1,004 tests, 74 skipped, 0 failures (231.528 s). First run had one transient `WinError 5` replacing a disposable manifest; isolated test and full rerun passed. |
| Strict source/MCPB parity | PASS | `python scripts/check_version.py --strict-bundle` |
| Release readiness | PASS | `python scripts/check_release_readiness.py` |
| Claude Code plugin snapshot | PASS | 282 files; SHA256 `33990e571c3bfeb9438302a823aac9ed86f53560f502c4941003ff86546935ac` |
| ZIP packaging and checksum manifests | PASS | `python scripts/build_release.py --verify`; Universal 230 files, Antigravity 72 files, Plugin Suite 282 files |
| Disposable install and MCP stdio smoke | PASS | `smoke_release_zip.py`: `DISPOSABLE_INSTALL_AND_STDIO_SMOKE_PASS`, 59 tools; no real IDE/UI/browser tested |
| `git diff --check` | PASS | no whitespace errors |
| PR #191 integrated exact-head CI | PASS | [run #47064216245](https://github.com/samjuniors/Orbit-Core/actions/runs/47064216245), 7/7. Windows Python 3.12: 1,004 tests, 44 skipped, 0 failures; both MCP stress jobs passed. |
| Latest docs-only exact-head CI | PASS | Commit `3949b40`; [run #47065774563](https://github.com/samjuniors/Orbit-Core/actions/runs/47065774563), 7/7. Windows Python 3.12: 1,004 tests, 44 skipped, 0 failures; 12 disposable upgrade rehearsals and both MCP stress jobs passed. CI Universal ZIP SHA256 matches local build: `292d25d64c24267a242b0b734558ebf2793acfac39f83b03bdff6be487b0b0cc`. |
| Windows upgrade rehearsals | PASS | 12 disposable stock upgrades from v0.24.1, v0.25.1, v0.26.0, v0.27.0, v0.27.1, v0.28.0, v0.29.0, v0.30.0, v0.31.0, v0.32.0, v0.33.0 and v0.33.1. |
| PR #208 exact-head CI | PASS | [run #47061256712](https://github.com/samjuniors/Orbit-Core/actions/runs/47061256712), 7/7 on `4ec7d29` |
| PR #191 previous-head CI | PASS (superseded head) | [run #46938484022](https://github.com/samjuniors/Orbit-Core/actions/runs/46938484022), 7/7 on `5c0e8c6` |
| Independent human security review | NOT DONE | 12 of 19 PR #191 review threads remain unresolved (2 current-position, 10 outdated); no independent security sign-off. The requested Codex review was blocked by the account's code-review usage limit (comment #7371947952). |
| Signed-in host acceptance | NOT VERIFIED | Claude Code, Codex and Antigravity |
| DPAPI fresh-profile/second-user/recovery | NOT VERIFIED | Separate owner-profile acceptance remains required |

Local unpublished package hashes from the merged source:
- Universal Setup ZIP (230 files): final SHA256 is recorded in PR #191/Notion, not embedded in this package's included documentation (avoids a self-referential checksum).
- Antigravity plugin ZIP (72 files): `2bcc3929c039f36f7042800ed3ab2673acdbf366d4f9c88598bc881b2f9f7401`
- Plugin Suite ZIP (282 files): `33990e571c3bfeb9438302a823aac9ed86f53560f502c4941003ff86546935ac`
- Claude Desktop MCPB: `04863f6eb967722e944c50aeccd498a7f334e4fcf387a0f3d6fd24b0ddc70c9d`

Separate release blockers remain open: #183 filesystem/project containment; #184 source-key/digest privacy and storage; #188 intermittent MCP subprocess crash/root cause; #189 mission lock namespace/DACL/cross-session behavior. Fresh Windows profile downgrade may change source-snapshot continuity because fresh profiles store only the DPAPI sidecar; owner acceptance is required. Local fixed NTFS only; no ReFS/SMB/Darwin guarantee. No merge, publication, installation, deployment, profile migration, host permission change or paid spend has occurred. **v0.34.0 remains HOLD.**



## 2026-12-02 — current synchronized stack evidence (release HOLD)

- Replacement POSIX-key PR #206 head `fcb653e64ff377b9f62b62ad3ece6b06823d6aed` passed exact-head CI [#46935017342](https://github.com/samjuniors/Orbit-Core/actions/runs/46935017342), 7/7. Windows Python 3.12 ran 977 tests with 44 skips; the unsupported-Darwin key test passed, Linux-only key race tests skipped on Windows, and disposable upgrades v0.24.1 through v0.33.1 passed. Both MCP stress jobs passed 200/200 iterations. Release-only parity/checksum/upload steps are intentionally skipped in PR CI.
- Old #202 was closed unmerged as superseded by #206. Replacement #207 replays the Windows mission mutex upgrade-interoperability fix on #206; exact-head CI is pending.
- #204's earlier 7/7 result remains historical and is not acceptance of a synchronized #206 → #207 → #208 stack. Windows cross-user/session DACL behavior, independent security review, #188 root cause and real host acceptance remain open. v0.34.0 remains HOLD.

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


## 2026-12-03 ? PR #208 Windows DPAPI publication gate

- Canonical worktree: `.worktree/v034-184-windows-dpapi`; branch `fix/v034-184-windows-dpapi-key-resync-20261202`. GitHub branch tip at start of this correction: `d46ddc274a26561185227586a712ec8135ec1016`.
- Exact-head workflow [#47055021674](https://github.com/samjuniors/Orbit-Core/actions/runs/47055021674) failed only the Windows Python 3.12 unit job; four Ubuntu unit jobs and both MCP stress jobs passed. Windows ran 1,001 tests, 44 skipped, 5 failures and 1 error. The failures were DPAPI key publication returning unavailable, not plugin snapshot parity.
- Root cause reproduced locally on DESKTOP-4MRHICM using disposable LocalAppData files: path-based `MoveFileExW` returned `ERROR_SHARING_VIOLATION (32)` because the pinned database-parent handle intentionally denies write sharing. Allowing directory write sharing makes publication work but weakens the existing-writer admission gate; that experiment was rejected and is not retained.
- Corrective implementation in the current uncommitted worktree: keep the local-NTFS ancestor/leaf pins and strict directory share modes; create `source-snapshot.key.dpapi` exclusively relative to the pinned parent handle, write/flush through the exclusive handle, and read back/validate the completed DPAPI blob. Do not reopen/rename the directory by path. Preserve legacy `source-snapshot.key` unchanged as a rollback-compatible key copy; verify the DPAPI sidecar represents the identical 32-byte key. A corrupt or mismatched sidecar fails closed.
- Targeted native Windows evidence on DESKTOP-4MRHICM / Python 3.13: `test_windows_source_key.py` 25/25 PASS (exclusive-create concurrency, mismatch, interrupted-flush cleanup and hard-link rejection); `test_source_audit.py` 15 run, 12 PASS / 3 platform skips; `test_plugin_suite.py` 5/5 PASS. Full Windows suite: 1,002 tests, 74 skipped, 0 failures. A first full run had one transient autopilot-ordering error; the isolated test and complete 27-test autopilot file passed, and the full rerun was clean.
- Local release checks: `scripts/check_release_readiness.py` PASS; `scripts/check_version.py --strict-bundle` PASS after rebuilding `ORBIT-Claude-Desktop-v0.34.0.mcpb` from canonical source. `scripts/build_release.py --verify` PASS: Universal ZIP (230 files), SHA256 verified against its generated manifest and recorded in the Notion handoff (kept out of this archive to avoid a self-referential checksum); Antigravity plugin ZIP (72 files) SHA256 `102d5d97272b17014dc890ef4c31a9b09d420407aab9c56d5be39c9cfa70806f`; plugin-suite ZIP (282 files) SHA256 `569e3c0d2744a399d270a6c8dbd9eaae61420f77f1fbbbb2a9ba4cf22d8c125a`. All three ZIP SHA256 manifests verified. Desktop MCPB SHA256: `04863f6eb967722e944c50aeccd498a7f334e4fcf387a0f3d6fd24b0ddc70c9d`. These are local candidate artifacts, not published.
- New Windows profiles store only the DPAPI sidecar; downgrading them to pre-DPAPI releases will create a different legacy snapshot key and lose source-snapshot continuity. Existing legacy profiles retain their raw key as a rollback-compatible copy. This downgrade tradeoff requires explicit release acceptance; no project database contents are lost.
- Committed and pushed to PR #208 as `27357a0b0d0ee65358e06f5193109af2ac671851`; the worktree is clean. Exact-head CI [#47060836710](https://github.com/samjuniors/Orbit-Core/actions/runs/47060836710) is queued, not yet verified. No merge, release, installation, deployment, existing-profile migration, paid spend or host permission change occurred.
- Remaining PR #208 DPAPI gates: independent security review; DPAPI fresh-profile/second-user and recovery acceptance; crash/recovery behavior for interrupted sidecar writes; SQLite DB-open boundary; owner-profile Claude Code/Codex/Antigravity acceptance. GitHub issue #184 is a separate source-derived-hash/privacy finding; #183 project-audit containment, #188 intermittent MCP crash, and #189 Windows mission lock are separate open security gates. Local fixed NTFS only; no ReFS/SMB/Darwin claim.
- v0.34.0 remains HOLD. Next: independent security review, fresh-profile/second-user/recovery acceptance, explicit downgrade-policy approval, commit/push the focused correction to PR #208, and require all seven exact-head CI jobs before integrated-candidate reconciliation.

## 2026-12-05 — Phase 2 PR #209 exact-head verification

- Draft [PR #209](https://github.com/samjuniors/Orbit-Core/pull/209), head `fea281205ee45b23a61bbf74e5c88a0c0a5126e0`, targets draft PR #191 at `1e00fecd048804f6fd05255c80e34710f9b2665a`. Exact-head push CI [#47494036267](https://github.com/samjuniors/Orbit-Core/actions/runs/47494036267) completed **7/7 PASS**: four Ubuntu Python versions, Windows Python 3.12, and MCP stress Python 3.10/3.13.
- Native Windows Python 3.13 tests on the same source head: `tests.test_walk_budget` 3/3 PASS; `tests.test_windows_fs` and `tests.test_windows_source_key` combined 64/64 PASS. The walk-budget test executes the Windows enumeration branch; source and Claude plugin runtime copies are byte-identical.
- PR #191 review inventory remains 19 threads / 7 resolved / 12 unresolved. The two current-position threads are duplicate `_visual_walk` listing-budget findings. Current implementation applies per-directory, aggregate and depth caps before materializing entries; leave threads unresolved pending owner/security sign-off.
- Issues #183, #184, #188 and #189 remain OPEN. CI and local regression tests do not certify independent security review, second-user DPAPI, multi-session/UAC mutex behavior, signed-in IDE acceptance or the root cause of the intermittent native subprocess crash.
- **Disposition: HOLD.** PR #209 and PR #191 remain DRAFT. No merge, release, installation, deployment, profile migration or permission change. Independent review and remaining acceptance gates are required before promotion.


## 2026-12-05 - Phase 3 PR #209 Windows source-key handle-relative hardening (exact-head CI PASS)

- Parent PR #209 head `722f890c4bef5501b1039923adc7425660e0386d` has exact-head CI [#47495065584](https://github.com/samjuniors/Orbit-Core/actions/runs/47495065584) **7/7 PASS**. Phase 3 changes are committed/pushed as `5c2b2a485dea16167f5e48d041468e2d710436fc`; exact-head CI [#47505271471](https://github.com/samjuniors/Orbit-Core/actions/runs/47505271471) completed **7/7 PASS**.
- **Issue #184 finding addressed in code:** key/database admission no longer reopens the DB, DPAPI sidecar or legacy key by absolute pathname after pinning the database directory. Each file is opened relative to the pinned parent handle with strict reparse rejection. Key-file reads deny write sharing and request `READ_CONTROL`; the database open requests `READ_CONTROL` while retaining SQLite/WAL-compatible sharing. NTSTATUS sharing violations map to Win32 error 32 for bounded concurrent-creator retries. Existing DPAPI protection, ACL validation, exclusive sidecar publication and legacy-key continuity behavior are preserved.
- Added regression `test_key_and_database_admission_use_only_pinned_relative_opens`. Native Windows Python 3.13 focused filesystem + key tests **65/65 PASS**. Full suite **1,023 tests / 74 skipped / 0 failures**; concurrent creator/migration tests repeated 10 times each **20/20 PASS**. This is local evidence, not independent security approval.
- Strict desktop bundle parity PASS after rebuilding `ORBIT-Claude-Desktop-v0.34.0.mcpb` from canonical source (SHA-256 `DD09B07533085AE2F440F55F94914DC574718324BB800D953E9D6BEF935535C3`). Release readiness PASS. Release build verification PASS. Disposable universal ZIP installation + MCP stdio smoke PASS, exposing 59 tools.
- Candidate ZIP SHA-256: Universal (231 files) `2aceec506a9fb347d2d11b08916eeaeae5d0afae6eb267f3e28a6e08a8a9c1fa`; Antigravity (72 files) `2b649a837172a9ada5076a1adf3621ba491af3fbf23240b6dace1183d605f7ca`; Plugin Suite (282 files) `04744e009a1415f179cd9c6f9aee125b24a058bdb26a6bda5b2421b079bbce7a`. Previous local candidate archives/checksums retained under `dist/previous-20261205/` and `dist/previous-20261205-phase3-preformat/`.
- **Not release-approved:** #184 remains OPEN pending independent review, second-user/DPAPI recovery and owner acceptance of downgrade continuity. #183/#188/#189 remain OPEN; Antigravity IDE GUI, authenticated Codex and cross-user/session/UAC acceptance remain outstanding. The `codex` CLI command is not available in the connected Windows shell (a Codex Windows sandbox service process is present); authenticated host acceptance NOT RUN.
- **Disposition: HOLD.** PR #209 and #191 remain DRAFT. No merge, tag, publication, installation, deployment, profile migration or permission change. Exact-head CI for commit `5c2b2a485dea16167f5e48d041468e2d710436fc` is **7/7 PASS**; independent review and the remaining acceptance gates are still required.


## 2026-12-05 ? PR #191 review-thread reconciliation

- PR #191 has **19/19 inline review threads resolved** after evidence-backed replies against the actual integrated code and tests. The two current duplicate `_visual_walk` enumeration findings and ten outdated findings were individually checked; replies cite the relevant implementation, regression coverage and PR #209 exact-head CI [#47506004610](https://github.com/samjuniors/Orbit-Core/actions/runs/47506004610), **7/7 PASS** including Windows Python 3.12.
- This is inline-review housekeeping for specific findings, not broad security sign-off. Issues **#183/#184/#188/#189 remain OPEN**. Independent review, second-user/DPAPI recovery, cross-user/session/UAC mutex acceptance, and original #188 crash root cause remain outstanding.
- PR #209 remains DRAFT at `57c13891b96c3c2878563bb9ee8cf0b79616f9dd`; exact-head CI 7/7 PASS. PR #191 remains DRAFT. **Release disposition: HOLD.** No merge, tag, publication, installation or deployment.


## 2026-12-05 ? Phase 4 Windows handle-relative directory creation (committed; exact-head CI PASS)

- **Issue #183 correction:** `ensure_directories` no longer uses pathname `CreateDirectoryW` after pinning the project root. It requests `FILE_ADD_SUBDIRECTORY` only on the selected root/required parent handles and creates descendants using strict `NtCreateFile` relative to each held parent handle. Each child is immediately pinned; reparse points fail closed; no path-based creation fallback remains in this helper.
- Regression `test_ensure_directories_creates_children_relative_to_pinned_handles` forbids the path-based helper and checks nested results. Existing nested three-component, reparse and candidate-write tests pass. Agent candidate creation continues using its separate handle-relative `pin_source_child` and `write_new_relative_file` flow.
- Native Windows Python 3.13 full suite **1,023 tests / 74 skipped / 0 failures**; focused Windows filesystem/source-key/audit/walk-budget **84 tests / 3 skipped / 0 failures**; plugin parity + Windows filesystem **41/41 PASS**.
- Package checks: strict bundle parity PASS; release readiness PASS; release build verification PASS; disposable install/MCP stdio smoke PASS (59 tools); Antigravity CLI 1.5.24 strict ZIP validation PASS (0 errors, 0 warnings; informational missing-logo note).
- Artifact hashes: MCPB `2C3C836EBFC5C1BA9757ABCC8E8DC55883B6CD428BBB596C6E6A39FB186DE141`; Universal ZIP `48ba5dbe88bbab957839ad49b0189a5ade73fe8e073ed43130567b1ee53932e4`; Antigravity ZIP `3815b3c2f211eaebbe4b6ccfc64846f4cefa72e4607dfc2153ca83af69b3d0c6`; Plugin Suite ZIP `497630d6e7a85f59cb7e7f75ce64e010b9a5f276e1de76c60081f9c5ab0f6e80`. Previous local archives/checksums preserved under `dist/previous-20261205-phase4-prebuild/`.
- Exact-head CI for commit `64bce1e6a975d24bc2858d654f5064f4731d2357` [#47509441089](https://github.com/samjuniors/Orbit-Core/actions/runs/47509441089) completed **7/7 PASS**, including Windows Python 3.12 and both MCP stress jobs. Issues #183/#184/#188/#189 remain OPEN for broader security review and environment-specific acceptance. PR #209/#191 remain DRAFT. **Release disposition: HOLD.** No merge, tag, publication, install or deployment.

## 2026-12-05 — Owner-approved DPAPI downgrade policy and Phase 5 mutex change (local; CI pending)

- **#184 owner policy APPROVED:** a fresh Windows profile using a DPAPI-only source-snapshot key cannot be downgraded to a pre-DPAPI Orbit release. Preserve fail-closed behavior if an old release creates a mismatched plaintext legacy key; do not add a plaintext compatibility fallback or weaken at-rest protection. Provide backup/restore guidance. Existing profiles with a legacy key retain their existing compatibility path. This policy approval does not satisfy second-user DPAPI/recovery testing or independent security review.
- **#189 Phase 5 local change:** production mission lock now calls `CreateMutexExW` with `MUTEX_SYNCHRONIZE` only (`0x00100000`) instead of `CreateMutexW` requesting `MUTEX_ALL_ACCESS`. The `Global\\orbit-mission-<digest>` object name, `ERROR_ALREADY_EXISTS` contention behavior, and OS-released handle lifetime remain unchanged for old/new binary interoperability.
- Restrictive-DACL test now denies `SYNCHRONIZE` while permitting unrelated rights; production-handle regression asserts the exact requested access mask and confirms the handle remains non-inheritable. Native Windows Python 3.13 focused mutex suite: **7/7 PASS**; `git diff --check` PASS. Full suite and exact-head CI are NOT RUN for this local change.
- This is local/uncommitted work on PR #209 branch `fix/v034-183-security-review-containment` at base `933c8b58bac9cb0faa0c1e065e3077ecff0396fc`. Issues #183/#184/#188/#189 remain OPEN; PR #209/#191 remain DRAFT; v0.34.0 remains HOLD. Cross-user/session/UAC acceptance and independent review remain required.
## 2026-12-05 — Phase 5 verification complete: least-privilege Windows mission mutex

- Microsoft documents that `CreateMutexW` requests `MUTEX_ALL_ACCESS` when opening an existing named mutex, while `CreateMutexExW` accepts an explicit access mask; `SYNCHRONIZE` is the standard right for using the mutex. References: [CreateMutexW](https://learn.microsoft.com/en-us/windows/win32/api/synchapi/nf-synchapi-createmutexw), [CreateMutexExW](https://learn.microsoft.com/en-us/windows/win32/api/synchapi/nf-synchapi-createmutexexw), [Synchronization object access rights](https://learn.microsoft.com/en-us/windows/win32/sync/synchronization-object-security-and-access-rights).
- Production `_windows_mutex_lock` now requests only `MUTEX_SYNCHRONIZE` via `CreateMutexExW`. The `Global\\orbit-mission-<digest>` name, `ERROR_ALREADY_EXISTS` contention detection, non-inheritable handle behavior, OS-released lifetime and old/new binary interop are preserved.
- Regression updates: restrictive DACL explicitly denies `SYNCHRONIZE` while allowing unrelated rights; production handle test captures and asserts the exact requested access mask and verifies `HANDLE_FLAG_INHERIT` is clear. Native Windows Python 3.13 focused `test_windows_mission_interop.py`: **7/7 PASS**.
- Native Windows Python 3.13 full suite: **1,023 tests, 74 skipped, 0 failures** (`py -3.13 -m unittest discover -s tests -v`, 220.459 s). `git diff --check` PASS.
- Release checks: `check_version.py --strict-bundle` PASS; `check_release_readiness.py` PASS; `build_release.py --verify` PASS (exit 0); disposable Universal ZIP install/MCP stdio smoke PASS with **59 tools**. Universal ZIP SHA-256 `54e9ad60cf368a319f63a83b265f596612167482698fa75691d6ead5d293d151`; Antigravity ZIP `3815b3c2f211eaebbe4b6ccfc64846f4cefa72e4607dfc2153ca83af69b3d0c6`; Plugin Suite ZIP `497630d6e7a85f59cb7e7f75ce64e010b9a5f276e1de76c60081f9c5ab0f6e80`. These are unpublished local candidate artifacts.
- Current local change set is limited to `scripts/orbit_autopilot_mission.py`, `tests/test_windows_mission_interop.py`, and the three handoff/release docs. Commit/push and exact-head CI are the next steps; no merge/release/install/deployment.
- Owner decision #184 is APPROVED as recorded in Notion: fresh DPAPI-only profiles cannot downgrade to pre-DPAPI builds; retain fail-closed behavior and do not add plaintext fallback. Second-user DPAPI/recovery acceptance and independent review remain OPEN.
- Issues #183/#184/#188/#189 remain OPEN; PR #209/#191 remain DRAFT; v0.34.0 remains HOLD. Cross-user/session/UAC mutex acceptance, second-user DPAPI recovery, independent security review, Antigravity IDE GUI, authenticated Codex and original #188 crash root cause remain outstanding.