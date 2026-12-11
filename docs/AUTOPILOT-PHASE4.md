# Autopilot Phase 4: multi-provider software factory (PLAN)

**Status:** Phases A, B and C are in v0.34.1 (see §7). Phases D and E are implemented on `main` after v0.34.1 and are not released yet (see "Phases D and E" at the end).
**Builds on:** [Phase 1 charter](AUTOPILOT-PHASE1.md), [Phase 2 runner](AUTOPILOT-PHASE2.md), [Phase 3 mission supervisor](AUTOPILOT-PHASE3.md).

## 1. Is start-to-ship autonomy worth building?

**Objective:** you approve a goal once. Orbit plans the work, builds it, tests it, reviews it and delivers a feature branch or PR that is ready to merge. You don't approve each step along the way.

**Where things stand (verified 2026-12-07 on `main` @ `1fa137b`):**
- The Phase 3 supervisor can already run the tasks in an approved charter one after another. Each task runs in a throwaway Git clone, through the `MissionExecutionAdapter` contract in `scripts/orbit_autopilot_mission.py`.
- **Codex is the only adapter.** There is no Claude Code adapter and no Antigravity adapter.
- **Three steps still need a person for every task:**
  1. writing the charter,
  2. reviewing each diff (`REVIEW_REQUIRED`),
  3. committing the reviewed diff to the source branch.
- **Inside Claude Code, the plugin itself runs nothing.** Its 59 MCP tools only plan and record.

**Recommendation:** build it, but put the autonomy *inside the feature branch* and stop at an open PR:
- The machine checks (tests, scope check, a review by a different model) replace the per-task human review.
- People still decide on merge, release, deploy, new dependencies, credentials and spending (`FOUNDER_ONLY` in `orbit_autopilot.py`).

**Strongest objection:** with today's models, reliability is the real limit, not plumbing:
- Unattended runs on real projects drift in scope, ship tests that pass without checking anything, and give up on complex tasks.
- A model reviewing a model's work catches less than a person does.
- So a "start to ship" claim could become a PR queue nobody trusts. That's worse than plain interactive Claude Code.

**Verdict:** worth it for **greenfield and well-tested projects, using small tasks with a clear verification command.** Not worth it as a general claim that Orbit can "handle any project". The plan would change if Phase B acceptance (section 5) shows fewer than about 70% of tasks accepted without human rework on a fixed set of benchmark projects. In that case, stop at Phase B and sell the product as a co-pilot.

## 2. Permissions: what can run without asking

These rules are from the official Claude Code docs (code.claude.com/docs/en/permissions, /sub-agents and /plugins-reference). They were read on 2026-12-07 and not tested in a live session.

| Mechanism | Can a plugin ship it? | Effect |
|---|---|---|
| `permissions.allow: ["mcp__plugin_orbit-core_orbit-core-mcp__*"]` | No, the user adds it to their settings | Orbit MCP tools stop prompting |
| MCP `readOnlyHint` annotation | Yes (already set) | Not documented to auto-approve |
| Agent `permissionMode` frontmatter | **Ignored for plugin agents** | none |
| `claude -p --permission-mode acceptEdits --allowedTools ...` | Yes, as an adapter launch flag | File edits and the listed commands run without prompts in a headless worker |
| `--permission-mode bypassPermissions` | Adapter flag | No prompts at all; use only inside a container or VM sandbox |

**Conclusion:**
- Interactive Claude Code sessions will always prompt until the user allows things.
- Real autonomy comes from a **headless worker process** that the supervisor starts with a fixed, minimal tool allowlist, inside an isolated clone. That is the same pattern the Codex adapter already uses (`--ask-for-approval never --sandbox workspace-write`).

## 3. Architecture

Phase 4 reuses Phase 3 and does not add a parallel system:

```
Goal --> [Planner] --> draft charter --> ONE human approval --> Phase 3 supervisor
                                                                  |
        for each DAG-ready task:                                  v
        adapter.execute_task()  (claude | codex | antigravity, per role)
              -> isolated clone -> diff
        verify:  orbit-run test command + scope check + secret scan
        review:  different-provider reviewer adapter (read-only)
              ACCEPT  -> auto-commit to the approved feature branch
              REWORK  -> bounded retry (charter attempt limit) -> else HOLD for a human
        end of mission -> push feature branch, open draft PR -> human merge/release
```

## 4. Work items

### Phase A: Fix what ships today (small, no new capability)
1. Agent tool lists: give `orbit-software-engineer-agent` `Edit, Write, Bash`, and add `Write` to the backend, frontend, data, devops, QA and integrator agents. Files: `plugins/claude-code/orbit-core/agents/*.md` and their `source/` mirrors. Test: a parity test that checks every implementer role has `Edit` and `Write`.
2. Python launch: make `.mcp.json` work where only `python3` exists (try `python3`, then `python`, or add a small launcher script). Test: a smoke test with `python` missing from PATH.
3. Directory metadata: add `.claude-plugin/icon.png`, plus `privacyPolicyUrl`, `supportUrl`, `documentationUrl` and `network.hosts` (`api.github.com`, for the optional update check) in `plugin.json`. Done when `claude plugin validate --strict` shows 0 warnings.
4. README section "Reduce prompts" that documents the allow rule from section 2.
5. Measure how much context the 59 tools cost in tokens, and publish a plan to merge or remove tools. Removals are a separate, reviewed change.

### Phase B: Claude Code execution adapter
1. Add `ClaudeCodeCLIAdapter` (`adapter_id="claude-cli-isolated-clone"`, `provider_id="anthropic"`) next to `CodexCLIAdapter`.
   - It reuses the runner's clone, lease, stop and fencing logic.
   - It runs `claude -p <task prompt> --output-format stream-json --permission-mode acceptEdits --allowedTools <charter-derived list> --max-budget-usd <charter budget> --strict-mcp-config` with `cwd` set to the clone.
   - Do not use `bypassPermissions` unless it runs inside a container.
2. Generalise the runner's completion parser (`_completed` in `orbit_autopilot_runner.py`) to read each provider's event stream. Denials, errors and missing final results HOLD, as they do now.
3. Add the charter fields `provider` (per task or per role), `max_budget_usd` and `allowed_commands`. All of them are covered by the charter fingerprint.
4. Tests: synthetic fake-CLI tests that mirror the existing Codex tests (denial, false completion, out-of-scope edits, timeout, stop race), with no real model calls. Real signed-in acceptance on a disposable project is a separate gate.

### Phase C: Remove the per-task human steps
1. **Orbit runs the verification itself:** the charter names a test command, and the supervisor runs it in the clone after the worker exits. Its exit code is the result; what the model reports doesn't count.
2. **Reviewer adapter:** a read-only invocation from a *different* provider gets the diff, the task spec and the test output, and returns ACCEPT or REWORK with reasons. It records into the existing `orbit_task_review` ledger with `reviewer_kind=model`. Model acceptance is allowed only when the charter's autonomy level is `trusted` (`orbit_autonomy_review`).
3. **Auto-commit:** after ACCEPT, commit the exact reviewed diff to the charter's feature branch. Never to `main` or the default branch. The source-handoff reconciliation from Phase 3 still applies.
4. **Bounded rework:** retry with the reviewer's feedback, up to the charter's attempt limit, then HOLD for a person.

### Phase D: Planner and the factory entry point
1. A planner role turns intake answers (`orbit_intake_*`) into a draft charter covering task DAG, roles, write paths, test command, provider and budget. The draft is previewed only; one human approval activates it.
2. Add a `/orbit-core:autopilot` skill that shows the drafted charter and the exact local command to run.
   - The MCP server still does **not** start background processes. Letting it do so is a separate security decision.
3. At mission end: push the feature branch and open a **draft** PR. These need permission recorded in the charter; merging, releasing and deploying stay human.

### Phase E: Antigravity adapter
- `agy -p` headless runs were used in v0.34.0 host acceptance (`docs/NEXT-VERSION.md`), so a headless mode exists.
- The adapter passes `--sandbox`, a session-only `--settings '{"toolPermission":"request-review"}'` and `--project default-cli-project`, and fails closed when Linux user-namespace capability cannot be established, macOS `sandbox-exec` is missing, or Windows is older than 24H2 / lacks the August 2026 UBR baseline (9106 on 24H2/25H2 builds). It also rejects unsafe inherited `toolPermission` / allow rules in `~/.gemini/antigravity-cli/settings.json`, global permission grants in `~/.gemini/config/config.json`, any permission grants or unsafe settings stored on that CLI project, and, in any of the three files, an outside-workspace access policy other than `AGENT_SETTING_POLICY_REQUEST_REVIEW` (unknown values fail closed) (`~/.gemini/config/projects/default-cli-project.json`). The result parser requires `status: SUCCESS` and no denied actions (absent or `[]`), matching the envelope seen live on agy 1.5.25 (2026-12-11). A disposable sandboxed Orbit mission remains mandatory.

## 5. Acceptance gates
- Phases A–D each pass the full unit suite, `check_version.py --strict-bundle` and exact-head Linux/Windows CI.
- The benchmark is 5 disposable projects: greenfield CLI, greenfield web app, an existing tested repo, an existing untested repo, and a repo with a failing build. Record for each:
  - tasks accepted without human rework,
  - out-of-scope attempts blocked,
  - cost per accepted task,
  - human minutes per mission.
- Gates the factory never decides itself: merge, release, deploy, installing dependencies, credentials and spending above the charter budget.

## 6. Not in scope
- Merging to `main`, releases or deploys without a person.
- Running while the PC is off. That would need a cloud runner, which is a separate decision.
- Running Claude via the Agent SDK in-process instead of the CLI. Reconsider only if the CLI event stream turns out to be insufficient.

## 7. Recommended approach: one supervisor, hosts as team members

Evidence from v0.34.0 acceptance (`docs/NEXT-VERSION.md`): with Orbit installed, 0 of 6 headless Claude Code runs registered a multi-step feature in Orbit on their own. In Antigravity, multi-step runs were blocked by command denials. So hoping each chat host will drive Orbit's MCP by itself does not work. Prompts and model habits get in the way. Better:

1. **Orbit's supervisor is the orchestrator; hosts are workers.** Each host joins through its headless CLI: `claude -p` (done), `codex exec` (done), `agy -p` (Phase E). No host needs to understand Orbit's workflow. It gets one scoped task and writes code in a clean clone.
2. **The team is a mapping from role to provider, set in the charter.** For example: implementer = Claude, reviewer = Codex, docs = the cheapest model. Because the reviewer comes from a different vendor, it doesn't share the implementer's blind spots.
3. **Orbit owns verification, not the models.** The charter names the test command and Orbit runs it. That's why the v0.34.1 Claude worker is edit-only: the worker can't fake a test result, and Orbit doesn't have to trust one.
4. **Workers share Git and the ledger, not a chat.** Workers exchange work through the task ledger (`orbit_agent_tasks`, review records) and reviewed diffs on one feature branch. There is no agent-to-agent messaging to break or to inject prompts through.
5. **Interactive hosts are the control tower.** In Claude Code, Codex or Antigravity, you use the MCP and `/orbit-core:orbit` to see status, read a diff, approve the charter, or step in when something HOLDs. Approval happens once per mission, not once per tool call.

### Shipped in v0.34.1
- Phase A: implementer agents can edit, write and run commands; the plugin has an icon, listing links and `network.hosts`; the README documents the allow rule. The `python3` launch fix was skipped: one launch command can't suit every OS (Windows has no `python3`; stock macOS has no `python`), so `ORBIT_PYTHON` stays.
- Phase B: `--provider claude` for `scripts/orbit_autopilot_local.py`. It uses `ClaudeCodeCLIAdapter` and the runner's `PROVIDERS` table. One live run was verified.
- Phase C: `--test-command` (plus optional `--reviewer`, `--test-timeout`) in `scripts/orbit_autopilot_local.py`, implemented in `scripts/orbit_autopilot_review.py` and wired into the supervisor loop.
  - The configuration digest is part of the `MISSION_STARTED` approval, and resume enforces it.
  - Verified live end to end on a disposable project (Claude worker and reviewer). The Codex reviewer is unit-tested only.
  - Deviation from §4 Phase C.2: there is no separate `trusted` autonomy-level gate. Choosing `--test-command` at the interactive mission approval is the consent.

### Phases D and E (after v0.34.1, unreleased)
- Phase D: `scripts/orbit_autopilot_local.py autopilot --goal "<goal>" --test-command "<tests>" [--draft-pr]`, implemented in `scripts/orbit_autopilot_planner.py`.
  - A read-only planner model (`--planner claude|codex`, default the worker provider) proposes only the task list: keys, roles, goals, writable paths and dependencies. The human supplies the goal (the charter objective), the branch (the current checkout) and the test command.
  - Orbit validates the list with the task and charter rules (task keys are prefixed with the mission id; dependencies must form a DAG inside the plan), dry-runs every registration, and registers nothing until the operator types `RUN AUTOPILOT <mission>`.
  - That one approval registers the tasks, activates the charter and runs the Phase C mission. With `--draft-pr`, a completed mission pushes the branch (never force) and opens a draft PR with `gh`; `publish` does the same later for a mission that was resumed. Merge, release and deploy stay human.
  - `/orbit-core:autopilot` (user-invoked skill) checks the branch and test command and prints the exact command; it does not run it. The supervisor is still development code in a source checkout, not installed by the plugin.
  - Deviation from §4 Phase D.1: the planner reads the repository directly; it does not use `orbit_intake_*` answers. Deviation from D.3: push and draft PR consent is the `--draft-pr` flag shown at the approval, not a charter field.
  - Verified live once (Linux, Claude Code 2.1.339): Claude planned 2 dependent tasks, implemented and reviewed them, and Orbit's pytest run passed; both commits landed on the feature branch and were pushed to a local bare origin. The `gh pr create` step itself was not exercised against GitHub (the origin was not a GitHub remote, so it reported `PUSHED_DRAFT_PR_NOT_OPENED`).
- Phase E: `--provider antigravity` (`scripts/orbit_autopilot_antigravity.py`) runs `agy -p <task> --output-format json --mode accept-edits --sandbox` in the isolated clone. Before launch it refuses (BLOCKED, no worker started) when the host cannot provide Antigravity's terminal sandbox (Windows older than 11 24H2, macOS without `sandbox-exec`, Linux with unprivileged user namespaces disabled) or when `~/.gemini/antigravity-cli/settings.json` sets `toolPermission` to anything other than `request-review`, `proceed-in-sandbox` or `strict`, or holds `permissions.allow` rules. Orbit only reads that file (#219). A task counts as done only if the JSON result has `status: "SUCCESS"` and an explicit empty `denied_actions` list; anything else HOLDs.
  - NOT VERIFIED LIVE: `agy` was not available and Antigravity's documentation site was unreachable from the build session. The flags come from agy CLI references; the envelope fields come from Orbit's earlier host-acceptance notes. Run one signed-in mission on a disposable repo before relying on it.
  - It lives in `scripts/` and registers itself with the runner, so the shipped runtime and the v0.34.1 bundles are unchanged.
