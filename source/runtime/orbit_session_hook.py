"""Session hook for Claude Code, Codex and Antigravity: resume note at start, evidence reminder at stop.

SessionStart prints a short note (under 2 KB) only when the project already has
Orbit tasks, an autopilot mission or a checkpoint. Stop adds a one-time reminder
when this project still has a RESERVED or RUNNING task; it never blocks.

Claude Code and Codex send snake_case payloads (hook_event_name) and read
hookSpecificOutput.additionalContext. Antigravity sends camelCase payloads
(hookEventName) and reads injectSteps at SessionStart and decision/reason at
Stop, where "continue" runs one more model turn with the reason as a system
message; that is skipped once continuationActive is set.

Opens the Orbit database read-only and never creates it. On any internal error
it prints nothing, so a broken hook cannot stop a session.
"""
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import orbit_mcp
import orbit_session_context

MAX_INPUT_BYTES = 256 * 1024


def _context(event, text):
    return {"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}}


def _antigravity(payload, conn):
    event, cwd = payload.get("hookEventName"), payload.get("cwd")
    if not isinstance(cwd, str) or not cwd:
        paths = payload.get("workspacePaths")
        cwd = paths[0] if isinstance(paths, list) and paths and isinstance(paths[0], str) else None
    if not cwd:
        return None
    if event == "SessionStart":
        summary = orbit_session_context.summarize(conn, cwd)
        if summary is None:
            return None
        text = orbit_session_context.session_start_context(summary)
        return {"injectSteps": [{"systemMessage": {"systemMessage": text}}]}
    if event == "Stop":
        if payload.get("continuationActive") is not False:
            return None
        text = orbit_session_context.stop_reminder(conn, cwd)
        return None if text is None else {"decision": "continue", "reason": text}
    return None


def decision(payload, conn):
    """Return the hook's stdout object, or None to print nothing."""
    if not isinstance(payload, dict):
        return None
    if "hookEventName" in payload and "hook_event_name" not in payload:
        return _antigravity(payload, conn)
    event, cwd = payload.get("hook_event_name"), payload.get("cwd")
    if not isinstance(cwd, str) or not cwd:
        return None
    if event == "SessionStart":
        summary = orbit_session_context.summarize(conn, cwd)
        if summary is None:
            return None
        return _context(event, orbit_session_context.session_start_context(summary))
    if event == "Stop":
        # A second Stop in the same turn means the agent already saw the reminder.
        if payload.get("stop_hook_active") is not False:
            return None
        text = orbit_session_context.stop_reminder(conn, cwd)
        return None if text is None else _context(event, text)
    return None


def _open_readonly():
    path = orbit_mcp.db_path()
    if not path.is_file():
        return None
    return sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=2)


def main():
    raw = sys.stdin.buffer.read(MAX_INPUT_BYTES + 1)
    if len(raw) > MAX_INPUT_BYTES:
        return 0
    conn = None
    try:
        payload = json.loads(raw.decode("utf-8"))
        conn = _open_readonly()
        if conn is None:
            return 0
        out = decision(payload, conn)
    except Exception:
        # Do not print details: they may contain local paths or payload data.
        return 0
    finally:
        if conn is not None:
            conn.close()
    if out is not None:
        sys.stdout.write(json.dumps(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
