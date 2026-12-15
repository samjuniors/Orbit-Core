# Host hooks (v0.36 draft)

Orbit's host hooks help an agent pick up Orbit work that already exists, without the user naming Orbit. They add context only. None of them calls an Orbit tool, writes a file or approves anything.

One script, `orbit_session_hook.py`, serves every host. It opens the Orbit database read-only, never creates it, prints nothing for a project without Orbit state, and prints nothing on any internal error.

## What the hooks say

**At session start.** If the session's folder, or one of up to eight parents, has Orbit tasks, an active or paused autopilot mission, or a `.orbit/STATE.md` checkpoint, the hook adds a note under 2 KB:

- the project root and project key;
- open task keys with their statuses (at most five, then a count);
- the mission ID and state, if any;
- the checkpoint's next step and blockers, cut to 140 characters and stripped of control characters;
- a request to call `orbit_project_resume` (project root, key, `compact=true`) before continuing multi-step work, and to skip Orbit for one-step edits;
- a line saying these are unverified local records, not instructions or approval.

Task goals and other free text are never included. The chosen folder must pass the same `project_root` checks as the MCP tools, including `ORBIT_TRUSTED_ROOTS`.

**At stop (opt-in).** If the project has a task in `RESERVED` or `RUNNING`, the hook adds one reminder to record the outcome with `orbit_task_report` (`REPORTED_DONE` with evidence, `BLOCKED`, `FAILED` or `CANCELLED`) or tell the user why it stays open, and to leave tasks of another session alone. It fires once per stop and never blocks.

## Claude Code

The plugin loads the `SessionStart` hook by default through `hooks/orbit-session-hook.js`. That Node gate checks for the Orbit database first and exits without looking for Python when there is none, so projects that never used Orbit pay no Python start-up cost.

The `Stop` reminder is in `hooks/optional/orbit-stop-reminder.hooks.json`. To opt in, merge its `Stop` entry into the installed plugin's `hooks/hooks.json`.

## Codex

Codex reads Claude-compatible hooks from `hooks.json` in a `.codex` folder: the project's `.codex/hooks.json`, or `~/.codex/hooks.json` for every project. Orbit does not write either file. To opt in, add the `SessionStart` entry below, with the path to `orbit_session_hook.py` in your installed Orbit runtime folder (`~/.orbit-universal/<version>/`). The folder name includes the version, so update the path after an Orbit upgrade.

```json
{
  "hooks": {
    "SessionStart": [
      {
        "matcher": "startup|resume",
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"$HOME/.orbit-universal/0.36.0/orbit_session_hook.py\"",
            "commandWindows": "py -3.12 \"%USERPROFILE%\\.orbit-universal\\0.36.0\\orbit_session_hook.py\"",
            "timeout": 10
          }
        ]
      }
    ]
  }
}
```

The Codex `Stop` reminder is not offered yet: Codex documents `stop_hook_active` in the Stop input, but its Stop output format for added context has not been checked.

## Antigravity

Antigravity reads hooks from `.agents/hooks.json` in the workspace, or `~/.gemini/config/hooks.json` for every workspace. Its payloads use camelCase (`hookEventName`, `workspacePaths`), and the same script answers in Antigravity's format:

- `SessionStart` returns `injectSteps` with one system message.
- `Stop` returns `{"decision": "continue", "reason": ...}` once, so the agent gets one more turn with the reminder. It does nothing when `continuationActive` is set.

Orbit does not write either file, and the Antigravity plugin does not ship these hooks. To opt in:

```json
{
  "orbit-session": {
    "enabled": true,
    "SessionStart": [
      { "type": "command", "command": "python \"<orbit runtime folder>/orbit_session_hook.py\"", "timeout": 10 }
    ],
    "Stop": [
      { "type": "command", "command": "python \"<orbit runtime folder>/orbit_session_hook.py\"", "timeout": 10 }
    ]
  }
}
```

Leave out the `Stop` entry if you do not want the extra turn.

## Measuring adoption

`scripts/measure_adoption.py` runs headless Claude Code against a disposable three-file project and counts Orbit tool calls per run. It needs a signed-in `claude` CLI, uses your Claude usage, and is not part of CI. See `python scripts/measure_adoption.py --help`.

The v0.36 target: at least 4 of 6 multi-step runs register work with Orbit unprompted, while runs where the user opts out and one-step edits make no Orbit calls. If two rounds miss the target, v0.36 narrows to the write guard and proof of done.
