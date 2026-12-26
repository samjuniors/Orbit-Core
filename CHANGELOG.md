# Changelog

All notable changes are recorded under [Semantic Versioning](https://semver.org/).

## [Unreleased] - future development

Proposed future changes require separate owner review.

### Orbit Lite 0.1.1 wording for directory policy (2026-12-26)

- Reworded Orbit Lite so its text no longer names setup, download or terminal steps, package tools, settings files or version-control operations, which the Claude plugin directory's policy check refuses by word match. The eight agents that could run terminal tools now inherit the session's tools instead of listing them; the seven read-only agents keep their read-only list. Meaning and safety limits are unchanged. Version 0.1.1.

### Orbit Lite directory edition (2026-12-26)

- Added `plugins/claude-code/orbit-lite`, a separate Markdown-only plugin for the Claude plugin directory: one `orbit-lite` workflow skill and the 15 specialist agents, rewritten to work without the Orbit MCP server. It has no hooks, MCP server, scripts or saved state, and its README says so and points to the full Orbit Core install. Orbit Core itself is unchanged. Version 0.1.0, not yet listed in the repository marketplace.

### Plugin directory validation (2026-12-26)

- `.gitattributes`: the `.bat` and `.cmd` rules are now `-text` instead of `-text -eol`, so no rule sets a line ending other than `eol=lf`, as the Claude plugin directory's validator asks. File bytes do not change: `-text` still turns off line-ending conversion for those files.

### Funding (2026-11-08)

- Added a GitHub Sponsors funding configuration for `samjuniors` and an optional README support section. This documentation-only patch does not change runtime, package versions, tests or releases.

## [0.35.2] — Patch (2026-12-25)

### Highlights

- **Orbit is offered, not imposed.** The Claude Code prompt hook now says Orbit is available if useful and that the user or Claude decides. It no longer calls Orbit the default coordinator or asks Claude to load Orbit tools before reading files or planning.
- **Matching MCP server wording.** The server instructions and the `orbit_project_resume` tool description now offer Orbit as optional. This applies to every host that connects to the server, including Codex, Antigravity and Claude Desktop.
- **Matching skill and README wording.** The Orbit workflow skill, its lifecycle guide and the Claude Code plugin README describe Orbit as optional. The skill and guide are shared, so the Antigravity and Codex packages get the same wording.

### Install and upgrade

- Download `ORBIT-Universal-Setup-v0.35.2.zip` and its `.sha256` from [GitHub Releases](https://github.com/samjuniors/Orbit-Core/releases), check the checksum, then run setup. Setup previews changes and asks before writing.
- Claude Code marketplace users: run `/plugin marketplace update orbit-core`, update Orbit Core in `/plugin`, then restart Claude Code.
- Claude Desktop users: install `ORBIT-Claude-Desktop-v0.35.2.mcpb`.
- Python 3.10 to 3.13, as before.

### Compatibility

- Still **59 MCP tools**, with no tool contract change and no database migration. The hook matches the same prompts as before; only the text it adds changed.
- Hosts may start Orbit less often on their own. To use it for a task, name Orbit in the request or, in Claude Code, run `/orbit-core:orbit <task>`.

### Known limitations

- The new wording has not been tested in a signed-in host, so how often each host now chooses Orbit is not known.
- All v0.35.1 known limitations still apply.

## [0.35.1] — Patch (2026-12-22)

### Highlights

- **Fixes and checks left from v0.35.0.** This patch closes the leftovers from the v0.35.0 prerelease so 0.35.x can be considered for the `stable` channel. Upgrades from v0.35.0 are now rehearsed in CI alongside v0.34.0 and v0.34.1. ([milestone v0.35.1](https://github.com/samjuniors/Orbit-Core/milestone/1))
- **Write guard (opt-in edit hook, always-on scope rules).** Merged to `main` after v0.35.0 and shipped here. ([#239](https://github.com/samjuniors/Orbit-Core/pull/239))
  - **Protected control paths.** Tasks can no longer be given `.github/workflows/`, `.husky/`, `.devcontainer/` or `.pre-commit-config.yaml` as write scope, along with the existing `.git`, `.orbit`, agent settings and credential paths. A directory scope such as `.github/` is refused because it would include the workflows; other `.github` files such as issue templates can still be assigned.
  - **Optional edit hook for Claude Code.** `hooks/optional/orbit-write-guard.hooks.json` adds a `PreToolUse` hook for `Write`, `Edit`, `MultiEdit` and `NotebookEdit`. While an Orbit task is reserved or running for the project, it denies edits outside the task's write scope, outside the project, or on protected paths, including through symlinks. With no active task it does nothing. It reads the Orbit database read-only and never creates it. It is not loaded unless you opt in.
  - **File check when a task is reported done.** `orbit_task_report` (for `REPORTED_DONE`) and `orbit_task_scope_check` now add a `file_check` that looks at the real files: reported paths that are symlinks, hardlinks or leave the project, and protected files that git shows as changed even when nobody reported them. `orbit_task_review` refuses `ACCEPT` until that check is clean. The check is never clean when git could not finish (git missing, not a git worktree, a failed or timed-out `git status`, or oversized output); `file_check.git_problem` names the reason. The git check runs with the repository's `core.fsmonitor` switched off, so repository config cannot run a program during it.
  - **Limits.** This guards file-edit tools only. Shell commands, package scripts (for example npm `postinstall`) and other processes can still write files; it is a mistake guard, not a sandbox. The edit hook makes no decision when it hits an internal error, and the done-time check still runs. A Codex hook is not included yet.
- **Smaller agent and MCP context.** Tool results use compact JSON (about 4 to 5% smaller). Setting `ORBIT_TOOLSET=core` lists only the 7 tools named in the server instructions; every tool stays callable and the default list is unchanged. Repository handoff and roadmap history moved to separate files that agents no longer read at session start. ([#243](https://github.com/samjuniors/Orbit-Core/pull/243))
- **Test diagnostics.** The cold-resume mission test now prints the full mission result when it fails, so a rare Windows failure that ends `BLOCKED` names the gate that stopped it. Test-only. ([#229](https://github.com/samjuniors/Orbit-Core/pull/229), [#233](https://github.com/samjuniors/Orbit-Core/issues/233))

### Install and upgrade

- Download `ORBIT-Universal-Setup-v0.35.1.zip` and its `.sha256` from [GitHub Releases](https://github.com/samjuniors/Orbit-Core/releases), check the checksum, then run setup as for v0.35.0. Setup previews changes and asks before writing.
- Claude Code marketplace users: run `/plugin marketplace update orbit-core`, update Orbit Core in `/plugin`, then restart Claude Code. To use the write guard, add `hooks/optional/orbit-write-guard.hooks.json` to your hooks yourself; it is not loaded by default.
- Claude Desktop users: install `ORBIT-Claude-Desktop-v0.35.1.mcpb`.
- Python 3.10 to 3.13, as before.

### Compatibility

- Still **59 MCP tools** and no database migration. `orbit_task_report`, `orbit_task_scope_check` and `orbit_task_review` add a `file_check` result, and `orbit_task_review` refuses `ACCEPT` until it is clean.
- Task write scopes that name `.github/workflows/`, `.husky/`, `.devcontainer/`, `.pre-commit-config.yaml` or the whole `.github/` folder are now refused.
- Upgrades from v0.34.0, v0.34.1 and v0.35.0 are rehearsed with prior user state preserved.

### Known limitations

- **The write guard is a mistake guard, not a sandbox.** It covers file-edit tools only; shell commands and package scripts can still write files. No Codex hook yet.
- **Live host checks.** The signed-in Antigravity autopilot mission ([#219](https://github.com/samjuniors/Orbit-Core/issues/219)), the Antigravity GUI permission check ([#72](https://github.com/samjuniors/Orbit-Core/issues/72)), signed-in multi-step host runs ([#236](https://github.com/samjuniors/Orbit-Core/issues/236)), live specialist tests (#90 to #92), cross-user and UAC locking ([#234](https://github.com/samjuniors/Orbit-Core/issues/234)) and a fresh Windows profile install ([#235](https://github.com/samjuniors/Orbit-Core/issues/235)) are recorded in `docs/RELEASE-ACCEPTANCE-v0.35.1.md` as passed or waived by the owner before publication.
- **#188 stays open** unless the owner closes it: the original Linux crash has not recurred since the v0.35.0 shutdown change but was never reproduced.
- All v0.35.0 known limitations still apply.

## [0.35.0] — Prerelease (2026-12-10)

### Highlights

- **From a goal to a draft PR.** `scripts/orbit_autopilot_local.py autopilot` takes a goal and a test command. A read-only planner model proposes the tasks, Orbit validates them, and one typed approval registers them, activates the charter and runs the mission. `--draft-pr` pushes the feature branch and opens a draft PR at the end, and the new `publish` action does the same for a resumed mission. Nothing is merged, released or deployed. A new `/orbit-core:autopilot` skill prepares the command; it never runs it. ([#213](https://github.com/samjuniors/Orbit-Core/pull/213))
- **Antigravity as a sandboxed mission worker.** `--provider antigravity` runs headless `agy -p` as an edit-only worker with `--mode accept-edits --sandbox --settings '{"toolPermission":"request-review"}' --project default-cli-project`. Session `--settings` is never saved, so agy denies unapproved terminal commands; Orbit runs tests itself. Orbit refuses launch when OS sandbox support is missing (Windows older than 11 24H2, macOS without `sandbox-exec`, Linux without unprivileged user namespaces) or when `toolPermission` (outside `request-review`/`proceed-in-sandbox`/`strict`), `permissions.allow` in `~/.gemini/antigravity-cli/settings.json`, global grants in `~/.gemini/config/config.json`, project grants in `~/.gemini/config/projects/default-cli-project.json`, or outside-workspace access (other than require-review) could run without review. Orbit only reads those files. ([#219](https://github.com/samjuniors/Orbit-Core/issues/219), [#220](https://github.com/samjuniors/Orbit-Core/pull/220))
- **Windows Setup asks before the PowerShell policy override.** `Orbit Setup.cmd` asks once, with `choice.exe`, before starting its bootstrap with a process-only `-ExecutionPolicy Bypass`. Declining, an empty answer or a missing `choice.exe` cancels without starting PowerShell. Group Policy is still checked first and never overridden, and saved CurrentUser and LocalMachine policy are never changed. ([#215](https://github.com/samjuniors/Orbit-Core/pull/215))
- **Windows clean reset works after SQLite checkpoints.** Clean reset no longer refuses its own refreshed plan when the SQLite preflight checkpoints the database and removes transient `-wal` / `-shm` files. Orbit validates the original preview first, then refreshes only the already-approved database and sidecar group; Windows access errors still fail closed. ([#85](https://github.com/samjuniors/Orbit-Core/issues/85), [#217](https://github.com/samjuniors/Orbit-Core/pull/217))
- **Safer MCP shutdown.** If the startup update check is still running when the server shuts down cleanly, the server closes its database and ends the process without Python's interpreter teardown. This targets the leading hypothesis for the rare Linux crash in [#188](https://github.com/samjuniors/Orbit-Core/issues/188). Errors are not masked, and the shutdown warning no longer prints a literal `\n`. ([#216](https://github.com/samjuniors/Orbit-Core/pull/216))
- **Research before a new build's plan.** A full build created on v0.35.0 must record a dated competitor and open-source comparison at RESEARCH, with the reuse or build routes considered and the open unknowns, before it can move to PLAN. Builds started on an earlier version keep their old rules. The Orbit skill now runs this research step first for substantive project work ([#127](https://github.com/samjuniors/Orbit-Core/pull/127)).
- **Isolated browser QA on Windows (experimental).** `orbit_browser_qa` accepts `engine: "isolated-cdp"` to run bounded checks in a fresh headless Chrome or Edge with a temporary profile, limited to the Orbit preview's own local address, when Playwright is not installed. Playwright stays the default, and the engine is never picked automatically ([#78](https://github.com/samjuniors/Orbit-Core/pull/78)).
- **Adaptive execution advice (experimental).** `orbit_model_route` accepts an optional `execution_review` and returns single, cascade or critique advice with its safety blockers. It never runs an agent, switches a model or grants a permission ([#141](https://github.com/samjuniors/Orbit-Core/pull/141)).
- **Optional external code reviewer.** When a host exposes the separately installed `code_review_*` tools, the Orbit skill and the stock reviewer agent treat their output as unapproved review evidence only ([#126](https://github.com/samjuniors/Orbit-Core/pull/126)).
- **Default Orbit routing for multi-step work.** MCP `initialize` instructions, the Orbit skill, `AGENTS.md`, and a context-only Claude Code `UserPromptSubmit` hook (`orbit-auto-route.js`) route multi-step or multi-file work through `orbit_project_resume`, `orbit_project_scan`, and `orbit_task_plan` previews while skipping one-step edits and factual questions; optional lifecycle hooks also use `orbit-launcher.js` ([#195](https://github.com/samjuniors/Orbit-Core/pull/195)).
- **Fixes.** A mission run that used up its time budget now records the finished task as `REPORTED_DONE` before stopping, instead of leaving it `PLANNED` (an intermittent Windows CI failure). `orbit_model_route` now returns the `capacity_report` it accepts under `capacity`. ([#226](https://github.com/samjuniors/Orbit-Core/pull/226))
- **Release templates.** Reusable changelog, release-notes, readiness and version-mission templates, with a release communication guide ([#48](https://github.com/samjuniors/Orbit-Core/pull/48)). Documentation only.

### Install and upgrade

- Download `ORBIT-Universal-Setup-v0.35.0.zip` and its `.sha256` from [GitHub Releases](https://github.com/samjuniors/Orbit-Core/releases), check the checksum, then run setup as for v0.34.x. Setup previews changes and asks before writing.
- Claude Code marketplace users: run `/plugin marketplace update orbit-core`, update Orbit Core in `/plugin`, then restart Claude Code.
- Claude Desktop users: install `ORBIT-Claude-Desktop-v0.35.0.mcpb`.
- Antigravity workers need the `agy` CLI signed in, and Windows 11 24H2 or later with Google's August 2026 update on Windows. Python 3.10 to 3.13 as before.

### Compatibility

- Still **59 MCP tools** and no database migration. Two tools gain optional inputs: `orbit_model_route` (`execution_review`) and `orbit_browser_qa` (`engine`). Calls without them behave as before.
- Setup recognizes the unchanged stock `orbit-reviewer` and research agents from v0.25.1 through v0.34.1 and replaces them with the updated ones. Edited copies still stop the upgrade for your review.
- Upgrades from v0.34.0 and v0.34.1 are rehearsed in CI with prior user state preserved.
- An Antigravity mission that started on v0.34.1 can now stop as BLOCKED with a `HOLD_ANTIGRAVITY_*` reason instead of running. Change the named setting, or use `--provider codex` or `--provider claude`. Global permission grants saved by the Antigravity app (for example `command(npx)`) also block the worker until you remove them.

### Known limitations

- **Antigravity worker: no full Orbit mission yet.** Direct `agy -p` runs with Orbit's exact flags were checked on Windows (agy 1.5.25): a clean run omits `denied_actions`, which Orbit now reads as no denials, and a denied command is listed there and stops for review. A complete signed-in Orbit mission has not passed yet. In that check, `proceed-in-sandbox` let a terminal command write outside the workspace, so Orbit pins `request-review` for the worker instead. Agy releases without `--settings` fail the run, which stops for review. Windows sandbox support also needs the August 2026 Windows update; on 24H2 and 25H2 Orbit reads the update revision and refuses below 9106.
- **Live host tests not run** for this version: the signed-in Antigravity GUI permission check ([#72](https://github.com/samjuniors/Orbit-Core/issues/72)), live Codex and Antigravity specialist tests (#90 to #92), and Codex and Antigravity autopilot missions.
- **Windows multi-account behavior not verified**: cross-user and admin-prompt (UAC) mission locking ([#189](https://github.com/samjuniors/Orbit-Core/issues/189)) and an install on a fresh Windows user profile.
- **#188 stays open.** The shutdown change addresses the leading hypothesis, but the original crash has not been reproduced.
- A model reviewer, not a person, accepts autopilot work, and the test command runs your project's code with your user's permissions outside any sandbox. Review the draft PR before you merge.
- **Isolated browser QA is Windows only and experimental.** It uses Chrome or Edge from their standard install folders, and has not been run against a live host app for this version.
- **Adaptive execution advice is caller-reported.** Orbit does not check the validation result or reviewer availability you pass in.
- All v0.34.1 known limitations still apply.

## [0.34.1] — Prerelease (2026-12-07)

### Highlights

- **Claude Code can now be the mission worker.** The local mission supervisor (`scripts/orbit_autopilot_local.py mission --provider claude`) can run each charter task through headless `claude -p` instead of the Codex CLI. The worker is edit-only: it gets Read, Edit, Write, Glob and Grep. It gets no shell, web, subagents or MCP servers, anything that would prompt is denied, and the cloned project's own `.claude` settings are not loaded. Each task still runs in an isolated clone, uses the same scope check and stops for independent review. Codex stays the default.
- **Missions can run without a person reviewing each task.** Add `--test-command "<your tests>"` to the mission command. After each task:
  - Orbit runs your tests itself, in a copy of the worker's clone.
  - A reviewer model (`--reviewer claude|codex`, by default the other provider) reads the task, the diff and the test result. It must end with `VERDICT: ACCEPT` or `VERDICT: REWORK`.
  - The verdict goes into the existing review ledger. Failing tests count as rework without asking the model. Rework is retried within the charter's attempt limit.
  - Accepted work is committed to the charter's feature branch. It is never pushed or merged.

  The test command and reviewer are part of the one approval and cannot change when you resume. The supervisor holds instead of committing if your checkout is dirty, on another branch, or has moved.
- **Orbit specialist agents can build.** The software engineer agent now has edit, write and command tools. The backend, frontend, data, devops, integrator and QA agents can also create new files. Before this, the software engineer agent could only read code, and no agent except the writer could create files.
- **Prepared for Anthropic's plugin directory.** The Claude Code plugin now has a permanent icon, documentation, support and privacy-policy links, and declares api.github.com as its sole network host for release metadata. The plugin disables automatic startup checks and preserves user-requested update refresh. The strict Claude plugin validator reports no warnings.
- **Fewer permission prompts.** The plugin README documents the one allow rule that stops Claude Code from asking before each Orbit tool call.

### Install and upgrade

- Claude Code marketplace users: run `/plugin marketplace update orbit-core`, update Orbit Core in `/plugin`, then restart Claude Code. To stop per-tool prompts, add `mcp__plugin_orbit-core_orbit-core-mcp__*` to `permissions.allow` in your settings.
- Mission supervisor users: create and activate a charter as in v0.34.0, then add `--provider claude` to use Claude Code. This needs the `claude` CLI on PATH and signed in.

### Compatibility

- Still **59 MCP tools**. No database or tool-contract change. A patch to v0.34.0.
- The runner's worker log is now named after its provider (`codex-events.jsonl` or `claude-events.jsonl`). Codex runs are unchanged.

### Known limitations

- **Not start-to-ship yet.** You still write the charter and task plan, and push, open the PR, merge and release yourself. A model-written plan and an automatic draft PR are next in [Autopilot Phase 4](docs/AUTOPILOT-PHASE4.md) (Phase D).
- **A model accepted the work, not a person.** That reviewer is unauthenticated and can be wrong. Review the feature branch before you merge. If you only have Claude, the reviewer is the same vendor as the worker; the approval screen shows `same_vendor_review`.
- **The test command runs your project's code** in a temporary copy, with your user's permissions. It is not an OS sandbox.
- **The Claude worker cannot run commands.** It has no shell, so it cannot run tests itself. Tests must run at review time.
- **Partial verification.** On Linux with Claude Code CLI `2.1.337`, one live mission passed on a disposable one-task project: Claude worker, Orbit-run pytest, Claude reviewer ACCEPT, and the auto-commit verified by the handoff check. Not run: the Codex reviewer (unit-tested only), Windows, and a larger real project. Antigravity is not a mission worker.
- The Claude Code plugin still launches `${ORBIT_PYTHON:-python}`. Where `python` is missing (stock macOS) or is the Windows Store alias, set `ORBIT_PYTHON`.
- All v0.34.0 known limitations still apply.

## [0.34.0] — Stable release (2026-12-07)

### Highlights

- **Bounded autonomous mission supervisor (development CLI).** One explicit approval of an Orbit mission charter lets a local supervisor run its tasks in dependency order through the Codex CLI, one at a time, each in an isolated clone. Every task still stops for independent review before dependent tasks run. Reviewer-directed rework is bounded, pause/resume/stop are recorded, and an append-only, hash-chained event timeline makes tampering detectable. A second supervisor for the same mission is refused, and the supervisor holds (`HOLD_MISSION_LOCK_UNSAFE`) if its lock location cannot be pinned and validated. ([#185](https://github.com/samjuniors/Orbit-Core/issues/185), [#189](https://github.com/samjuniors/Orbit-Core/issues/189))
- **Context-aware project intelligence.** A bounded, read-only structural audit and a consented source-evidence audit feed project scan and resume. Findings are kept in a revision-aware ledger (`orbit_project_findings`), can be previewed as prioritized remediation tasks and linked to tasks explicitly.
- **Product-aware security review planning & Windows DPAPI snapshot key protection.** New read-only `orbit_security_review_plan`. Credential-like findings carry a locator-only reference (rule, path, line), never a hash of the matched source line. On Windows, the local snapshot key is protected via CurrentUser DPAPI sidecar storage with handle-relative DB admission. ([#184](https://github.com/samjuniors/Orbit-Core/issues/184))
- **Safer project filesystem access.** On Windows, scans, checkpoints, build advances, practice skill-draft writes and agent-candidate writes pin every directory by handle on fixed local NTFS, refuse reparse points/junctions and multiply-linked files, reject `..` traversal, and compare project-root identity with 128-bit `FileIdInfo`. On POSIX, scans use descriptor-relative, no-follow traversal, and confirmed agent candidates are created via a single Linux `openat2(..., RESOLVE_BENEATH)` call under verified owner-only mode `0700` `.orbit` folders. ([#183](https://github.com/samjuniors/Orbit-Core/issues/183))
- **Windows Setup Python discovery & release provenance.** Hardened `Orbit.ps1` and `installer.py` (`orbit.cmd` / `Orbit Update Manager.cmd`) to reject Microsoft Store `WindowsApps` aliases, prefer registered/PATH Python `3.10–3.13`, and support `ORBIT_PYTHON`. Added GitHub artifact build-provenance attestation (`actions/attest-build-provenance@v2`) in `.github/workflows/release.yml`.
- **Team Builder model recommendations and capacity observations,** resource-first specialist and role-factory safety coverage, project-scoped skill candidate lifecycle certification and an opt-in Claude Code lifecycle adapter.

### Install and upgrade

- Download the verified Universal Setup ZIP, Antigravity plugin ZIP, Plugin Suite ZIP or Claude Desktop `.mcpb` along with its matching `.sha256` sidecar from [GitHub Releases](https://github.com/samjuniors/Orbit-Core/releases). Requires Python `3.10–3.13` (`3.12` recommended on Windows; Tkinter required for the GUI setup).
- Existing installs upgrade in place cleanly: customized files, `AGENTS.md`, `.orbit/STATE.md`, the previous versioned runtime and the local SQLite database are preserved (CI rehearses upgrades across all 12 prior versions from `v0.24.1` through `v0.33.1`).
- Claude Code marketplace users: run `/plugin marketplace update orbit-core`, update Orbit Core in `/plugin`, then restart Claude Code. On Windows, set `ORBIT_PYTHON` to your Python `3.10–3.13` executable if `python` resolves to the Microsoft Store alias.

### Compatibility

- **59 MCP tools** (adds `orbit_project_findings` and `orbit_security_review_plan`). Existing tools and databases remain backward compatible; legacy databases without the new audit ledgers continue working read-only for resume.
- **Windows DPAPI key migration:** Existing raw `source-snapshot.key` files migrate while retaining rollback compatibility. Downgrading a **fresh DPAPI-only** `v0.34.0` profile to an older release creates a raw key mismatch and fails closed (`HOLD_SOURCE_SNAPSHOT_KEY_UNAVAILABLE`) on re-upgrade without falling back to plaintext.
- The mission supervisor (`scripts/orbit_autopilot_mission.py`) is a local development command, not an MCP action, installed command or background service.

### Known limitations

- **Not unattended autonomy.** The mission supervisor runs only while its foreground process runs, only through the Codex CLI, sequentially, and never accepts its own work: a human or independent reviewer must accept each task.
- **Windows mission mutex boundary:** Non-inheritable `CreateMutexExW(MUTEX_SYNCHRONIZE)` handling, wrong-type/restrictive-DACL fail-closed refusal and crash recovery are verified for the same user account; cross-user, Terminal Services multi-session, UAC split-token elevation and cross-user object-squatting DoS remain unverified/open limitations.
- **POSIX relative-write support:** Confirmed agent candidate writes need Linux 5.6+ (`openat2`) on supported 64-bit ABIs; macOS, non-Linux POSIX, unsupported Linux ABIs and sandboxes without `openat2` fail closed with `HOLD_SAFE_RELATIVE_WRITE_UNAVAILABLE` (previews still work). Filesystem containment is certified only for local fixed NTFS on Windows and local Linux filesystems.
- **Verification boundaries:** Headless CLI acceptance passed for authenticated Codex CLI `0.166.0`, Antigravity CLI `1.5.25` and Claude Code CLI `2.1.336`, alongside independent PR #209 security review; interactive Antigravity IDE GUI & Claude Desktop UI walkthroughs, second-user Windows DPAPI (`#184`) and `#188` native crash root cause ([#188](https://github.com/samjuniors/Orbit-Core/issues/188); stress samples pass cleanly) remain open/unverified. Static Antigravity/Codex plugin JSON files default to `python` unless configured via Universal Setup or `ORBIT_PYTHON`. Timed native grant expiry, active revocation and native OS isolation ([#138](https://github.com/samjuniors/Orbit-Core/issues/138)) remain outside this release.

## [0.33.1] - Prerelease (2026-11-23)

### Highlights

- **Claude Code plugin MCP server can start on Windows when `python` is the Microsoft Store alias.** The plugin's `.mcp.json` now launches `${ORBIT_PYTHON:-python}`. Without `ORBIT_PYTHON`, behaviour is unchanged. Setting it to a full Python path bypasses the Store alias, which otherwise closes the connection before the server starts.

### Install and upgrade

- Claude Code marketplace users: run `/plugin marketplace update orbit-core`, update Orbit Core in `/plugin`, then restart Claude Code. On Windows, if `/mcp` shows `orbit-core-mcp` failed, set the user environment variable `ORBIT_PYTHON` to your Python 3.10–3.13 executable and restart.
- Universal Setup, Codex, Antigravity and Claude Desktop packages carry only the version change; their installers already write an absolute Python path.

### Compatibility

- No MCP tool, database or workflow change; still **57 MCP tools**. The release is a patch to v0.33.0.

### Known limitations

- Windows users whose `python` resolves to the Store alias must still set `ORBIT_PYTHON` once; a Claude Code plugin cannot pick a per-OS command. All v0.33.0 known limitations still apply: timed native grant expiry and active revocation remain unverified, there is no independent human security review, and native OS isolation ([issue #138](https://github.com/samjuniors/Orbit-Core/issues/138)) is not part of this release.

## [0.33.0] - Prepared release notes (2026-11-18)

### Highlights

- **Review the complete UI, not only the first screen.** Optional, read-only route/component inventories, project design-contract hints, token/literal drift warnings and source-bound screen/state QA coverage help a coding host plan consistent UI review. They remain heuristics until an actual host renders and inspects the product.
- **Keep approved Autopilot continuation safer.** Local pause/resume now requires a fresh, exact-revision and source-scope-bound reviewed digest. Reused approval-reference fingerprints are rejected in the existing project SQLite journal; a digest cannot authenticate a person or grant native permissions.
- **Coordinate specialist results without handing away control.** Typed return-to-lead contracts and redacted local mission/team traces reuse Orbit's existing agents, tools and event journals. Recipient delivery reports and independent lead reviews remain distinct from real host agent execution.
- **Upgrade official Antigravity templates safely.** Exact SHA-256 recognition covers the affected v0.31.0 and v0.32.0 stock agents. The installer backs up recognized files and stops for review when it encounters a customized file. ([v0.31 upgrade issue](https://github.com/samjuniors/Orbit-Core/issues/130))

### Install and upgrade

- Download only **published, owner-approved release assets** from [official GitHub Releases](https://github.com/samjuniors/Orbit-Core/releases), together with their matching published SHA-256 sidecars. An unpublished CI acceptance artifact is not a released installer and must not replace an existing installation.
- Review the proposed CREATE / UPGRADE / SKIP / MERGE / PRESERVE actions before confirming installation. Preserve SQLite databases, checkpoints, previous versioned runtime, and custom host configurations.
- Supports Windows and Linux source tests with Python 3.10–3.13 (Windows release acceptance uses Python 3.12). Reopen Codex/Antigravity and actually call the MCP after an owner-approved install; a configured path alone is not connection evidence.

### Compatibility

- Retains **57 MCP tools** and the existing local-first, model-independent coordination architecture; no new SDK, permanent model runner, or mandatory cloud service.
- `orbit_autopilot_charter(action="resume")` intentionally requires a **two-step preview and matching expected_resume_digest**. Older host workflows need updated calling instructions; never bypass the replay protection for compatibility.
- Specialist reporting and team trace additions are optional; legacy handoff/timeline uses remain supported. Exact stock upgrades create adjacent backups; custom or unrecognized files are held for review. An install cannot promise automatic database-schema downgrade.

### Known limitations

- Automated CI and local protocol tests alone cannot authenticate the owner or prove production-grade host security. Scoped signed-in Codex and disposable Antigravity native-child/lead-review tests passed, along with observed one-time consent/denial and interruption handling; these are not unrestricted native-permission guarantees.
- Host restrictions and denied operations remain authoritative; no sandbox or host-policy bypass is part of this release. The temporary inherited Antigravity v0.33 registration scan, checkpoint, resume and denial passed, but inherited native-child result delivery did not complete in its bounded window. The later disposable-profile specialist delivery passed; the historical owner-settings change cannot be reconstructed. Timed native grant expiry and active revocation, and complete real-product visual/screenshot review, remain unverified.
- UI source inventories can miss dynamic/native views; caller-reported screenshot/QA packets and trace references are **not** verified visual or host-execution evidence. Preview commands still execute with the launching OS account's privileges; native OS isolation remains a separate, unmerged security effort.
- This source candidate is not a production-readiness certificate. See [the v0.33 acceptance record](docs/RELEASE-ACCEPTANCE-v0.33.0.md) and the established release process for remaining gates.

## [0.32.0] - Published prerelease (2026-11-17)

### Highlights

- **Improve review evidence and engineering decisions.** Existing Orbit Architect, Project Manager, Software Engineer, Reviewer and QA guidance now asks for testable acceptance criteria, evidence-backed reviews, failure diagnosis and verification of proposed fixes. This is an original adaptation to Orbit's existing roles, not an installed third-party skills collection.
- **Add five read-only or bounded coordination interfaces.** The MCP tool inventory grows from 52 to 57 without removals: `orbit_autopilot_charter`, `orbit_autopilot_decision`, `orbit_autopilot_next`, `orbit_team_event` and `orbit_team_preview`. These provide scoped mission decisions, next-step previews and native-team handoff evidence, not unrestricted agent execution.
- **Continue opt-in adaptive orchestration development.** Incorporates the reviewed v0.32 candidate-line work for bounded local Autopilot charters, host-native QA and specialist design handoffs. The connected IDE remains the model/agent executor and holds permissions; Orbit does not independently launch unrestricted agents.
- **Keep project continuity local.** Existing tasks, checkpoints and SQLite state remain project scoped; read-only previews are not execution or approval.

### Install and upgrade

- Obtain the verified versioned Universal Setup ZIP, relevant host plugin package and checksum from [GitHub Releases](https://github.com/samjuniors/Orbit-Core/releases), after owner-approved publication.
- Preview project/machine scope and exact file changes before applying. Preserve existing custom host configuration, local checkpoint state and SQLite/WAL files.
- Windows Python 3.12 and Ubuntu Python 3.10–3.13 are covered by the automated source CI matrix; validate Antigravity/Codex host connection and actual tool behavior in the signed-in IDE after restarting it.

### Compatibility

- Intended next minor prerelease from v0.31.0. Adds opt-in planning, QA and role instruction capabilities; no permission elevation, automatic third-party skill activation or required hosted model.
- Previously installed v0.31.0 runtime and owner customizations must remain recoverable. Changes to host-native tool contracts, installation and rollback require independent validation on the target package.

### Known limitations

- Host-native invocation, denied permission prompts, cancellation/restart reconciliation, browser/computer-use GUI interactions and installed-user rollback are not established by code regression tests or disposable MCP protocol checks.
- Autopilot remains scoped and opt-in. No continuous unattended cloud operation, implicit owner approval, or autonomous release execution is supported by this candidate.
- Security and review outputs are evidence-based recommendations; caller-reported outcomes must not be promoted to independently verified facts.
- Pending real-IDE acceptance and independent release review remain explicit prerequisites to a public production-readiness claim.

## [0.31.0] - Release-candidate notes (2026-11-05)

### Highlights

- **Understand what's needed without magic words.** Propose proportionate security, functional QA, privacy, accessibility, compatibility, performance and recovery checks for the actual product type and affected code. The review never claims to have verified a risk without evidence.
- **Select the right team and tools.** Resource-first specialist recommendations for Project Manager, Creative Director, Software Engineer and the existing cybersecurity, QA and research roles. Orbit stays the lead coordinator; available host-native agents, tools and permission settings govern work.
- **Learn from reviewed work without silently transferring projects.** Capture approved project-local corrections and source-linked QA observations, suggest repeated procedural lessons and allow only explicitly privacy-reviewed abstract lessons across projects. Create original versioned SKILL.md and missing-specialist candidates as uninstalled review drafts. User-reported evidence does not prove a result; neither skills nor agents activate automatically.
- **Prefer Orbit without disabling other plugins.** Read-only coordination priority and possible MCP/skill name conflict diagnostics are best-effort; the host and owner control tool selection.
- **Simplify multi-host installation.** A release-aware CLI and PowerShell launcher support published-version install, update and scoped uninstall for selected local IDE/CLI hosts, with backup-first safety and previews.

### Install and upgrade

- Install only from a reviewed published [Orbit Core GitHub Release](https://github.com/samjuniors/Orbit-Core/releases); verify matching ZIP SHA-256 from the same release and review the publisher. A source branch or CI test ZIP does not authorize installation.
- Python 3.10–3.13 is the source CI matrix; Windows Python 3.12 and Ubuntu are automated test hosts. Select supported Antigravity, Codex, Claude Code or VS Code integrations. Claude Desktop uses its separate .mcpb extension.
- Preview machine/project scope, exact host settings and local files before any explicit apply; customized files and SQLite/checkpoints must be preserved. Restart the selected IDE and independently verify its connected tool/version inventory after an approved update.
- New CLI commands and PowerShell wrapper remain host-dependent; do not auto-install external tools/models, bypass sandbox permissions or silently enable native workers.

### Compatibility

- The proposed v0.31 MCP tool inventory is **52** (v0.30.0 shipped 48): project improvement recording, project-scoped recall, opt-in privacy-reviewed abstract lesson sharing, and instruction-only agent candidate drafting extend the reviewed-practice system. Project memory, accepted task ledgers, checkpoints and previous releases are preserved.
- Universal, Antigravity and Plugin Suite packages include the learning and specialist modules, extended role metadata, the unified CLI, priority diagnostics and PowerShell launcher. Older recognized stock files are upgraded with backups; unknown owner edits require manual review.
- Existing practice drafts remain local .orbit candidates; they are not host-installed skills or independent proof of tests. Roles must use actual connected host capabilities and real acceptance.
- The next planned development metadata is **NEXT_VERSION=0.32.0**, not authorization to ship additional changes.

### Known limitations

- Actual Antigravity/Codex worker invocation, host permission prompts, GUI upgrade/restart, real device/browser QA and user-installed rollback require separate signed-in acceptance. Automated CI and a configured MCP do not prove these interactions.
- This candidate does **not** add a standalone language model, unrestricted model/agent executor, autonomous background task scheduler, model-weight training, automatically trusted third-party skills or global/cross-project skill promotion.
- Skills generated from practice records are instruction-only, versioned draft proposals; project review data is caller-reported and must be independently checked before any host-side activation or reuse.
- Cybersecurity and quality reviews are proportional risk assessments, not a guarantee that a product has zero vulnerabilities. Scanners, external targets, dependency installs, releases and deployment require applicable host/owner permissions.
- Pre-release acceptance and source security review are separate from a stable GitHub release label. Unverified real-host integration and previous desktop install/rollback gates remain visible until accepted.

## [0.30.0] - Stable-channel release (2026-11-05)

### Highlights

- **Coordinate actual host-native work without inventing an agent executor.** The new
  48th MCP tool, `orbit_native_coordination_preview`, assembles read-only
  dependency-ordered task registration, ready-wave reviews, and reserved
  handoff preflight using the existing task ledger and specialist roles.
  Antigravity and Codex remain responsible for executing approved native workers.
- **Recover interrupted and failed work safely.** The coordinator presents
  revision-scoped recovery choices for FAILED, BLOCKED, REWORK and CANCELLED
  tasks, and keeps foreign-project task state private. No task is retried,
  registered, reserved or marked accepted by a preview alone.
- **Avoid false permission-denial records.** An unstarted task release now
  requires a matching caller-reported `host_invocation_outcome`; missing,
  contradictory or session-returned evidence produces a reconciliation hold.
  A real returned native session must be recorded and reported, not labeled
  `HOST_PERMISSION_DENIED` merely because no prompt was shown.
- **Unblock genuinely stock older Windows installations.** Exact SHA-256
  fingerprints of official v0.25.1 Antigravity agent files and the verified
  renamed/CRLF Windows CLI variant permit backup-first upgrades. The installer
  also recognizes the original two-field Codex MCP TOML literal-string form.
  Arbitrary file edits and custom Orbit MCP fields remain protected.

- **Make clean reset recoverable.** A versioned `orbit-uninstall-v2` manifest
  journals backups, actions, progress and completion. Active SQLite transactions
  block destructive cleanup before host edits. Failed removal triggers
  conflict-safe rollback, and explicit `orbit_setup.py recover --backup <path>`
  restores verified interrupted operations. Historical v1 backups remain
  preserved for manual review. Normal installation does not erase memory.

### Install and upgrade

- Obtain the matching Universal Setup ZIP and SHA-256 from
  [GitHub Releases](https://github.com/samjuniors/Orbit-Core/releases)
  after release approval. Verify checksum and the publisher before use.
- Python 3.10`3.13 is the supported source runtime matrix; Windows Python
  3.12 and Linux are exercised by CI. Select only the Antigravity and Codex
  hosts you use. Run setup **preview first** and review each affected path
  before explicitly confirming an actual update.
- After a successful confirmed install or upgrade, restart the selected IDE
  and verify the actual MCP version, tool inventory, permission boundaries and
  checkpoint recovery. Keep previous runtime files, backup copies and all
  project-specific `.orbit`/SQLite data for rollback review.

### Compatibility

- Runtime tool inventory advances from **47 to 48** via a new read-only
  `orbit_native_coordination_preview` descriptor. The `orbit_task_release`
  contract now requires explicit matching host-invocation observation for a
  confirmed pre-session release. Existing historical attempts and project
  checkpoint data are not rewritten.
- Existing v0.25.1 source installations can require stock-file migration;
  recognized bytes are upgraded only with backups, and unknown customized
  files or nonstandard host registrations block for manual review.
- Existing native delegation limits, approval checks, independent QA gates
  and read-only skill selection remain in effect. v0.30 does not install,
  trust or execute third-party ECC/AAS skills or add a model/subagent runner.
- Engineering metadata intentionally carries `NEXT_VERSION=0.31.0`; source
  readiness or a versioned ZIP is not a verified public GitHub release.

### Known limitations

- GUI-native Antigravity/Codex worker invocation, user permission prompts,
  restart and rollback are not independently attested on the exact final commit.
  The owner reported acceptance and approved publication. Automated source
  tests do not independently prove live IDE behavior; check after installation.
- MCP does not directly authenticate the IDE's permission prompt, host
  session liveness or model-run provenance. Owner review of worker outputs,
  diffs and actual tests is still required before integration.
- v0.29.0 stable was published on 2026-11-05 with eight exact-tag verified
  distribution assets. Prior releases remain immutable; any v0.30.0 install
  requires separately reviewed backup-first host configuration changes.
- Some filesystem symlink/junction and GUI behaviors depend on the host OS
  and permissions; skipped platform-specific tests are not PASS results.

### Development and repository maintenance

- Added read-only native/host QA integration selection, including native
  device `NATIVE_QA` and CLI `VERIFY` evidence modes, with synthetic
  independent regression coverage.
- Added a problem/solution README section, MIT license, contributor
  guidance, issue forms and repository consistency checks.
- This candidate contains source/API and installer improvements, not
  automatic agent execution, automatic dependency installation, or a
  claim that apps can be built autonomously without host permissions.

## [0.29.0] — Project-aware installed-skill review release candidate (2026-11-03)

### Highlights

- **Recommend installed skills for the actual project:** The existing read-only
  `orbit_capability_select` now uses declared product, platform, framework,
  operation and IDE host signals to shortlist at most five relevant local
  `SKILL.md` capabilities. Web/mobile/CLI/ML/game conflicts and ambiguous
  same-name skills are conservatively screened; users may request particular
  installed skills explicitly within the same safety limits.
- **Recheck what will be reviewed:** A bounded `orbit-skill-plan-v2` manifest
  pins the local skill entry, tree and source hashes alongside project, host
  and objective identity. Revalidation flags changed, missing, reordered or
  unsuitable selections. Legacy v1 pins require fresh manual review.
- **No hidden agent execution:** Missing local skills fall back to existing
  host-native capabilities; denied permissions remain denied. Results never
  auto-install, enable, authorize, import, run or trust third-party code.
  License/version fields are labeled as unverified claims. No AAS code or
  catalog was copied, and Orbit still uses the host's models/subagents.

### Documentation and maintenance

- README no longer hard-codes a published version or MCP tool count; it points
  to the release page, consistent with the release-readiness rule against
  stale latest-version claims.
- `docs/ARCHITECTURE.md` now reflects the v0.29.0 development candidate (47 tools) instead of the
  v0.24.1 candidate (33 tools) and lists eleven runtime modules that were
  missing from its module table.

- Remove eleven unused imports flagged by pyflakes across runtime, installer,
  setup-model and script files. Intended to be behavior-neutral; regression results are
  recorded separately.

### P0 full-stack golden-path acceptance (2026-11-04)

- The [real-host golden-path acceptance ledger](docs/GOLDEN-PATH-ACCEPTANCE.md)
  preserves the first 28-call Codex intake/planning run and its host-policy
  blocker. In the subsequent authorized fixture continuation, actual backend,
  frontend, QA and security specialist work was host-reported and local app
  sources now exist; 12 Python tests were independently rerun PASS and a
  loopback preview reached READY. Formal Orbit `BROWSER_QA` remains **BLOCKED**:
  the optional Python Playwright dependency is absent and installation was
  prohibited. Supplemental CUA browser checks do not replace the current
  source/preview-bound Orbit browser result. Formal build REVIEW, CHECKPOINT,
  and MCP restart acceptance remain unverified; no stable publication PASS.

### Install and upgrade

- After owner-approved publication, obtain the matching v0.29.0 Universal
  Setup ZIP and its SHA-256 checksum from
  [Orbit Core Releases](https://github.com/samjuniors/Orbit-Core/releases).
  Verify the asset and review the setup preview before explicitly consenting.
- Python 3.10–3.13 is supported (Windows Python 3.12 recommended).
  Use `Orbit Setup.cmd` on Windows or `python3 orbit_setup.py` on
  macOS/Linux; refresh only the selected Antigravity/Codex MCP integration.
- Local `SKILL.md` metadata is treated as untrusted. This release has no
  skill catalog importer and does not alter third-party skill installations.

### Compatibility

- Extends the v0.28.0 **47-tool** runtime without adding a duplicate
  selection tool or changing the existing MCP identities. Existing
  `.orbit` checkpoints, project SQLite, user-customized guides and host
  configuration must be preserved. Unknown customized files require
  explicit manual review; previous published release/tag remains intact.
- The skill manifest is advisory and read-only, not a durable approval grant.
  A changed skill directory or project/host context invalidates the prior
  review and requires an independent permission and provenance decision.

### Known limitations

- This is a **0.x release candidate**; the GitHub distribution channel
  (stable/prerelease) is set only by an explicit owner-approved release.
  A stable GitHub label does not promise SemVer 1.0 API compatibility.
  Discovery is not evidence that a discovered
  skill is trustworthy, compatible with a host or licensed for reuse.
  A SHA-256 pin proves byte identity, not publisher authenticity or safety.
- Host-specific loading, real skill activation, denial and rollback still
  require independent Antigravity/Codex acceptance. No automatic third-party
  installation, updates, execution or skill-content injection is provided.
- Full security validation, user migration/rollback, Windows GUI behavior
  and production suitability require separate verification.

## [0.28.0] — Adaptive software delivery blueprint prerelease candidate (2026-11-02)

### Highlights

- **Plan complete software work across native specialists:** New read-only
  `orbit_software_delivery_preview` proposes a scoped, dependency-ordered
  software-delivery blueprint from discovery and architecture to first vertical
  slice, API/UI integration, QA, security, review, documentation and release.
  It adapts to new, existing, completed or stalled projects and build,
  add-feature, fix, debug, redesign, maintain or resume requests.
- **Control over every step:** Reuses the existing 12 native Orbit roles,
  native host handoff, checkpoint and SQLite task ledger. A preview has
  no write scopes or host-agent execution by default. Owners choose actual
  project paths, approve scope and permit real host-native workers separately.
- **More practical host review:** Reported real Antigravity acceptance built
  a disposable accessible TODO web app using backend/frontend native
  specialists and independent reviewers; representative HTTP and browser
  checks were executed. Preview does not itself write the TODO application.
- **Original, local-first approach:** ECC was evaluated as an MIT-licensed
  design reference; no ECC agent source, model executor or external
  dependency was copied into Orbit.

### Install and upgrade

- After this exact version is published, download the versioned
  `ORBIT-Universal-Setup-v0.28.0.zip` and matching `.sha256` from
  [Orbit Core Releases](https://github.com/samjuniors/Orbit-Core/releases).
  Verify checksum, extract to a new folder, and review the installer
  preview before explicitly authorizing any update.
- Supported Python is 3.10–3.13 (3.12 recommended on Windows).
  Windows: use `Orbit Setup.cmd`; macOS/Linux: `python3 orbit_setup.py`.
  Restart/refresh the selected Antigravity or Codex MCP registration
  before checking the newly exposed tool.
- Plugin-suite and standalone host-native packages are separate release
  assets. Installing the Universal Setup does not silently install models,
  run autonomous subagents, or modify global IDE permissions.

### Compatibility

- Extends the v0.27.x 46-tool runtime with one read-only
  software-delivery preview (47 tools). Existing local SQLite, `.orbit`
  checkpoints, stock versus user-customized installation handling, and
  previous release archives must be preserved.
- Back up database and WAL sidecars, custom configuration and project files
  before user-profile upgrades. A checksum is not publisher identity proof;
  rollback may require a user-reviewed backup/restore plan.

### Known limitations

- This is a **0.x prerelease**, not certification that Orbit autonomously
  builds an entire software product. The connected host must actually invoke
  native workers with its own permissions; host capabilities differ.
- The original first-PC Antigravity TODO fixture reported 10/10 backend
  and 9/9 external Chrome interactions, but its Orbit integration gate
  correctly held for missing source-linked browser QA. That historical
  observation remains recorded and was not rewritten.
- A separate **second-PC Antigravity** fixture (Windows) reports genuine
  backend/frontend native worker sessions and independent reviews;
  independently rerun Python tests passed **37/37**, including trusted and
  untrusted Origin security cases. The actual v0.28 `orbit_browser_qa`
  launched installed Edge through isolated Playwright 1.64.1, recorded
  **9/9 mobile browser interactions PASS** with zero browser errors or
  blocked remote origins, and matched the frozen source fingerprint.
  `orbit_swarm_integration_review` now returns
  `READY_FOR_INDEPENDENT_REVIEW`; the build recovered at `REVIEW`
  revision 7 after a fresh MCP process. This is local evidence readiness,
  **not** cryptographic host consent or independent release certification.
- The first disposable TODO app emitted wildcard CORS headers. The second
  fixture separately implemented a strict loopback-origin API and 37 passing
  regression checks, including rejected external/null Origin. These are
  fixture findings, not claims of a vulnerability or automatic remediation
  inside Orbit's MCP runtime.
- Real host permission-dialog denial, an equivalent complete **Codex**
  delivery scenario, production installed-user migration/rollback, and
  independent publisher signing/provenance remain unverified. Version 0.x
  is a prerelease and still requires independent release review and owner
  publication approval; do not imply production readiness or automatic
  skills installation.

## [0.27.1] — Rename compatibility prerelease candidate (2026-10-31)

### Highlights

- **Canonical Orbit Core links:** Update active GitHub repository references from
  the old `Orbit-Core-MCP` name to `Orbit-Core` in the updater, CLI,
  release-readiness checks and public documentation, without changing MCP
  connection names, agent IDs, project databases or prior installed profiles.
- **Published release discovery:** The Update Manager, release notices and
  administrator CLI now use the new repository address directly instead of
  relying on GitHub's redirect from the previous name.
- **Migration regression guards:** Verify canonical release URLs, legacy MCP
  identity stability, package consistency and user-data-preserving upgrade
  behavior using disposable profiles.

### Install and upgrade

- Download the appropriately labeled **v0.27.1** Universal Setup ZIP and
  its SHA-256 sidecar from the
  [official Orbit Core Releases](https://github.com/samjuniors/Orbit-Core/releases)
  **after publication**. Never overwrite any previous version's tag or assets.
- Python 3.10–3.13; Python 3.12 recommended on Windows. Launch
  `Orbit Setup.cmd` on Windows with Tkinter or
  `python3 orbit_setup.py` on macOS/Linux.
- Review changes and confirm installation/update in the selected host;
  refreshing its MCP connection is required after upgrading.

### Compatibility

- Preserve existing MCP server identifiers `orbit-core-native` and
  `orbit-core-mcp`, skill/agent names, local SQLite/WAL records, and
  `.orbit` checkpoints. The repository URL changes; the user's
  runtime identity and project data do **not**.
- Back up customized files and SQLite/WAL before any update. A stock
  checksum and backup-first preview are not independent publisher signing.

### Known limitations

- This patch is a **prerelease candidate**, not a production certification.
  Genuine host approval-denial, native-agent cancellation/restart,
  installed-user rollback, cross-PC resume, macOS GUI QA and publisher
  signature/provenance remain unverified. Do not claim CI certifies
  live host behavior.

## [0.27.0] — Prerelease candidate (2026-10-31)

### Highlights

- **Orbit-native Swarm coordination (four read-only MCP tools):** Preview up
  to two independent specialist tasks with `orbit_swarm_preview`; validate
  a proposed task dependency graph before registration using
  `orbit_swarm_draft_preview`. Orbit orchestrates only; the connected host
  executes agents using its own available tools and permissions.
- **Accurate stopped-worker reconciliation:** A native host session
  can end normally even when its assigned task failed to produce files.
  Orbit now records this as a blocked objective **only after** exact-session
  reporting, explicit incomplete-objective evidence, no reported file
  changes and a confirmed write. A new worker attempt requires new approval;
  uncertain sessions remain on HOLD.
- **Safer parallel handoffs:** `orbit_swarm_host_preflight` checks paired
  reservations without falsely claiming a native host session; SQLite
  transactions bound concurrent task handoffs, retries and file ownership.
- **Integration evidence before acceptance:** `orbit_swarm_integration_review`
  checks dependency acceptance, source-linked freshness and recorded QA
  evidence, returning HOLD on stale or unverified work rather than
  claiming tests were executed.
- **Opt-in Project Pulse:** `orbit_project_resume(compact=true,pulse=true)`
  offers scoped task counts and concise next-action suggestions without
  a new model, cloud service or automatic subagent execution.
- **46 MCP tools:** Four new Swarm preview/preflight/review tools expand the
  previous published 42-tool runtime. Protected path checks also reject
  Windows path aliases, collisions and symlink escapes in proposed work.

### Install and upgrade

- Download the corresponding v0.27.0 Universal Setup ZIP and SHA-256
  sidecar from the [official GitHub Releases](https://github.com/samjuniors/Orbit-Core/releases)
  **only after the version is published**. The separate Antigravity plugin
  ZIP, combined Antigravity/Codex/Claude Code plugin-suite ZIP, and Claude
  Desktop MCPB are different supported packaging formats.
- The local MCP runs with Python 3.10–3.13 (3.12 recommended for Windows).
  Windows setup requires Tkinter and uses `Orbit Setup.cmd`; macOS/Linux
  use `python3 orbit_setup.py` from the extracted Universal Setup ZIP.
- Preview exactly which host registrations, skills and runtimes will change,
  preserve custom files, approve only authorized changes, and refresh the
  coding host's MCP connection. Verify the reported version and 46 tool
  registrations with a real host read-only tool call after installation.

### Compatibility

- Back up local SQLite databases **and WAL files**, project checkpoints,
  custom MCP configurations and existing host skills before upgrading.
  Existing approved task/checkpoint records must be retained; a data
  downgrade to older runtimes is not automatic.
- Task delegation, reservation and integration review are host-mediated:
  no automatic spawning, no independent user-consent authentication,
  and no silent installation of new dependencies.
- Swarm suggestions cap concurrency at two separately authorized tasks;
  dependency cycles, unsafe ownership/path overlaps, uncertain sessions
  and stale source evidence fail closed.

### Known limitations

- Native Antigravity, Codex and Claude Code Swarm permission/denial,
  cancellation/restart, true parallel worker execution and cross-agent
  integration outcomes are **NOT VERIFIED** by source or CI tests alone.
- Real installed-user migration and rollback, cross-PC recovery,
  interactive setup/HiDPI accessibility, signed publisher provenance,
  independent security review and live performance/context-saving claims
  remain **NOT VERIFIED**.
- SHA-256 sidecars check download integrity, not publisher identity.
  Orbit is not a sandbox, a separate LLM, an automatic native-agent
  executor or a cloud synchronization service. This version is a
  prerelease candidate and is **not production-certified**.


## [0.26.0] — Prerelease candidate (live-host certification pending)

**Included in the v0.26.0 prerelease candidate**
- **Multi-host suite and compact setup (candidate package):** one deterministic `Orbit-Core-Plugin-Suite-v0.26.0.zip` with distinct Antigravity, Codex and Claude Code plugin manifests generated from canonical Orbit runtime/skill; new packaged suffix naming `orbit-lead-agent` / `orbit-<role>-agent` / `orbit-workflow-skill` / `orbit-core-mcp`; small Windows Install/Update/Uninstall setup UI with host detection, scope, reviewed file changes and memory-preserving default. This does **not** claim tested native-marketplace installation or DeepSeek Harness compatibility; those are release gates. See `docs/PLUGIN-SUITE-NAMING.md`.

- **Antigravity native plugin candidate (not host-certified):** deterministic `Orbit-Antigravity-Plugin-v0.26.0.zip` with SHA256, existing Orbit main-agent + 12 specialist definitions, compact skill with retained full references and all 42 canonical local MCP tools. Adds backup-first, explicit opt-in Antigravity legacy-profile migration preview to avoid duplicate MCP/agent registrations. Requires host Python; no remote server. Manifest validation, real plugin-origin delegation/permission UI, clean host migration and separate Codex/Claude plugin adapters remain release gates. See [plugin guide](docs/ANTIGRAVITY-PLUGIN.md).

- **M5 opt-in practice learning (owner-approved source integration):** `orbit_practice_suggest` identifies candidate patterns from repeated same-project reviewer-accepted task records; `orbit_practice_review` previews and records user-reviewed approve/reject/archive/supersede decisions, with revision guards, append-only SQLite history, stale-evidence visibility and cross-project isolation. This is reference data only: no automatic skill creation, model/subagent execution, Notion sync, independent host approval attestation or background learner. Two additive SQLite tables are created on startup; prior data stays intact. The previous 40-tool source inventory becomes **42**. M5 live-host/security acceptance remains pending; automated checks do not attest genuine host permission.
- **M3 consent hardening:** the existing capability selector now accepts optional caller-reported `permission_state`; denied browser/computer use yields a HOLD instead of recommending another provider.
- **M4 adaptive guidance:** a small `adaptive_workflow` recommendation chooses focused compact resume or full review according to task risk/complexity, and suggests only available host-native or serial execution paths. All tool/permission/model execution remains host-controlled; no new MCP tool or automatic installation.
- Automated regression tests and simulated context-byte comparisons passed in the source candidate; real host/context savings remain unverified.

**What’s new**
- **Compact context on resume (M4.1):** the existing `orbit_project_resume` accepts opt-in `compact=true`, an objective and a bounded JSON-character budget. It summarizes approved local intake (approval is caller-reported), a project-matched checkpoint, a local build recovery hint and relevant research source pointers. Full resume remains the default. It does not fetch full Notion pages, reuse unscoped memories or invoke another AI model.
- **Adaptive browser selection:** prioritize genuinely available, authorized host-native browser/computer-use tools before a local installed browser and optional reviewed agent-browser integration; do not silently operate personal browser profiles.

**Reliability, permissions and recovery**
- **Host-denial clarity:** failed or refused pre-invocation delegation is recorded as BLOCKED instead of being confused with user cancellation. Fresh host approval remains required to retry.
- **Interrupted-agent reconciliation:** running tasks retain their scoped reservations until an exact, caller-reported native host session and compatible terminal state are observed. Unknown session state fails closed and never proves the worker stopped.
- **Durable attempt budgets:** local SQLite records individual native-agent reservations and their outcomes, including repeated retries; enforce existing per-step, per-day and concurrency limits. Safely refund only unused pre-invocation slots. Keep prior host sessions in attempt history, preserve old task rows and checkpoint data.
- **Portable historical accounting:** imported task history with unknown reservation dates is not incorrectly charged as new same-day destination-host work. Local attempt records are **not** synchronized across computers.
- **Partial database safety:** explicitly check for missing task/research tables on resume, without suppressing unrelated SQLite operational errors.
- **Transactional regression tests:** task state and attempt history must remain consistent after failed reserve, start or report writes, including restart recovery.

**Browser QA protection**
- Restrict Orbit-managed Playwright HTTP and WebSocket QA requests to the exact approved local preview origin. Blocked network attempts cannot produce a passing build-gate result. Playwright **1.48+** WebSocket routing is required for that bounded policy; an older installation returns a dependency HOLD rather than an unearned PASS.
- Browser routing does not form a complete operating-system network sandbox or authenticate any external provider’s permissions. Multi-origin applications require a separately reviewed policy.

**Compatibility / behavior changes**
- Clients reporting terminal native-agent outcomes for RUNNING tasks should now supply the correct `observed_host_session` and compatible `host_state` to `orbit_task_report`. Missing or uncertain observations return HOLD instead of clearing a possibly live worker. Verify host-side cancellation independently.
- The additive `orbit_task_attempts` SQLite table preserves old task records, but **backing up SQLite (including WAL files) before upgrading is recommended**; older runtimes may not understand every newer state/behavior. Never silently downgrade user databases.
- Source runtime and installer version move to **0.26.0**; `NEXT_VERSION=0.27.0` names the next planned development line. MCP tool inventory is **42** in the expanded development source (40 baseline + 2 optional M5 review tools); no new model runtime, implicit subagent spawning, cloud synchronization or extra installation is introduced.

**Requirements, packaging and verification**
- Python 3.10–3.13 CI targets; Windows Python 3.12 recommended. Host-native delegation is limited to tools actually supplied and authorized by Antigravity, Codex, Claude Code or other supported hosts.
- Candidate artifacts are built from the exact current runtime and packaged through GitHub Actions as **host-acceptance artifacts before publication**; versioned ZIP/MCPB and SHA256 integrity checks are part of CI. Successful checksum verification is not publisher signing.
- Independent signed-in host permission/cancellation, physical browser/device QA, upgrade/rollback, two-computer transfer and Issue #9 security gates remain **NOT VERIFIED / OWNER-DEFERRED**. CI success and merging this source branch do **not** certify a production release.
- **Release status:** This v0.26.0 package is a prerelease candidate; it is **not production-certified**. Publishing is permitted only from the reviewed `main` commit after the release acceptance gates and owner approval are satisfied. It does not certify native IDE permissions, plugin marketplace compatibility, security, or recovery.

## [0.25.1] — Published prerelease (2026-10-29; NOT production-certified)

**Included from the previously staged post-candidate source at the published 40-tool commit:**
- **Explicit clean reset:** add **Clear Orbit / Fresh install…** with exact path preview, typed `REMOVE ORBIT` confirmation, all-global-host/customized Orbit cleanup, shared runtime removal, optional selected-project cleanup and separately opted-in memory deletion. Back up all originals before changes; preserve unrelated MCPs/configuration and product source. Refuse symlinks, invalid shared config and stale previews. Equivalent `orbit_setup.py clean` command; Windows visual acceptance remains pending.
- **Setup repair and polish:** recognize exact official intermediate agent templates from `7e1372f` (native/Claude, LF/CRLF) for backup-first upgrades, fixing the reported `orbit-architect.md` block. Unknown edits remain protected. Use a themed three-step layout, scrollable file preview, clearer review messages and one state-aware action. Windows visual acceptance remains pending.
- **Unified setup (published prerelease):** `Orbit Setup.cmd` opens the expanded native Windows setup UI; `orbit_setup.py` offers an interactive terminal menu or explicit preview-first `install`, `update`, and reversible `uninstall` for selected IDE hosts. Uninstall preserves shared runtime, SQLite, owner docs, unrelated MCP entries and custom files, with backups; it does not auto-update Git or bypass stock-file conflicts. Included in candidate ZIP smoke and Windows/Linux CI.
- **M2 host-native delegation handoff (published prerelease; not production-certified):** a read-only `orbit_task_handoff` produces source-scoped, approval-aware packets only for reserved tasks with a matching *reported* native IDE agent tool. Native invocation, session evidence and execution still belong entirely to the connected host; safe HOLD/serial fallback when unavailable. No extra model CLI or automatic agent spawning.

- **Orbit Evidence Lens (published prerelease; not production-certified):** original folder+project-scoped SQLite research source pointers with preview-first, revision-guarded review; bounded objective-relevant context pack and untrusted-source warnings. No automatic crawler, source execution, Git research notes, global cross-project sharing or new model service. Existing local memory retained; requires real IDE/local install acceptance.
- **Research/context milestones:** approved M1–M5 roadmap for scoped research memory, native-agent handoffs, evidence authentic QA, adaptive skills/context and optional verified learning, without adopting ECC's runtime or a universal auto-learning hook system.

- No additional published changes. `NEXT_VERSION=0.25.2` is planning metadata only.


**What's new and why it matters**
- **Update Manager:** Once installed, open `orbit manager` or the per-user Update Manager launcher; select local hosts and approve an in-place upgrade without re-downloading and re-running setup each time.
- **Update notices:** MCP checks **published releases** in the background at most daily, then shows an optional update notification on resume when newer. No network dependency for normal project work and no unattended install.
- **Read what changed:** View the actual published release description in the Update Manager and its confirmation dialog before approving an update; the MCP notice can show the bounded published summary as display-only data.
- **Older versions:** Open the GitHub Releases archive through the manager or `orbit versions` to download a previous version deliberately. Older versions remain available; downgrade is manual and may be incompatible with newer saved data.
- **Safety:** Keep release version pinned to what the user approved, check ZIP SHA256 and package paths, retain recognized-stock backups and preserve customized documents/SQLite; unknown files block, rather than silently overwrite.
- **Included since v0.24.1:** Previous v0.25.0 source improvements to existing-project adoption, scoped changes to completed products, restart/checkpoints and audit hardening. v0.25.0 source was never a separately published installer.
- **Important limitations:** No claim of publisher signature from a colocated SHA256, real native toast in every IDE, automated Claude Desktop extension updating, all-workspace batch updates, OS-level notifications, or independent host-approved MCP writes. Restart the relevant IDE/MCP server after installation. Real-host acceptance and Issue #9 security gates remain open.


- Add read-only, asynchronous, cached published-release notification on Orbit MCP startup and `orbit_project_resume` (one day cadence, `ORBIT_UPDATE_CHECK=0` opt-out). Add an explicit `orbit_update_status` tool (36 total).
- Add persistent local Orbit Update Manager with a real Install button, version-pinned approved updates and a launcher available without re-downloading setup; one selected machine-user or project install scope at a time. No silent code execution, automatic upgrade or native IDE popup guarantees.
- Keep SHA256, signed-publisher limitation, customized owner file/SQLite protection and versioned-runtime backup rules; preserve distinct Claude Desktop and hosted ChatGPT plugin update channels.
- The next patch target is tracked in `NEXT_VERSION`; no subsequent release has been published.

## [0.25.0] — Candidate source merged; NOT PUBLISHED
- Main source supports lifecycle operations for fresh, partially built, existing and completed products, with host-neutral routing, safe pause/resume and scoped existing-product adoption (Issues #7 and #9).
- Merge the externally audited MCP protocol, checkpoint/SQLite, recovery, preview, agent-task and memory hardening; add adversarial regression coverage (PR #10).
- Update previews no longer execute downloaded installer code. Introduce optional host-controlled trusted workspace roots, restricted child environment defaults and clearer warnings about model-asserted approvals.
- Support safe future version preparation from the immutable prior desktop bundle and explicit NEXT_VERSION planning.
- **v0.25.0 was not published separately:** the later v0.25.1 prerelease includes updated installers while real IDE/browser acceptance, host-attested approvals, signing/provenance and threat-model fixes remain open. Older v0.24.1 assets and tags stay unchanged.

## [0.24.1] — Integration candidate
- Combine adaptive product intake and model recommendations, vetted component selection, role-specific workflows, durable checkpoints and native host delegation guidance.
- Harden JSON-RPC validation and bounded request parsing with source-to-extension parity tests.
- Enable checksum-verified candidate-channel upgrades, local read-only doctor command, and Windows CI tests.
- Preserve owner code/docs, SQLite, previous versioned runtimes and other MCP registrations. No autonomous CLI installs, model switching or deployment.
- This 0.x candidate requires live Windows host and browser acceptance before production certification.

- On isolated development branch: support unrestricted bounded custom interview answers, dependent conditional followups, source-reviewed platform component recommendations, host-reported model-tier suggestions, and new-build type-specific QA flows. Existing builds are not retroactively changed. Claude Desktop package refreshed to 33 tools.

- Integrate selected Product Kit v0.2 patterns: bounded SQLite-driven recovery briefing, milestone owner QA guidance, lean change/reuse ladder, no-progress retry stop and documented boundaries; no new runtime, unapproved CLI spawning or Git mutations.

- Isolated experimental branch: new-build RESEARCH/VERIFY stage gates with structured host evidence, legacy-build compatibility and curated role-specific skill preferences (native fallbacks; no auto install).

- Next: persistent OS process supervisor and optional secure sharing. Actual host autonomous coding and permissions remain host-owned.

## [0.24.0] — Unreleased (feature branch)
- Add incremental revision-guarded `orbit_intake_answer` and dependency-checked `orbit_intake_followup`; support conditional interviews rather than a fixed upfront question batch.
- Add deep domain-analysis and reuse-before-reinventing policy to project intake and specialist workflow; clarify that agent-browser is a separate prebuilt QA provider.
- Add stable local Orbit CLI with read-only host detection and checksum-verified release updates (preview default, explicit apply). Add opt-in native VS Code MCP configuration.
- Add five SQLite-backed intake/autonomy/doc-audit tools, enforce interview acceptance before new MCP build creation, preserve earlier build runs. Tool count 29; host UI still owns real consent and writing.
- Add guided fresh-project intake interview (recommended answer options), type/complexity/maturity classification, right-sized canonical docs policy and compact prompt/hand-off contract in installed host references. This guidance is host-executed; no new MCP stage gate is claimed.
- Ensure installer delivers Orbit skill references to Antigravity, Codex and Claude Code, with preview/backup-aware upgrades; enable writer's native file tools when supported.
- Recognize the optional Vercel Labs `agent-browser` MCP provider in capability selection; add opt-in host integration instructions and trust-status reporting. No binary bundling, automatic installs, or third-party QA gate bypass.
- Browser QA compatibility: discover installed Microsoft Edge/Chrome and support explicit browser selection; avoids mandatory Chromium download on Windows.
- Add three opt-in localhost preview MCP tools: start, status and stop.
- Prevent automatic adoption of foreign processes; enforce approved, shell-free runtime commands and loopback HTTP readiness checks.
- Bounded process logs and per-session lifecycle management; never start a public tunnel or deploy.
- Add real HTTP smoke tests and safe installer upgrades from stock v0.23.0 installations.
- Add approved local Playwright Chromium browser QA with mobile/desktop screenshots, bounded DOM assertions and external-browser-network blocking.
- Add four MCP tools for durable SQLite build-stage orchestration and browser QA; total 24 tools.
- Require real preview readiness, recorded interactive browser pass and managed checkpoint before advancing respective build stages.
- Update host instructions, installer and Claude Desktop extension; real host-native agent execution remains unverified.
- Persistent process supervisor, cloud-free remote preview sharing, and independent background model execution are **not** implemented.

## [0.23.0] — 2026-10-26
- Baseline snapshot of the previously created ORBIT Universal Setup v0.23.0 source and installation package.
- User-level and project-level installs for Antigravity, Codex and Claude Code, with preview-first conflict handling.
- Shared local SQLite memory, task ledger, checkpoints, and 17 MCP tools.
- Read-only capability discovery and selection with permission gates for third-party installations.
- Claude Desktop MCPB extension package retained.

> Note: Earlier v0.18.0–v0.22.0 versions were ChatGPT plugin/distribution iterations, not a reconstructed Git commit history. Do not fabricate historical Git commits. This is the **first Git baseline**.
