"""Autopilot Phase 4E: headless Antigravity CLI (`agy -p`) as a mission worker.

Development supervisor code, like the rest of scripts/orbit_autopilot_*: it is
not part of the shipped runtime. Importing it registers the "antigravity"
provider with the runner, which then uses the same isolated clone, lease,
scope review and auto-review gates as the Codex and Claude workers.
NOT VERIFIED LIVE: the flags and the result envelope come from agy CLI
references and earlier Orbit host-acceptance notes, not from a signed-in run.
The parser fails closed, so a mismatch HOLDs the task instead of passing it.
"""
from __future__ import annotations

import json
import os
import subprocess

import orbit_autopilot_runner as runner

MAX_OUTPUT_BYTES = runner.MAX_OUTPUT_BYTES


def _antigravity_process(work, prompt, log_dir, agy_path):
    # shortcut: flags come from agy CLI references, not a live run; verify on a signed-in agy before relying on it.
    # Headless agy auto-denies shell and MCP actions; accept-edits allows workspace edits only.
    stdout = open(log_dir / "antigravity-events.jsonl", "xb")
    stderr = open(log_dir / "antigravity-stderr.log", "xb")
    try:
        command = [agy_path, "-p", prompt, "--output-format", "json", "--mode", "accept-edits"]
        kwargs = {"cwd": str(work), "stdin": subprocess.DEVNULL,
                  "stdout": stdout, "stderr": stderr}
        if os.name == "nt":
            kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
        else:
            kwargs["start_new_session"] = True
        return subprocess.Popen(command, **kwargs)
    finally:
        stdout.close()
        stderr.close()


def _antigravity_completed(log):
    """agy -p JSON envelope: status SUCCESS AND an explicit, empty denied_actions list.

    Exit 0 with SUCCESS is not enough: agy reports permission denials in
    denied_actions while still exiting 0, so a missing field also fails closed.
    """
    if not log.is_file() or log.stat().st_size > MAX_OUTPUT_BYTES:
        return False
    try:
        final = json.loads(log.read_bytes())
    except (ValueError, UnicodeDecodeError):
        return False
    return (isinstance(final, dict) and final.get("status") == "SUCCESS"
            and final.get("denied_actions") == [])


runner.PROVIDERS.setdefault("antigravity", {
    "binary": "agy", "launch": _antigravity_process, "completed": _antigravity_completed,
    "unavailable": "HOLD_ANTIGRAVITY_CLI_NOT_AVAILABLE"})
