"""Opt-in Claude Code PreToolUse hook: deny file edits outside the active Orbit task.

Only acts while a task is RESERVED or RUNNING for the project. Opens the Orbit
database read-only and never creates it. On any internal error it makes no
decision, so a broken guard cannot lock a user out of their own editor; the
done-time check in orbit_tasks still runs.
"""
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import orbit_mcp
import orbit_write_guard

MAX_INPUT_BYTES = 256 * 1024


def _target(payload):
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        return None
    for field in ("file_path", "notebook_path"):
        value = tool_input.get(field)
        if isinstance(value, str) and value:
            return value
    return None


def decision(payload, conn):
    """Return the hook's stdout object, or None for no decision."""
    if not isinstance(payload, dict) or payload.get("hook_event_name") != "PreToolUse":
        return None
    if payload.get("tool_name") not in orbit_write_guard.EDIT_TOOLS:
        return None
    reason = orbit_write_guard.decide_write(conn, payload.get("cwd"), _target(payload))
    if reason is None:
        return None
    return {"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": reason,
    }}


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
