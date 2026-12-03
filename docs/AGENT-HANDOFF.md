# Orbit Core — cross-agent continuity and handoff

## 2026-12-03 — integrated repair-stack reconciliation (local draft; v0.34.0 HOLD)

- Integrated the current #206 → #207 → #208 repair stack into the main-based [draft PR #191](https://github.com/samjuniors/Orbit-Core/pull/191) candidate. Local merge commit: `e7de9299f2c4422b14018882a9a326ca4b77b24d`, parents `5c0e8c64f7b34e62d54e7cea9ac7bcb65236fe00` and `4ec7d295c5ea5f986753c41ebdb70be8c60a04aa`. Git's merge-tree preview and actual merge both reported no conflicts. This preserves PR #191's Antigravity MCP namespace fix and incorporates the #206–#208 Windows Setup, POSIX/Windows source-key and mutex interoperability changes. No PR was merged into `main`.
- Native Windows / Python 3.13 full suite on the merged candidate: **1,004 tests, 74 skipped, 0 failures** (231.528 s). The first full run had one `WinError 5` while atomically replacing a disposable clean-reset manifest; the exact test passed in isolation, and the complete rerun passed. No production code change was made for that one-off result; keep monitoring on hosted CI.
- Post-merge checks: `check_version.py --strict-bundle` PASS; `check_release_readiness.py` PASS; Claude Code plugin parity PASS (282 files, SHA256 `33990e571c3bfeb9438302a823aac9ed86f53560f502c4941003ff86546935ac`); `git diff --check` PASS. `build_release.py --verify` PASS and `smoke_release_zip.py` returned `DISPOSABLE_INSTALL_AND_STDIO_SMOKE_PASS` with 59 tools. Smoke is disposable installer/MCP evidence only; no real IDE, desktop UI or browser was tested.
- Unpublished local package hashes from the merged source: Universal Setup ZIP (230 files) `8e02b42c6af154628b384f5d4741ea532bacef60c37add67e8c3d84abaddbe5f`; Antigravity ZIP (72 files) `2bcc3929c039f36f7042800ed3ab2673acdbf366d4f9c88598bc881b2f9f7401`; Plugin Suite ZIP (282 files) `33990e571c3bfeb9438302a823aac9ed86f53560f502c4941003ff86546935ac`; Claude Desktop MCPB `04863f6eb967722e944c50aeccd498a7f334e4fcf387a0f3d6fd24b0ddc70c9d`. Candidate artifacts remain local and unpublished.
- Exact-head [PR #208 CI #47061256712](https://github.com/samjuniors/Orbit-Core/actions/runs/47061256712) passed 7/7 on `4ec7d29`. [PR #191 CI #46938484022](https://github.com/samjuniors/Orbit-Core/actions/runs/46938484022) passed 7/7 on its prior head `5c0e8c6`; it does not validate the new merge commit. The merged PR #191 head must receive a fresh exact-head 7-job CI run after push.
- Live PR #191 review-thread audit: 19 total, 12 unresolved (8 current and 11 outdated overall; seven resolved). Do not resolve remaining threads based only on author replies or outdated status. Independent human security approval remains NOT DONE.
- Issues #183 (project/filesystem containment), #184 (source-key/digest privacy and storage), #188 (intermittent MCP subprocess crash/root cause), and #189 (mission lock namespace/DACL/cross-session behavior) remain OPEN. DPAPI fresh-profile/second-user/recovery acceptance, signed-in Claude Code/Codex/Antigravity acceptance, and explicit owner acceptance of the fresh-profile downgrade/source-snapshot continuity limitation remain outstanding.
- Next: review the merge diff and clean worktree, commit this handoff update, push the integrated branch to PR #191, run exact-head CI, then request a focused Codex security review. Keep PR #191 draft and v0.34.0 HOLD. No merge to `main`, publication, installation, deployment, profile migration, permission change or paid spend.


## 2026-12-02 — POSIX source-audit key publication re-synchronized (draft)

- Replacement branch `fix/v034-184-posix-key-publication-resync-20261202` is based directly on current #201 head `03a84fd28b6d37e138b5b799ec25c7ba9f8a7f6e`. It replays the POSIX source-audit key publication implementation from the former #202 line without replaying its stale Windows Setup merge commit.
- Preserves the current #201 PowerShell policy-module import fix in `Orbit Setup.cmd` and `tests/test_windows_setup_launcher.py`; this addresses the old #202/#203 Windows failure where `Get-ExecutionPolicy` could not auto-load `Microsoft.PowerShell.Security`.
- Replays the source/key changes in `installer.py`, both canonical and Claude runtime copies of `orbit_mcp.py` and `orbit_source_key.py`, and the source-audit/key tests. The two runtime copies have matching blob identities.
- This is a GitHub-side source replay only. A follow-up now explicitly fails closed for Darwin/other non-Linux POSIX key persistence until native no-replace publication tests exist; no unverified `renameatx_np` path is enabled. A cross-platform regression asserts no key/temp file is created when the platform is unsupported. No local Windows/macOS execution was available; exact-head Ubuntu/Windows CI must run on the new head. Windows DPAPI and legacy migration remain downstream #204 work.
- Keep the replacement PR draft. Do not close the old #202 until the replacement is created and its CI is reviewed; then replay #203 and #204 sequentially onto the new #202 head and rerun exact-head CI for each. v0.34.0 remains HOLD; no merge, install, or release is implied.

## 2026-11-30 - #189 Windows supervisor upgrade exclusion (draft review)

- Replacement branch `fix/v034-189-windows-mission-interop-resync-20261202`, based on current #206 head `fcb653e64ff377b9f62b62ad3ece6b06823d6aed`, replays the Windows mission-lock upgrade-interop slice from old #203. It preserves the original `Global\\orbit-mission-<digest>` mutex name and treats an existing handle as contention; it does not wait for ownership or change the default DACL.
- The implementation clears and captures the Win32 last-error value around `CreateMutexW`: ERROR_ALREADY_EXISTS means held, zero means acquired, and any other result fails closed.
- The native Windows 3.12.10 constituent-commit test was previously recorded as 2/2 PASS for same-account/same-session legacy/new exclusion in both directions and reacquisition after release. The new #207 exact-head Linux/Windows CI must rerun it; this previous local evidence is not current-head CI.
- Cross-session, other-user DACL/squatting and Windows fresh-profile acceptance remain unverified under #189. Keep #189 open and v0.34.0 HOLD.

## 2026-11-30 - Windows Setup interpreter discovery (draft review)

- `fix/v034-windows-setup-python-discovery`, based on #200 `759009985eaef9f1c8afff0ed6d58d8a59c8fdb3`. The old one-click setup used bare `py` while in the package directory. The new Windows Setup entry point calls system PowerShell by absolute path, avoids helper command discovery, rejects workspace/reparse/Store alias paths, prefers a supported PATH interpreter with Tk, and falls back to PEP 514 registrations. An explicit invalid `ORBIT_PYTHON` fails without fallback.
- Native Windows Python 3.12.10: `py -3.12 -m unittest discover -s tests -p test_windows_setup_launcher.py -v` (5 PASS); `-p test_plugin_suite.py -v` (5 PASS). The check-only command also found a registered runtime on this machine with PATH set to System32 and override unset. This is discovery evidence, not an installation or a clean account.
- Scope: `Orbit Setup.cmd` only. `Orbit.ps1` and the Claude marketplace stdio bootstrap still require separate review. Windows PowerShell policy remains in force; downloaded ZIP launch behavior under restrictive profiles is not verified. Keep release HOLD and all release-host acceptance separate.

**Status:** maintained handoff contract plus a dated engineering snapshot, **not** authorization to merge, install, or release.
**Last reviewed:** 2026-11-27 (Asia/Kolkata).
**Project:** [samjuniors/Orbit-Core](https://github.com/samjuniors/Orbit-Core). The historic Orbit-Core-MCP URL redirects to this repository.
**Applies to:** ChatGPT, Claude Code, Codex, Antigravity and other authorized coding hosts. **Not** the separate Orbit Commander project (paused by owner).

## 2026-11-30 — #189 POSIX mission-lock parent slice (draft review)

- Branch `fix/v034-189-mission-lock-parent`, isolated and stacked on #199 at `1901ae5d768a3fac1f92569daa5c9ad9dcc7ff87`. Previously the per-user lock directory was created from an absolute temporary path before its immediate directory handle was verified; ancestors were not checked. The new code opens the full temporary-parent chain without following symlinks, checks ownership and write modes, then creates/opens the lock directory and lock file relative to validated descriptors. Root-owned sticky `/tmp` is allowed; untrusted ancestors and unexpected flock errors are refusals, not contention. Root/same-UID namespace mutation, remote-filesystem semantics and symlinked temp-path aliases are outside the supported claim.
- Native Windows 3.12.10 compile and strict bundle/ZIP verification PASS; the focused `py -3.12 -m unittest discover -s tests -p test_autopilot_mission.py -k MissionLockDirectoryTests` collected nine POSIX tests, all SKIPPED on Windows. The two new Linux cases cover symlinked and broadly writable temporary ancestors and no lock-directory creation. Exact-head Linux CI is the runtime evidence. Windows Global mutex namespace/DACL and cross-session/cross-user acceptance are unchanged and still need independent review.
- Keep #189 open and v0.34.0 HOLD. Next: collect CI, then verify Windows mutex security and complete the #184 persistent key boundary. No native IDE acceptance or release action.

## 2026-11-30 — #184 source snapshot digest slice (draft review)

- Branch `fix/v034-184-source-digest`, stacked on #198 at `d69d1457c12da8d6b6a12295fb011ec9fa3694ee`. The former digest depended on traversal order and omitted stable bounded bytes rejected as non-UTF-8. Both adapters now use the same versioned, domain-separated HMAC transcript over sorted path, length and content digest records. Stable non-UTF-8 data contributes without returning source contents or changing its incomplete audit status. Process-only preview fingerprints are labeled and cannot be persisted when key loading fails. First v2 snapshot need not match the old format even for unchanged source.
- Native Windows x64 CPython 3.12.10 with disposable `ORBIT_LOCAL_DB`: `py -3.12 -m unittest discover -s tests -p <pattern>` PASS: source audit 12 passed/3 skipped; readiness 16/16; Windows filesystem 30/30; MCP protocol 10/10. Tests include an independently calculated transcript, same-length invalid-byte changes and refusal to persist a process key. Exact-head hosted Linux/Windows CI and independent review remain separate.
- Existing HMAC key storage was not modified. Windows ACL/reparse safety, POSIX parent ownership and persistent key durability remain open under #184. Next: trust and storage checks for the installation key without writing to the owner profile. #189, #188, Windows Python discovery and native release-host acceptance remain separate. v0.34.0 remains HOLD.

## 2026-11-30 — #183 Windows candidate writer slice (draft review)

- Branch `fix/v034-183-windows-candidate`, isolated and stacked on structural inventory draft #197 at `fb5af90bdd7d34061f60757e2f88285fa1b617d1`. Prior candidate directory creation and leaf writes used absolute descendant paths despite pinned ancestors. The candidate now uses the original Windows project selection and the verified canonical root; owner-profile probes and all candidate creates are relative to pinned local NTFS handles. Candidate directory and file creation are exclusive; no pathname fallback. Write failures attempt rollback only on the newly created file handle, report uncertainty if cleanup fails, and do not remove parent folders by name. Existing agent profiles are not overwritten.
- Native Windows x64 CPython 3.12.10 `py -3.12 -m unittest discover -s tests -p <pattern>`: filesystem 30/30; improvement/agent factory 16 passed/9 skipped; resource-first specialists 7/7; protocol 10/10; source audit 10 passed/3 skipped; visual inventory 16 passed/4 skipped. Includes disposable parent junction replacement, no pathname fallback and injected flush failure/rollback. No installation or host permission change; exact-head Linux/Windows CI and independent review remain separate.
- Keep #183 open through independent review; do not broaden beyond the supported local NTFS boundary or existing POSIX behavior. Other checkpoint consumers and unrelated filesystem helpers were not rewritten. Next P0 is #184 source-audit key/digest privacy, followed by #189 mission lock security. v0.34.0 remains HOLD.

## 2026-11-30 — #183 Windows structural inventory slice (draft review)

- Branch `codex/v034-183-windows-inventory`, isolated from source-audit draft #196 at `c9aa2a0bf402ebeeac815bc3e36c5beb1cd32902`; no existing worktree or operational checkpoint changed. The prior implementation re-opened descendant paths for enumeration and metadata after pinning ancestors. The new path enumerates and opens relative to held NTFS handles. It uses the original root selection for reparse checks, preserves the canonical policy root, and does not fall back to pathnames. Rejected entries mark the inventory incomplete rather than silently disappearing. Fixed-name docs and bounded checkpoint reads exposed by this Windows scan also use handle-relative opens; refused checkpoint metadata is `UNAVAILABLE`, not `MISSING`.
- Native Windows CPython 3.12.10: `py -3.12 -m unittest discover -s tests -p <pattern>` PASS: `test_windows_fs.py` 27/27, `test_project_audit.py` 5 passed/3 skipped, `test_source_audit.py` 10 passed/3 skipped, `test_protocol_validation.py` 10/10, `test_visual_inventory.py` 16 passed/4 skipped, `test_readiness.py` 16/16. Includes real disposable junction tests, a no-pathname-fallback regression, and ordinary checkpoint compatibility. Exact-head Linux/Windows CI and independent ChatGPT Chat review are separate gates.
- #183 remains open: Windows agent-candidate writes are still pathname-based and broader checkpoint call sites are not part of this slice. #184, #189, #188, interpreter discovery and release-host acceptance are separate. v0.34.0 remains HOLD. Next: verified relative creation for the Windows candidate writer or an explicit fail-closed unsupported boundary; retain #196 without rebasing or merging it.

## 2026-11-30 — #183 Windows source-audit containment slice (draft review)

**v0.34.0 remains on HOLD.** The owner approved this bounded slice and switched implementation to Codex; ChatGPT Work was not used. Independent ChatGPT Chat review is still pending.

- Workstream: [#183](https://github.com/samjuniors/Orbit-Core/issues/183), Windows source reads only. Branch `fix/v034-183-windows-source-containment`, based on draft [#195](https://github.com/samjuniors/Orbit-Core/pull/195) at `f8e738c59335c475e69cd63e7557917d1dd55b69`. Tested implementation commit: `888d854144c9cb043e1a1cee44a1a792df133060`; this handoff entry is documentation only.
- The prior source-audit path enumerated and reopened descendants by pathname after pinning directories. The new path pins the unresolved root from a verified local fixed NTFS drive and enumerates/opens relative to held directory handles, with no pathname fallback. It checks scope against the canonical host-policy path, rejects reparse points and multiply linked files, and compares full file identities before reading. #194 aggregate byte limits remain in effect. Non-NTFS, remote, or unverifiable roots remain blocked rather than being silently scanned.
- Native Windows x64 CPython 3.12.10 on the implementation commit: `py -3.12 -m unittest discover -s tests -p test_windows_fs.py` **PASS** (21 tests, 0 skips); `test_source_audit.py` **PASS** (13 tests, 3 skips); `test_visual_inventory.py` **PASS** (20 tests, 4 skips), using the same command with the respective pattern. Strict MCPB parity and release-readiness metadata **PASS** (`py -3.12 scripts/prepare_release_candidate.py`, `py -3.12 scripts/check_release_readiness.py`, `py -3.12 scripts/check_version.py --strict-bundle`). Unpublished MCPB SHA-256: `2c84e2dbf5a9453f58dca237a80f7ccf1e3077aa3639c6ecaf1cb75d24d204ed`. Full-suite and exact-head CI evidence are tracked in the linked GitHub issue/draft PR. No new host acceptance or owner-machine installation was attempted.
- The isolated worktree had no existing Orbit checkpoint (`MISSING`, `NO_BUILD`); no checkpoint was overwritten. Structural inventory and candidate writes remain separate #183 work. This slice does not resolve #184, #189, #188 or Windows interpreter discovery. Next: independently review the Windows handle boundary and exact-head CI before extending #183 to other callers. Keep all PRs draft; do not merge or publish.

### Exact-head Windows CI follow-up (2026-11-30)

- [Draft PR #196](https://github.com/samjuniors/Orbit-Core/pull/196) head `9db6e70584703e96ac4d35cab4ae959753d0db2f`: [push CI #46358749404](https://github.com/samjuniors/Orbit-Core/actions/runs/46358749404) **FAIL (6/7 jobs passed)**. Ubuntu CPython 3.10-3.13 and both MCP stress jobs passed. Windows Server 2025 CPython 3.12.10 `python -m unittest discover -s tests -v`: 950 collected, 12 failures and 37 skips. Failures are in source-audit expectations; several show no scan bytes or attempted leaf opens. The exact reason has not been verified. Stress passes do not resolve #188.
- Separate native Windows x64 full-suite attempt (`py -3.12 -m unittest discover -s tests -v`; no executable-source delta between the implementation and initial draft heads): **FAIL in test setup**, 950 collected, 57 Git initialization failures (`missing config value GIT_CONFIG_VALUE_0`) and 66 skips. This is not the hosted CI failure. No host Git settings or controls were changed.
- This follow-up adds only a redacted diagnostic test for the disposable Windows temp root. Local native Windows x64 CPython 3.12.10: `py -3.12 -m unittest discover -s tests -p test_windows_fs.py` **PASS (22/22)**; `test_source_audit.py` **PASS (13 collected, 3 skipped)** and `test_visual_inventory.py` **PASS (20 collected, 4 skipped)** with the same command and respective pattern. `py -3.12 scripts/check_version.py --strict-bundle` **PASS**. No runtime or package change.
- The [diagnostic CI run #46359704039](https://github.com/samjuniors/Orbit-Core/actions/runs/46359704039) at `3daa2f26b254adf7631ba620a3ffcf1b1b0bc162` again passed 6/7. Its Windows Server 2025 job collected 951 tests (13 failures, 37 skips); the extra failure was intentional diagnostic coverage. The disposable root was local fixed NTFS, all 7 components reached the relative-open step, and root admission refused the final check. The exact raw/canonical spelling comparison is deferred to the new run.
- A real NTFS short path reproduced the refusal locally: passing the same short spelling as the expected canonical path fails; pinning the raw selection against the canonical path succeeds. MCP already supplies both. The fixtures now pass canonical expected roots, check the raw spelling separately, and exercise MCP with a real 8.3 alias. No production guard or package changed. Native Windows x64 CPython 3.12.10: `py -3.12 -m unittest discover -s tests -p test_windows_fs.py` **PASS (23/23)** and the same command with `test_source_audit.py` **PASS (13 collected, 3 skipped)**, both with the normal temp path and with a disposable short-spelling temp path passed only to the test child. `py -3.12 scripts/check_version.py --strict-bundle` **PASS**.
- Authenticated read of the Notion hub's 2026-11-29 governance checkpoint confirmed v0.34.0 **HOLD** and the same GitHub `main`; its #191 CI is for the integrated branch, not #196. Notion and local Orbit state were not edited. Next: check the fixture correction on exact-head hosted CI, then request independent ChatGPT Chat review. Do not reduce fail-closed checks. Keep #183 open; no native release-host acceptance (Windows, Antigravity IDE, actual Claude Code discovery/invocation) is claimed.

## 2026-11-30 — Claude Code adoption: why Orbit was not used, and the fix

**Evidence snapshot; not authorization to merge, install or release. v0.34.0 stays on HOLD.**

- **Branch:** `feat/v034-claude-code-adoption-20261130`, stacked on [PR #194](https://github.com/samjuniors/Orbit-Core/pull/194) head `b87da46953c8d79b9f368ba1deeed2ddf5a13013` (itself on #191 `cdc7647`). Main is `fae73b3`. #194 supersedes #192 (same byte-budget fix, both platforms, green 7/7).
- **Root cause (observed in a live Claude Code 2.1.307 desktop session on Windows with v0.33.1 installed):** the MCP server connected and all 57 tools were registered, but (1) Orbit's `initialize` returned **no `instructions`**, so nothing in the model's context said when to use Orbit, while other servers' instructions were injected; (2) Claude Code **defers** MCP tool schemas, so the model sees only bare tool names; (3) the skill description had no trigger wording, so it was never selected; (4) lifecycle hooks are opt-in only. The server also reports `still connecting` at session start, so first-turn use depends on ToolSearch waiting. Result: this repository itself has no `.orbit` checkpoint and an empty task registry, i.e. earlier agents never used Orbit here.
- **Fresh-profile risk (Windows):** `.mcp.json` starts `${ORBIT_PYTHON:-python}`. On this machine `python` on PATH is the Microsoft Store stub; Orbit connects only because `ORBIT_PYTHON` is set user-wide. A fresh Windows profile without it will fail to connect. Not changed in this branch (needs an installer/docs decision).
- **Change:** MCP `initialize` now returns concise, optional `instructions` naming `orbit_project_resume`/`scan`, `orbit_task_plan`/`list` and `orbit_project_checkpoint`, with no-overclaim and untrusted-data rules. The shared skill (generator `scripts/build_antigravity_plugin.py`, so Antigravity gets it too) gets a `Use when…` trigger description and a workflow table (start/resume, build/debug, review, mission, progress, pause/handoff, recover) naming only real tools. Two regression tests in `tests/test_protocol_validation.py`. MCPB rebuilt from exact source.
- **Verified locally (native Windows, Python 3.12):** full `unittest discover` 944 tests OK (67 skipped); `check_version.py --strict-bundle` OK; `check_release_readiness.py` PASS; `claude plugin validate` passed; `initialize` smoke returns the instructions. Headless `claude -p --plugin-dir … --setting-sources project` loaded the candidate plugin v0.34.0, MCP `connected`, 59 tools, skill discovered (baseline v0.33.1: 57 tools).
- **Live tool invocation (v0.33.1, this desktop session):** `orbit_project_resume` (compact) and `orbit_task_list` returned real results for this repo (`checkpoint MISSING`, `NO_BUILD`, 0 tasks).
- **Headless A/B acceptance (2026-11-30, owner-signed-in CLI 2.1.307, `claude -p --plugin-dir <plugin> --setting-sources project`, Windows, scratch 3-file git project with a seeded percent-discount bug; prompts never name Orbit tools; one run per cell):**

  | Scenario | v0.33.1 (no instructions) | Candidate | Status |
  |---|---|---|---|
  | Instructions reach model | replied `NONE` | quoted the Orbit instructions verbatim | PASS |
  | A/B reopen existing project | Skill → `orbit_project_resume` | `orbit_project_resume` after reading code | PASS both; no measurable uplift |
  | C small feature | 0 Orbit calls | 0 Orbit calls | FAIL (model judged Orbit unnecessary for a one-line change) |
  | D debug | 0 Orbit calls | 0 Orbit calls | FAIL (same) |
  | E pause → new process | not run | `orbit_project_checkpoint` preview + confirmed write; restart recovered state by reading `.orbit/STATE.md`, not `orbit_project_resume` | PARTIAL |
  | M multi-step coupon feature (4 files), n=3 per arm, after scoping instructions to multi-step work | 0/3 runs called Orbit | 0/3 runs called Orbit | FAIL: instructions alone do not make Claude register tasks; it plans with native tools |
  | O `/orbit-core:orbit <coupon task>` (user-invoked, plan/checkpoint pre-approved in the prompt), n=3 | not available | 3/3: `orbit_project_resume` → `orbit_project_scan` → 4 previews + 4 confirmed `orbit_task_plan` → implementation → 4× `orbit_task_scope_check` (all in scope). Run 3 also saved `orbit_project_checkpoint` (runs 1–2 were blocked by a missing harness allowlist entry). Tests were not runnable inside the harness; independently re-run afterwards: 15/15 pass | PASS |
  | F opt-out ("without Orbit") | 0 Orbit calls | 0 Orbit calls | PASS |
  | G fresh profile | user settings excluded; owner auth and cached plugins remain | same | PARTIAL |

  **Owner decision (2026-11-30):** Orbit should coordinate multi-step work only; skipping it for one-step edits is correct, so C/D are expected behaviour. Instructions and skill now say so.
  Conclusion: Orbit is used for resume/checkpoint moments but **not** automatically for small feature/debug work; do not claim automatic use for those. n=1 per cell; model behaviour varies between runs. Multi-step feature and new-project (A-new) scenarios NOT RUN. The CLI needed the desktop app's inherited `CLAUDE*`/`ANTHROPIC_*` variables cleared, and the owner's user settings route the CLI to a third-party inference gateway that returned 503, hence `--setting-sources project`.
- **Codex headless A/B (2026-11-30, codex-cli 0.166.0, ChatGPT sign-in, `codex exec --ignore-user-config` with Orbit attached via `-c mcp_servers.orbit-core-native…`; baseline = installed Universal v0.32.0 runtime, candidate = this branch's `source/runtime/orbit_mcp.py`; owner config not modified):**

  | Scenario | v0.32.0 | Candidate | Status |
  |---|---|---|---|
  | Instructions reach model | `NONE` | `NONE` | FAIL: Codex did not surface MCP `instructions` to the model in this run |
  | A reopen existing project (read-only sandbox) | `orbit_project_scan`, `orbit_project_resume` (1 failed, retried OK) | `orbit_project_resume`, `orbit_project_scan`, `orbit_project_findings`, `orbit_task_list` | PASS both, no attributable uplift |
  | M multi-step feature, n=2 | BLOCKED | BLOCKED | Elevated Windows sandbox could not start any shell from this session: `CryptUnprotectData failed: 2148073483`; no files changed. With the default sandbox every command was `blocked by policy`. Not bypassed. |
  | F opt-out | BLOCKED (shell failed); 0 Orbit calls | BLOCKED; 0 Orbit calls | opt-out respected, task not completed |

  Codex has no `/orbit` equivalent in this branch; its installed `~/.codex/skills/orbit` was shared by both arms. Orbit's MCP server ran outside Codex's sandbox, so Orbit tools worked even when shell commands did not.
- **Antigravity headless (2026-11-30, agy CLI 1.5.14, `agy -p --output-format stream-json`, installed Orbit Universal v0.32.0 registered as `orbit-core-native`; candidate NOT RUN because `agy mcp add` has no session scope and would change the owner's global config):**

  | Scenario | v0.32.0 | Status |
  |---|---|---|
  | Instructions reach model | `NONE` (v0.32.0 has none) | expected |
  | Orbit tool callable | without allow-rule: `call_mcp_tool` auto-denied in headless mode; with session-only `--settings` `permissions.allow` for six Orbit tools: `orbit_project_scan` succeeded | PASS |
  | A reopen existing project | 0 Orbit attempts (only `run_command`, `read_file`); answered from git and files | FAIL (no unprompted use) |
  | M multi-step feature, n=2 | first action a shell command; headless auto-denied it and the turn ended with no files changed; 0 Orbit attempts before that | BLOCKED |
  | F opt-out | 0 Orbit calls; answered correctly (4 lines) | PASS |

  **Candidate (owner-approved temporary global `agy mcp add orbit-candidate` alongside the untouched `orbit-core-native`; removed afterwards and `~/.gemini/config/mcp_config.json` restored byte-identical, SHA-256 `5059852b…e938`):** instructions check NOT VERIFIED (run failed with model API `400 INVALID_ARGUMENT … function_declarations[27].parameters.properties[questions].items: missing field`); A reopen existing project: **unprompted** `orbit_project_resume` (first on `orbit-core-native`, denied by the session allow list, then on `orbit-candidate`, succeeded): PASS, n=1, versus 0 attempts on v0.32.0; M n=2: one run hit the same 400, the other's first shell command was auto-denied: BLOCKED; F: PASS. The 400 appeared in 2/5 candidate runs and 0/7 baseline runs while two Orbit servers were connected; Orbit's own `orbit_intake_propose.questions` declares `items`, so the cause is unattributed. Watch for it with a single Orbit server.
  Headless Antigravity needs explicit `permissions.allow` rules for MCP tools and commands; the CLI suggests `--dangerously-skip-permissions`, which was not used.
- **NOT VERIFIED:** Linux local run NOT RUN (CI only). Codex M/F need a run from the owner's own terminal or the Codex app, where the elevated sandbox can decrypt its credentials. Antigravity candidate multi-step NOT VERIFIED (headless command denial); IDE run NOT RUN. #183/#184/#188/#189 unchanged by this branch.
- **Change (this branch):** new user-invoked skill `source/claude-code/skills/orbit/SKILL.md` (`disable-model-invocation: true`), packaged by `scripts/build_plugin_suite.py` as `/orbit-core:orbit`. Automatic use still comes only from server instructions and `orbit-workflow-skill`.
- **Next safe action:** owner tries `/orbit-core:orbit <task>` in the desktop app after installing the candidate plugin; then repeat the harness for Codex and Antigravity. Do not claim automatic multi-step coordination: only the explicit command is demonstrated.

## 2026-11-27 — v0.34 Windows handle-pinning and POSIX descriptor-relative source-audit implementation

- Correct repository checkout: `E:\SOFTWARE\Plugin\Orbit-Core` is the owner's primary checkout. The original dirty context-aware worktree `E:\SOFTWARE\Plugin\wt-v034-context-aware` remains untouched. Security work is isolated in `E:\SOFTWARE\Plugin\wt-v034-filesystem-security`, branch `fix/v034-filesystem-security-20261127`. The primary checkout and active RAD security worktree remain untouched.
- Isolated repair branch base: `8620e4a` (committed context-aware branch head); the original context-aware worktree's pre-existing uncommitted changes were copied into this worktree and left untouched. Prior source/candidate containment commit: [`fde77820b004be8f172de723f8ffc37bf773367e`](https://github.com/samjuniors/Orbit-Core/commit/fde77820b004be8f172de723f8ffc37bf773367e). Latest security test commit: [`a8910328208fec8a3af12dc7e33e336878edca4e`](https://github.com/samjuniors/Orbit-Core/commit/a8910328208fec8a3af12dc7e33e336878edca4e), pushed to [draft PR #186](https://github.com/samjuniors/Orbit-Core/pull/186). It includes descriptor-relative POSIX source audit and deterministic Windows race regressions.
- Two deterministic Windows junction-race tests proved the previous candidate writer could write outside the project and the metadata-only structural scan could expose an outside-project filename. A new Win32 adapter now pins the root and each traversed directory without delete sharing, rejects reparse-point and hard-link leaf opens, and uses exclusive CREATE_NEW for specialist candidates. Structural/source scans and candidate writes are re-enabled on Windows through this adapter.
- Focused Windows validation for the source audit: **8 tests, PASS; 2 POSIX-only skipped**. Full Windows Python 3.12 suite: **857 PASS / 46 SKIPPED / 0 FAIL** in 131.512 seconds after POSIX source-audit integration and canonical/plugin mirror synchronization. POSIX-only tests are skipped on Windows.
- Installer runtime inventory includes `orbit_windows_fs.py` and `orbit_posix_fs.py`; focused disposable install planning confirms the canonical helper inventory. Exact-head CI run [#45981481552](https://github.com/samjuniors/Orbit-Core/actions/runs/45981481552) passed 5/5 across Ubuntu Python 3.10–3.13 and Windows Python 3.12. In a disposable copy, current-source release readiness, strict bundle parity, all three ZIP builds/checksums and extracted ZIP/MCP stdio smoke passed (**58 tools**). The artifacts were confined to the temporary copy. VERSION remains 0.33.1 and NEXT_VERSION 0.34.0; this is not a v0.34 release.
- A synthetic Claude SessionStart hook payload smoke passed against a temporary SQLite DB and stored no raw session ID/prompt/tool payload. This does not verify actual Claude Code hook delivery. No plugin update, hook activation or host configuration change was performed; installed plugin remains 0.33.1.
- Exact-head GitHub Actions run [#45981481552](https://github.com/samjuniors/Orbit-Core/actions/runs/45981481552) passed **5/5** on commit `a8910328208fec8a3af12dc7e33e336878edca4e`. POSIX descriptor-relative source and structural tests passed on Linux; Windows handle-pinning/race tests passed on Windows.
- Model routing remains advisory; no active-session model switching or authoritative quota telemetry is implemented. POSIX candidate writes, structural inventory and source-content audit use descriptor-relative operations with no-follow checks; exact-head Linux/Windows CI is green. Independent security review remains required. Network shares and unusual filesystem semantics remain outside the supported claim.
- The version-specific development gate is recorded in [RELEASE-ACCEPTANCE-v0.34.0.md](RELEASE-ACCEPTANCE-v0.34.0.md). Draft PR #186 is open; no merge, tag, release, plugin install or hook activation has been performed. Independent human security review and native Claude lifecycle acceptance remain required.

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

## 2026-12-02 — Windows DPAPI key stack replay (#208)

- Canonical live main remains `fae73b3027c7ac88d1386754093014c960e1b321`; latest prerelease v0.33.1, latest stable v0.30.0. Live repository has 179 branches, 59 open PRs and 11 open issues. Main CI last verified 5/5 at [#46105318966](https://github.com/samjuniors/Orbit-Core/actions/runs/46105318966). Main protection remains unverified (API 403); repository rulesets endpoint returned an empty list.
- [#206](https://github.com/samjuniors/Orbit-Core/pull/206) exact-head push CI [#46935017342](https://github.com/samjuniors/Orbit-Core/actions/runs/46935017342) passed 7/7. [#207](https://github.com/samjuniors/Orbit-Core/pull/207) exact-head push CI [#46935343851](https://github.com/samjuniors/Orbit-Core/actions/runs/46935343851) passed 7/7 (four Ubuntu Python jobs, Windows Python 3.12, and MCP stress Python 3.10/3.13). Old #202/#203 are closed unmerged as superseded.
- New draft #208 replays Windows DPAPI CurrentUser source-key storage onto verified #207. It adds write/delete-excluding share modes for key/stage file handles and the pinned local-NTFS parent chain, with adversarial tests for existing and subsequent file/directory writer handles. Exact-head CI is pending; no local Windows execution was available.
- Concurrent legacy migration that encounters ERROR_SHARING_VIOLATION from another active reader defers migration and returns the already-read key, preserving legacy bytes for a later launch.
- Scope remains local fixed NTFS only. DPAPI CurrentUser fresh-profile/second-user acceptance, recovery, cross-session/other-user mutex DACL and squatting, SQLite DB-open boundary, independent security review, and owner-profile Claude Code/Codex/Antigravity acceptance remain open. Final stage publication still uses path-based MoveFileExW; no ReFS/SMB/Darwin guarantee is claimed.
- v0.34.0 remains HOLD. No merge, release, install, deployment, paid spend, existing-profile migration or host permission change. Orbit Commander remains paused.


## 2026-12-03 ? PR #208 Windows DPAPI publication correction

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
