"""Autopilot Phase 4E: headless Antigravity CLI (`agy -p`) as a mission worker.

Development supervisor code, like the rest of scripts/orbit_autopilot_*: it is
not part of the shipped runtime. Importing it registers the "antigravity"
provider with the runner, which then uses the same isolated clone, lease,
scope review and auto-review gates as the Codex and Claude workers.
Live-probed on Windows (agy 1.5.25, build 26300, 2026-12-11) with direct
`agy -p` runs; a full signed-in Orbit mission is still a separate gate.

Sandbox boundary (#219): `--mode accept-edits` approves workspace edits only;
terminal commands follow `toolPermission`. The worker is edit-only: it pins
`toolPermission` to `request-review` for this session with `--settings` (never
saved), so headless agy denies every terminal command that is not pre-approved,
and it still forces `--sandbox`. The live probe showed `proceed-in-sandbox`
letting a command write outside the workspace, so Orbit does not rely on it.
Orbit pins the session to agy's default CLI project with `--project` and
refuses to launch when either settings file agy reads, or that project's own
grant layer, holds pre-approved rules or other settings that could act without
review, or when this OS cannot provide Antigravity's terminal sandbox at all.
It never writes the user's settings and never passes a permission-bypass flag.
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
# Shared Antigravity config. agy also applies its userSettings (global permission
# grants) to headless runs ("stored shared config permissions" in agy's log).
SHARED_CONFIG_PATH = Path.home() / ".gemini" / "config" / "config.json"
# Headless agy sessions run in this CLI project. Orbit names it with --project so
# the project whose grants it checked is the one agy uses. Read only.
CLI_PROJECT_ID = "default-cli-project"
PROJECT_CONFIG_PATH = (Path.home() / ".gemini" / "config" / "projects"
                       / (CLI_PROJECT_ID + ".json"))
# Session-only override (agy --settings is "never saved"): every terminal command
# that is not pre-approved needs review, which headless mode denies.
SESSION_SETTINGS = {"toolPermission": "request-review"}
# toolPermission values that never auto-run a terminal command outside the
# sandbox. "always-proceed" and any unknown value are refused.
SAFE_TOOL_PERMISSIONS = frozenset({"request-review", "proceed-in-sandbox", "strict"})
# Windows 11 24H2 August 2026 baseline (Microsoft release history: 26100.9106).
# Newer Windows feature builds satisfy the documented '24H2 or later' requirement.
# Outside-workspace file access values that still require review. Only values
# seen on a live host are listed; any other value (including unknown future ones)
# fails closed, like toolPermission above.
SAFE_NON_WORKSPACE_POLICIES = frozenset({"AGENT_SETTING_POLICY_REQUEST_REVIEW"})
MIN_WINDOWS_SANDBOX_BUILD = 26100
MIN_WINDOWS_AUGUST_2026_UBR = {26100: 9106, 26200: 9106}


def _unsafe_tool_permission(settings):
    # A list or object here must hold, not raise: run_once has already claimed the job.
    value = settings.get("toolPermission", "request-review")
    return not isinstance(value, str) or value not in SAFE_TOOL_PERMISSIONS


def _non_workspace_hold(settings, where):
    policy = settings.get("nonWorkspaceFileAccessPolicy")
    if policy is not None and (not isinstance(policy, str)
                               or policy not in SAFE_NON_WORKSPACE_POLICIES):
        return ("HOLD_ANTIGRAVITY_NON_WORKSPACE_ACCESS_ALLOWED: set " + where
                + " access to files outside the workspace to require review")
    return None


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
    if _unsafe_tool_permission(settings):
        return ("HOLD_ANTIGRAVITY_TOOL_PERMISSION_TOO_BROAD: set toolPermission to "
                "proceed-in-sandbox or request-review")
    if settings.get("permissions", {}).get("allow"):
        return ("HOLD_ANTIGRAVITY_ALLOW_RULES_PRESENT: pre-approved tool rules can "
                "bypass review for an unattended worker")
    return _non_workspace_hold(settings, "the Antigravity CLI's")


def _shared_config_hold(path=None):
    """Refuse shared Antigravity userSettings that pre-approve actions for every session.

    agy reads ~/.gemini/config/config.json in addition to the CLI settings file and
    applies its globalPermissionGrants to headless runs, which --settings does not
    clear. Read only; Orbit never edits it.
    """
    path = SHARED_CONFIG_PATH if path is None else Path(path)
    if not path.exists():
        return None
    try:
        config = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeDecodeError):
        config = None
    user = config.get("userSettings", {}) if isinstance(config, dict) else None
    grants = user.get("globalPermissionGrants", {}) if isinstance(user, dict) else None
    if not isinstance(grants, dict) or not isinstance(grants.get("allow", []), list):
        return "HOLD_ANTIGRAVITY_SETTINGS_UNREADABLE: cannot verify shared permission grants"
    if grants.get("allow"):
        return ("HOLD_ANTIGRAVITY_ALLOW_RULES_PRESENT: ~/.gemini/config/config.json has "
                + str(len(grants["allow"])) + " global permission grant(s); remove them "
                "for an unattended worker")
    if _unsafe_tool_permission(user):
        return ("HOLD_ANTIGRAVITY_TOOL_PERMISSION_TOO_BROAD: shared toolPermission "
                "must be request-review, proceed-in-sandbox or strict")
    return _non_workspace_hold(user, "Antigravity's")


def _project_hold(path=None):
    """Refuse grants and settings stored on the CLI project this session runs in.

    agy keeps a separate grant layer per project (permissionGrants in
    ~/.gemini/config/projects/<id>.json), and explicit rules there take
    precedence over toolPermission. Any stored grant, or a shape Orbit does not
    recognise, fails closed. A missing file means agy has not created the
    project yet, so it holds no grants. Read only; Orbit never edits it.
    """
    path = PROJECT_CONFIG_PATH if path is None else Path(path)
    if not path.exists():
        return None
    try:
        project = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeDecodeError):
        project = None
    layer = project.get("permissionGrants", {}) if isinstance(project, dict) else None
    settings = project.get("settings", {}) if isinstance(project, dict) else None
    if not isinstance(layer, dict) or not isinstance(settings, dict):
        return "HOLD_ANTIGRAVITY_SETTINGS_UNREADABLE: cannot verify CLI project grants"
    for key, value in layer.items():
        if key == "v2Migrated" and isinstance(value, bool):
            continue
        if key == "permissionGrants" and value == {}:
            continue
        return ("HOLD_ANTIGRAVITY_ALLOW_RULES_PRESENT: Antigravity CLI project "
                + CLI_PROJECT_ID + " has stored permission grants; remove them "
                "for an unattended worker")
    if _unsafe_tool_permission(settings):
        return ("HOLD_ANTIGRAVITY_TOOL_PERMISSION_TOO_BROAD: CLI project toolPermission "
                "must be request-review, proceed-in-sandbox or strict")
    return _non_workspace_hold(settings, "the CLI project's")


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
            if windows_ubr < required_ubr:
                return ("HOLD_ANTIGRAVITY_SANDBOX_VERSION_UNVERIFIED: Windows 11 "
                        "24H2/25H2 requires the August 2026 update (UBR 9106 or later)")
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
    # --settings pins toolPermission for this session only; nothing is saved.
    # --project names the CLI project whose grants _project_hold checked.
    return [agy_path, "-p", prompt, "--output-format", "json",
            "--mode", "accept-edits", "--sandbox",
            "--settings", json.dumps(SESSION_SETTINGS, separators=(",", ":")),
            "--project", CLI_PROJECT_ID]


def _antigravity_process(work, prompt, log_dir, agy_path):
    # Fail closed before any log or process exists; the runner records BLOCKED with this reason.
    hold = (_platform_hold() or _settings_hold() or _shared_config_hold()
            or _project_hold())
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
    """agy -p JSON envelope: status SUCCESS and no denied actions.

    Exit 0 with SUCCESS is not enough: agy reports permission denials in a
    non-empty denied_actions list while still exiting 0. Live agy 1.5.25 omits
    the field when nothing was denied, so absent and [] both mean none; any
    other value (null, a string, a non-empty list) fails closed.
    """
    if not log.is_file() or log.stat().st_size > MAX_OUTPUT_BYTES:
        return False
    try:
        final = json.loads(log.read_bytes())
    except (ValueError, UnicodeDecodeError):
        return False
    return (isinstance(final, dict) and final.get("status") == "SUCCESS"
            and final.get("denied_actions", []) == [])


runner.PROVIDERS.setdefault("antigravity", {
    "binary": "agy", "launch": _antigravity_process, "completed": _antigravity_completed,
    "unavailable": "HOLD_ANTIGRAVITY_CLI_NOT_AVAILABLE"})
