"""Autopilot Phase 4E: headless Antigravity CLI (`agy -p`) as a mission worker.

Development supervisor code, like the rest of scripts/orbit_autopilot_*: it is
not part of the shipped runtime. Importing it registers the "antigravity"
provider with the runner, which then uses the same isolated clone, lease,
scope review and auto-review gates as the Codex and Claude workers.
NOT VERIFIED LIVE: the flags and the result envelope come from agy CLI
references and earlier Orbit host-acceptance notes, not from a signed-in run.
The parser fails closed, so a mismatch HOLDs the task instead of passing it.

Sandbox boundary (#219): `--mode accept-edits` approves workspace edits only;
terminal commands follow the user's `toolPermission` setting. The worker
therefore forces `--sandbox` for the session and refuses to launch when the
inherited settings could run a command without review outside the sandbox,
or when this OS cannot provide Antigravity's terminal sandbox at all. It never
writes the user's settings and never passes a permission-bypass flag.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

if sys.platform == "win32":
    import winreg

import orbit_autopilot_runner as runner

MAX_OUTPUT_BYTES = runner.MAX_OUTPUT_BYTES

# Documented agy CLI settings file. Read only; Orbit never edits it.
SETTINGS_PATH = Path.home() / ".gemini" / "antigravity-cli" / "settings.json"
# toolPermission values that never auto-run a terminal command outside the
# sandbox. "always-proceed" and any unknown value are refused.
SAFE_TOOL_PERMISSIONS = frozenset({"request-review", "proceed-in-sandbox", "strict"})
# Windows 11 24H2 August 2026 baseline (Microsoft release history: 26100.9106).
# Newer Windows feature builds satisfy the documented '24H2 or later' requirement.
MIN_WINDOWS_SANDBOX_BUILD = 26100
MIN_WINDOWS_AUGUST_2026_UBR = {26100: 9106, 26200: 9106}


def _settings_hold(path=None):
    """Refuse inherited agy settings that could run commands outside the sandbox."""
    path = SETTINGS_PATH if path is None else Path(path)
    if not path.exists():
        return None  # agy default is request-review
    try:
        settings = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeDecodeError):
        settings = None
    if not isinstance(settings, dict) or not isinstance(settings.get("permissions", {}), dict):
        return "HOLD_ANTIGRAVITY_SETTINGS_UNREADABLE: cannot verify tool permissions"
    if settings.get("toolPermission", "request-review") not in SAFE_TOOL_PERMISSIONS:
        return ("HOLD_ANTIGRAVITY_TOOL_PERMISSION_TOO_BROAD: set toolPermission to "
                "proceed-in-sandbox or request-review")
    if settings.get("permissions", {}).get("allow"):
        return ("HOLD_ANTIGRAVITY_ALLOW_RULES_PRESENT: pre-approved tool rules can "
                "bypass review for an unattended worker")
    return None


def _platform_hold(platform=None, windows_build=None, windows_ubr=None,
                   proc_sys=Path("/proc/sys"), sandbox_exec=Path("/usr/bin/sandbox-exec")):
    """Refuse hosts where Antigravity's documented terminal sandbox cannot exist."""
    platform = sys.platform if platform is None else platform
    if platform == "win32":
        if windows_build is None:
            windows_build = sys.getwindowsversion().build
        if windows_build < MIN_WINDOWS_SANDBOX_BUILD:
            return ("HOLD_ANTIGRAVITY_SANDBOX_UNAVAILABLE: Windows 11 24H2 or later "
                    "is required")
        required_ubr = MIN_WINDOWS_AUGUST_2026_UBR.get(windows_build)
        if required_ubr is not None:
            if windows_ubr is None:
                try:
                    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                        r"SOFTWARE\Microsoft\Windows NT\CurrentVersion") as key:
                        windows_ubr = int(winreg.QueryValueEx(key, "UBR")[0])
                except (OSError, ValueError, NameError):
                    return ("HOLD_ANTIGRAVITY_SANDBOX_VERSION_UNVERIFIED: cannot verify "
                            "the August 2026 Windows update")
            if windows_ubr < MIN_WINDOWS_24H2_UBR:
                return ("HOLD_ANTIGRAVITY_SANDBOX_VERSION_UNVERIFIED: Windows 11 24H2 "
                        "requires the August 2026 update (build 26100.9106 or later)")
        return None
    if platform == "darwin":
        if not sandbox_exec.is_file():
            return "HOLD_ANTIGRAVITY_SANDBOX_UNAVAILABLE: sandbox-exec is missing"
        return None
    if platform.startswith("linux"):
        observed = False
        for name in ("user/max_user_namespaces", "kernel/unprivileged_userns_clone"):
            try:
                value = (proc_sys / name).read_text(encoding="ascii").strip()
            except FileNotFoundError:
                # kernel.unprivileged_userns_clone is not exposed by every distro;
                # at least one authoritative namespace capability must be readable.
                continue
            except (OSError, UnicodeDecodeError):
                return ("HOLD_ANTIGRAVITY_SANDBOX_UNVERIFIED: cannot read Linux "
                        "user-namespace capability")
            if value not in {"0", "1"} and not (name == "user/max_user_namespaces" and value.isdecimal()):
                return "HOLD_ANTIGRAVITY_SANDBOX_UNVERIFIED: invalid Linux namespace capability"
            observed = True
            if value == "0":
                return ("HOLD_ANTIGRAVITY_SANDBOX_UNAVAILABLE: unprivileged user "
                        "namespaces are disabled")
        if not observed:
            return ("HOLD_ANTIGRAVITY_SANDBOX_UNVERIFIED: no readable Linux "
                    "user-namespace capability")
        return None
    return "HOLD_ANTIGRAVITY_SANDBOX_UNAVAILABLE: unsupported platform"


def _antigravity_command(agy_path, prompt):
    # --sandbox forces the terminal sandbox for this session only; settings.json is untouched.
    return [agy_path, "-p", prompt, "--output-format", "json",
            "--mode", "accept-edits", "--sandbox"]


def _antigravity_process(work, prompt, log_dir, agy_path):
    # shortcut: flags come from agy CLI references, not a live run; verify on a signed-in agy before relying on it.
    # Fail closed before any log or process exists; the runner records BLOCKED with this reason.
    hold = _platform_hold() or _settings_hold()
    if hold:
        raise RuntimeError(hold)
    stdout = open(log_dir / "antigravity-events.jsonl", "xb")
    stderr = open(log_dir / "antigravity-stderr.log", "xb")
    try:
        kwargs = {"cwd": str(work), "stdin": subprocess.DEVNULL,
                  "stdout": stdout, "stderr": stderr}
        if os.name == "nt":
            kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
        else:
            kwargs["start_new_session"] = True
        return subprocess.Popen(_antigravity_command(agy_path, prompt), **kwargs)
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
