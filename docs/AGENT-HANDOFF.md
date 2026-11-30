# Orbit Core — cross-agent continuity and handoff

**Status:** maintained handoff contract plus a dated engineering snapshot, **not** authorization to merge, install, or release.
**Last reviewed:** 2026-11-30 (Asia/Kolkata).
**Project:** [samjuniors/Orbit-Core](https://github.com/samjuniors/Orbit-Core). The historic Orbit-Core-MCP URL redirects to this repository.
**Applies to:** ChatGPT, Claude Code, Codex, Antigravity and other authorized coding hosts. **Not** the separate Orbit Commander project (paused by owner).

## 2026-11-30 — Claude Code adoption: why Orbit was not used, and the fix

**Evidence snapshot; not authorization to merge, install or release. v0.34.0 stays on HOLD.**

- **Branch:** `feat/v034-claude-code-adoption-20261130`, stacked on [PR #194](https://github.com/samjuniors/Orbit-Core/pull/194) head `b87da46953c8d79b9f368ba1deeed2ddf5a13013` (itself on #191 `cdc7647`). Main is `fae73b3`. #194 supersedes #192 (same byte-budget fix, both platforms, green 7/7).
- **Root cause (observed in a live Claude Code 2.1.307 desktop session on Windows with v0.33.1 installed):** the MCP server connected and all 57 tools were registered, but (1) Orbit's `initialize` returned **no `instructions`**, so nothing in the model's context said when to use Orbit, while other servers' instructions were injected; (2) Claude Code **defers** MCP tool schemas, so the model sees only bare tool names; (3) the skill description had no trigger wording, so it was never selected; (4) lifecycle hooks are opt-in only. The server also reports `still connecting` at session start, so first-turn use depends on ToolSearch waiting. Result: this repository itself has no `.orbit` checkpoint and an empty task registry, i.e. earlier agents never used Orbit here.
- **Fresh-profile risk (Windows):** this was open on the original PR #195 head. The 2026-11-30 follow-up below resolves it for the Claude Code plugin with a Node.js launcher that discovers supported Python 3.10–3.13 installations and rejects the Microsoft Store execution alias; `ORBIT_PYTHON` is now an optional override.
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

### 2026-11-30 follow-up — default Claude Code prompt routing and Windows launcher

This follow-up supersedes the earlier conclusion that automatic multi-step Claude Code use was not demonstrated. The earlier 0/6 result measured the instructions-only candidate; it did not include a prompt-submission hook.

- **Implementation branch:** `codex/v034-claude-auto-route-20261130`, created from PR #195's `f8e738c` head. It is intended to update draft [PR #195](https://github.com/samjuniors/Orbit-Core/pull/195), not the separate security PR #200–#203 stack.
- **Default hook:** `source/claude-code/hooks/hooks.json` loads a `UserPromptSubmit` router. The Node script classifies prompt text and project-marker metadata; it injects project root/key context only for multi-step or multi-file software work. It skips one-step edits, factual questions and subagent prompts. The hook itself does not call MCP tools, read source files, write files or approve actions.
- **Tool sequence:** the injected context tells Claude to use `ToolSearch` to load `orbit_project_resume` and `orbit_project_scan` before native file inspection/planning, then use `orbit_task_plan` with `confirm_write=false` for a read-only `PREVIEW_ONLY` proposal. `confirm_write=true` remains gated on explicit user approval.
- **Windows launcher:** `source/runtime/orbit-launcher.js` is used by the Claude plugin MCP manifest and the opt-in lifecycle hook. It discovers supported Python runtimes on Windows/macOS/Linux, rejects the Windows Store alias, and keeps `ORBIT_PYTHON` as an optional executable-path override. Node.js 18+ is required for the Claude plugin launcher and prompt hook.
- **Live acceptance (Windows, Claude Code 2.1.332, Opus 5.5, project-scoped plugin directory, `--permission-mode auto`):** a multi-file configuration-layer request did not name Orbit or any Orbit tool. The default hook ran, then Claude used `ToolSearch`, `orbit_project_resume`, `orbit_project_scan` and `orbit_task_plan(confirm_write=false)` in the same turn. The user explicitly requested a plan only; no project files were edited. **PASS.** A separate one-step factual question emitted no routing context and made no Orbit calls. **PASS.**
- **Permission nuance:** the headless CLI's default permission mode with prompts disabled denied MCP calls. Repeating with `--permission-mode auto` allowed the read-only Orbit sequence and preview. Interactive Claude Code should use its Auto permission mode; this does not approve write-capable operations.
- **Local validation:** Node hook tests and launcher tests pass; `claude plugin validate` passes with advisory warnings (listing icon missing; network-host declarations not analyzed). `prepare_release_candidate.py --rebuild-content-drift` rebuilt the MCPB (SHA-256 `5fa0…`); strict bundle parity, release readiness metadata, release ZIP verification and the 59-tool ZIP smoke pass. Full Windows `python -m unittest discover -s tests -v` suite: **949 tests, 67 skipped, 0 failures** in 172.474 seconds. GitHub Actions returned no PR-triggered workflow run for head `352d5ac`; exact-head CI is **NOT VERIFIED** (local execution only).
- **Remaining HOLD:** v0.34.0 is not released or merged. Issues #183, #184, #188 and #189 remain open; security follow-up PRs #200–#203 remain draft/unmerged; independent human security review is NOT DONE. Codex acceptance is BLOCKED: local Codex CLI 0.166.0 is present, but an isolated `codex exec` run with a temporary v0.34 MCP override returned 401 Unauthorized (missing bearer). The global Codex MCP still points to `.orbit-universal\0.32.0\orbit_mcp.py` and `codex plugin list` shows no Orbit plugin. No global config or auth settings were changed. Antigravity signed-in acceptance remains NOT VERIFIED. The plugin listing icon is still missing. No user-profile installation, global hook activation, merge, tag or publication was performed.

- **Historical next action (superseded):** the owner was asked to try the manual `/orbit-core:orbit` command. The default prompt router now provides automatic context for the tested multi-step Claude Code path; Codex and Antigravity acceptance remains the next host-validation work.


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
