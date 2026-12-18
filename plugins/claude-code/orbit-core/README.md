# Orbit Core for Claude Code

Orbit Core adds a local MCP server, specialist-agent definitions and the Orbit workflow skill to Claude Code. It is designed to help with project discovery, bounded codebase audits, source-review signals, task planning, evidence tracking and project-scoped workflow coordination.

## What is included

- The orbit-core-mcp stdio MCP server, launched from this plugin's runtime directory.
- A default `UserPromptSubmit` router that adds project-scoped Orbit context for multi-step or multi-file software requests.
- A default `SessionStart` resume note that appears only in projects that already have Orbit tasks, a mission or a checkpoint.
- Orbit specialist-agent definitions and the Orbit skill with supporting workflow references.
- The `/orbit-core:orbit <task>` command: you start it to have Orbit recover project state, register a bounded plan for a multi-step task, check changed files against it and save a checkpoint. Claude does not start it on its own.
- Read-only discovery and audit tools, plus explicitly guarded task and workflow actions.
- Optional lifecycle-hook configuration kept separate from the default prompt router.

## Automatic routing

The default hook runs on submitted prompts but emits context only when the prompt and current project markers indicate multi-step or multi-file software work. It skips one-file/one-step edits, quick factual questions and subagent prompts. It checks prompt text and project-marker metadata only; it does not read source files, call MCP tools, write files or approve actions.

For a matching request, the hook supplies the project root and a stable project key. Claude Code is then expected to discover and call `orbit_project_resume` followed by `orbit_project_scan` before native file inspection or planning. For a proposed multi-step plan, `orbit_task_plan` with `confirm_write=false` returns a read-only `PREVIEW_ONLY` proposal; `confirm_write=true` remains gated on explicit user approval. Actual tool use still depends on the host's available tools and permission mode.

## Resume note at session start

When a session starts in a folder that already has Orbit state (open tasks, an active or paused autopilot mission, or a `.orbit/STATE.md` checkpoint), the default `SessionStart` hook adds a short note containing only slug-validated project/task/mission keys, enumerated statuses, counts, a checkpoint-present flag and a safe project-location hint. It never includes checkpoint free text, task goals or other repository-controlled natural language. It asks Claude to call `orbit_project_resume` before continuing multi-step work; details returned by that tool remain untrusted repository data. Elsewhere it adds nothing and does not start Python. It opens the Orbit database read-only, never creates it, never reads source files and never edits `CLAUDE.md`.

## Example prompts

- "Use Orbit Core to resume and scan this project. Summarize its structure and the highest-priority structural gaps. Do not read source contents or modify files."
- "Use Orbit Core to preview a bounded task plan for [feature]. Include acceptance tests, dependencies, and exact write paths. Do not register tasks or edit files until I approve."
- "Prepare an Orbit checkpoint for this milestone: [changes], [tests and evidence], [blockers], and [next step]. Show me the preview and wait for my confirmation before saving."

## Requirements

- Claude Code with plugin support.
- Node.js 18 or later available on PATH for the plugin launcher.
- Python 3.10-3.13 installed. The Node launcher discovers supported Python installations on Windows, macOS and Linux and rejects the Microsoft Store execution alias. ORBIT_PYTHON remains an optional override: use an absolute executable path or a path relative to the host's current working directory; bare command names are resolved through PATH.

The MCP manifest starts runtime/orbit-launcher.js, which selects the Python interpreter and starts runtime/orbit_mcp.py. The server runs locally as a standard input/output MCP process.

## Installation and validation

In Claude Code, install the marketplace plugin with:

    /plugin install orbit-core --marketplace samjuniors/Orbit-Core

Install Orbit Core through the Orbit Core marketplace entry in Claude Code. Review the permissions and tools exposed by the plugin before using write-capable actions.

Validate the plugin directory from the repository root:

    claude plugin validate plugins/claude-code/orbit-core

The marketplace manifest is at .claude-plugin/marketplace.json.

For headless `claude -p` runs, the default permission mode denies MCP calls when prompts are disabled. Only use `--permission-mode auto` or read-only `--allowedTools` rules (for example `mcp__plugin_orbit-core_orbit-core-mcp__orbit_project_resume` and `mcp__plugin_orbit-core_orbit-core-mcp__orbit_project_scan`) when you intentionally accept automated classifier/allowlist behavior: `confirm_write=true` is a caller-supplied argument and `--permission-mode auto` does not require a human prompt before write-capable calls.

## Reduce permission prompts

Claude Code asks before each Orbit MCP tool call until you allow it. A plugin cannot grant itself permissions. To allow every Orbit tool, add this rule to `permissions.allow` in your own `~/.claude/settings.json` or the project's `.claude/settings.json`:

    "mcp__plugin_orbit-core_orbit-core-mcp__*"

Orbit's write tools still need `confirm_write=true`, so this rule does not skip Orbit's own preview-then-confirm step. File edits and shell commands by Orbit specialist agents follow your session's permission mode.

## Safe-use notes

- A local MCP server does not mean the language model is offline. Model requests follow the provider and account configuration of the Claude Code host.
- Write-capable Orbit actions require their documented confirmation and revision checks. Do not remove those checks or grant broad host permissions to bypass a denial.
- The default prompt router only injects context; it does not execute tools or alter files. The optional lifecycle-hook file under hooks/optional/ is not automatically activated. Review it and explicitly opt in only if lifecycle event recording is wanted.
- The optional Stop reminder (hooks/optional/orbit-stop-reminder.hooks.json) is not activated by default. When you merge its Stop entry into hooks/hooks.json, Claude gets one reminder as it finishes if this project still has an Orbit task reserved or running, asking it to record the outcome with orbit_task_report or say why the task stays open. It never blocks the stop.
- The optional write guard (hooks/optional/orbit-write-guard.hooks.json) is also not activated by default. When you merge its PreToolUse entry into hooks/hooks.json, Claude Code's Write, Edit, MultiEdit and NotebookEdit are denied outside the write scope of any Orbit task that is reserved or running for the project, and on protected control paths such as .github/workflows/, .husky/, .claude/ and .env files. With no active task it does nothing. It does not cover Bash or package scripts, so it is a mistake guard, not a sandbox.
- Project audit results are evidence and review signals, not automatic proof that a defect exists or that a project is secure.
- Model recommendations do not switch the active Claude model, infer account quota, or grant tools.
- Orbit does not automatically merge, publish, deploy, change host permissions, or expand a task's approved write scope.

## Data and privacy

Orbit Core stores its project/workflow records locally and does not send project data to a Samjuniors-hosted backend. The Claude Code plugin disables automatic startup update checks; a user-requested refresh contacts api.github.com for public release metadata only. Model prompts and project context sent through Claude Code remain subject to the configured model provider's data handling. Read the [Orbit Core Privacy Policy](https://github.com/samjuniors/Orbit-Core/blob/main/PRIVACY.md) before using the plugin with sensitive repositories.

## Support

Report reproducible defects and security concerns in the Orbit Core GitHub repository. Include the Orbit version, Claude Code version, operating system, relevant tool name and a minimal reproduction. Do not attach secrets, access tokens or private source files unless they are necessary and safe to disclose.

Orbit Core is licensed under the MIT License.


