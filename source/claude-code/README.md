# Orbit Core for Claude Code

Orbit Core adds a local MCP server, specialist-agent definitions and a host-native workflow skill to Claude Code. It coordinates project discovery, planning, implementation handoffs, evidence tracking and project-scoped checkpoints while Claude Code remains the coding host.

## What is included

- The local `orbit-core-mcp` stdio MCP server.
- A default `UserPromptSubmit` router that adds project-scoped Orbit context for multi-step or multi-file software requests.
- A model-invocable `orbit-workflow-skill` containing the full workflow, plus the manual `/orbit-core:orbit <task>` fallback.
- Fifteen specialist-agent definitions and read-only discovery/audit tools alongside guarded workflow actions.
- Optional lifecycle-event hooks kept separate from the default prompt router.

## Automatic routing

The default hook runs on submitted prompts but emits context only when the prompt and current project markers indicate multi-step or multi-file software work. It skips one-file/one-step edits, quick factual questions and subagent prompts. It checks prompt text and project-marker metadata only; it does not read source files, call MCP tools, write files or approve actions.

For a matching request, the hook supplies the project root and a stable project key. Claude Code is then expected to discover and call `orbit_project_resume` followed by `orbit_project_scan` before native file inspection or planning. For a proposed multi-step plan, `orbit_task_plan` with `confirm_write=false` returns a read-only `PREVIEW_ONLY` proposal; `confirm_write=true` remains gated on explicit user approval. Actual tool use still depends on the host's available tools and permission mode.

## Requirements

- Claude Code with plugin and hook support.
- Node.js 18 or later available on `PATH` for the plugin launcher and prompt router.
- Python 3.10–3.13 installed. The Node launcher discovers supported Python installations on Windows, macOS and Linux and rejects the Microsoft Store execution alias. `ORBIT_PYTHON` remains an optional explicit executable-path override; a manual override is not required when a supported interpreter is installed.

The MCP manifest starts `runtime/orbit-launcher.js`, which selects the Python interpreter and starts `runtime/orbit_mcp.py`. The MCP server runs locally as a standard input/output process.

## Installation and validation

In Claude Code, install the marketplace plugin with:

    /plugin install orbit-core --marketplace samjuniors/Orbit-Core

Validate the plugin directory from the repository root:

    claude plugin validate plugins/claude-code/orbit-core

The marketplace manifest is at `.claude-plugin/marketplace.json`.

For headless `claude -p` runs, use `--permission-mode auto` when safe read-only Orbit MCP calls should proceed without prompts. The default permission mode can deny MCP calls when prompts are disabled. This does not grant write approval; write-capable actions retain their explicit confirmation and revision checks.

## Safe-use notes

- The default prompt router only injects context; it does not execute tools or alter files. The lifecycle-event hook under `hooks/optional/` is not auto-loaded and remains opt-in.
- A local MCP server does not mean the language model is offline. Model requests follow the provider and account configuration of the Claude Code host.
- Write-capable Orbit actions require their documented confirmation and revision checks. Do not remove those checks or grant broad host permissions to bypass a denial.
- Project audit results are evidence and review signals, not automatic proof that a defect exists or that a project is secure.
- Model recommendations do not switch the active Claude model, infer account quota, or grant tools.
- Orbit does not automatically merge, publish, deploy, change host permissions or expand a task's approved write scope.

## Data and privacy

The MCP server runs on the local machine and maintains its own bounded project/workflow records. Context that Claude Code sends to its configured model provider remains subject to that provider's data handling and the user's Claude Code configuration. Review project content and provider settings before using the plugin with sensitive repositories.

## Support

Report reproducible defects and security concerns in the Orbit Core GitHub repository. Include the Orbit version, Claude Code version, operating system, relevant tool name and a minimal reproduction. Do not attach secrets, access tokens or private source files unless they are necessary and safe to disclose.

Orbit Core is licensed under the MIT License.
