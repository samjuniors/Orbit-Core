# Orbit Core Privacy Policy

**Effective date:** 8 December 2026
**Maintainer:** Samjuniors
**Privacy and security contact:** contact@samjuniors.com

This policy describes the local Orbit Core MCP server and its Claude Code plugin. It does not replace the privacy policies of Claude, Codex, Antigravity, GitHub, or any other service that a user separately chooses to use.

## 1. How Orbit Core works

Orbit Core is a local-first project workflow tool. Its MCP server runs on the user's machine and does not require a Samjuniors-hosted account or cloud backend. Project memory is not automatically synchronized to Samjuniors, GitHub, Notion, or another cloud service.

The MCP server receives structured tool arguments from the connected host. It does not query Claude memory, read Claude chat history or conversation summaries, or collect full conversation transcripts.

## 2. Information processed locally

Depending on the tools a user invokes, Orbit Core may process:

- Project folder paths, project identifiers, file names, file metadata, and user-selected project configuration.
- User-provided objectives, task descriptions, allowed paths, notes, checkpoint summaries, evidence, and approval flags.
- Local project state, task plans, findings, review records, mission events, and other workflow metadata.
- Source files or application output only when a selected feature requires them. For example, the structural project scan reads filesystem metadata; source-content audits and implementation/review workflows can read project content when the user invokes those features and supplies the required scope or approval.

Orbit Core does not intentionally collect unrelated conversation content, advertising identifiers, or user-profile information.

## 3. Local storage and retention

The local SQLite database is stored by default at:

- Windows: %LOCALAPPDATA%\\OrbitCore\\memory.sqlite3
- macOS/Linux: $XDG_DATA_HOME/orbit-core/memory.sqlite3, or ~/.local/share/orbit-core/memory.sqlite3 when XDG_DATA_HOME is not set.

The ORBIT_LOCAL_DB environment variable can select a different database path. Project checkpoints may be stored in the project's .orbit directory. Optional local preview logs are stored under ~/.orbit-universal/preview-logs unless ORBIT_PREVIEW_LOG_HOME is configured.

These records remain on the user's machine until the user removes them or the relevant storage location. Orbit Core does not provide automatic cloud backup or synchronization. The user is responsible for protecting local files and any backups.

## 4. Network connections and third parties

The local MCP server does not send project files, SQLite records, or conversation content to a Samjuniors server. It contains no advertising or analytics service.

The update checker retrieves public GitHub Releases metadata from api.github.com over HTTPS. Other Orbit host installations may perform a metadata-only startup check at most once per 24 hours by default; set ORBIT_UPDATE_AUTO_CHECK=0 to disable startup checks while preserving explicit refresh, or ORBIT_UPDATE_CHECK=0 to disable all update checks. The Claude Code plugin sets ORBIT_UPDATE_AUTO_CHECK=0 by default and only checks when the user requests a refresh. GitHub receives ordinary request metadata such as the caller's IP address and user agent. No project files, paths, SQLite records, prompts, or credentials are included in the release-metadata request. The updater does not download an installer or execute an update.

Local preview and browser-QA features use an Orbit-started loopback preview on 127.0.0.1. A previewed application or a user-directed browser session may itself access external services according to that application's behavior and the user's actions.

When a user chooses Claude Code, Codex, Antigravity, or another model-enabled host, that host may send prompts, selected project context, source excerpts, diffs, or task results to the model provider configured by the user. Those transfers are governed by the host and model provider's own terms, privacy settings, and retention practices; Orbit Core does not control them.

If the user separately asks a host or connected integration to access GitHub, Notion, or another service, that service processes the information necessary for the requested action under its own policy.

## 5. Commands and project execution

Some optional workflows run project commands or tests. The mission test command runs in a temporary working copy; a local preview command may run from the selected project directory. These commands execute with the permissions of the local user account and are not an operating-system security sandbox. Project code may access local resources or the network according to those permissions. Users should review commands and avoid running untrusted project code.

## 6. Security and user control

Orbit Core is designed to keep project state local, limit file operations to the selected project scope, and require explicit confirmation for guarded write operations. These controls reduce risk but do not guarantee that every project, host, dependency, or model-provider interaction is secure.

Users should avoid sending secrets or sensitive source material to a model provider unless permitted by their own policies. Users control local database paths, project checkpoint files, preview logs, and backups.

## 7. Changes to this policy

Material changes to Orbit Core's data handling will be reflected in this document. The effective date above will be updated when this policy changes.

## 8. Contact

For privacy questions or security reports, contact contact@samjuniors.com or open an issue at https://github.com/samjuniors/Orbit-Core/issues.
