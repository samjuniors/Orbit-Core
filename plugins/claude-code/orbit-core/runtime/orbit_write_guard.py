"""Write guard: keep native edits inside the active Orbit task scope.

Two checks share one rule set (orbit_tasks.is_protected and the reserved
write_paths of RESERVED/RUNNING tasks):

* ``decide_write`` runs before a host file edit (the opt-in Claude Code
  PreToolUse hook). While any task is active for the project, an edit must
  stay inside the project, inside the union of active task scopes, and off
  protected control paths. With no active task it makes no decision.
* ``observe_changes`` runs when a task is reported done and again at review.
  It looks at the real files instead of trusting the caller's list alone.

Limits: this guards file-edit tools only. A shell command, a package script
(for example an npm "postinstall" in package.json) or any other process can
still write anywhere the host lets it. It is a mistake guard, not a sandbox.
"""
from __future__ import annotations

import json
import os
import sqlite3
import subprocess
from pathlib import Path

import orbit_tasks

EDIT_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
MAX_GIT_OUTPUT = 256 * 1024
GIT_TIMEOUT = 20


def active_scopes(conn):
    """All RESERVED/RUNNING tasks as (project_root, task_key, write_paths)."""
    try:
        rows = conn.execute(
            "SELECT project_root, task_key, write_paths FROM orbit_agent_tasks "
            "WHERE status IN ('RESERVED','RUNNING')"
        ).fetchall()
    except sqlite3.Error:
        return []
    result = []
    for root, task_key, paths in rows:
        try:
            scopes = json.loads(paths)
        except (TypeError, ValueError):
            scopes = []
        result.append((root, task_key, scopes if isinstance(scopes, list) else []))
    return result


def _inside(child, parent):
    try:
        child.relative_to(parent)
        return True
    except ValueError:
        return False


def _relative(target, root):
    """Both the literal and the symlink-resolved relative path, or None if outside."""
    literal = Path(os.path.abspath(target))
    resolved = Path(os.path.realpath(target))
    out = []
    for path, base in ((literal, Path(os.path.abspath(root))), (resolved, Path(os.path.realpath(root)))):
        if not _inside(path, base):
            return None
        rel = path.relative_to(base).as_posix()
        if rel in ("", "."):
            return None
        out.append(rel)
    return out


def _in_scope(rel, scopes):
    norm = orbit_tasks._norm(rel)
    return any(norm == orbit_tasks._norm(s) or
               (s.endswith("/") and norm.startswith(orbit_tasks._norm(s)))
               for s in scopes)


def decide_write(conn, cwd, target):
    """Return None (no decision) or a short deny reason for one file edit."""
    if not isinstance(target, str) or not target:
        return None
    base = Path(cwd) if isinstance(cwd, str) and cwd else Path.cwd()
    target_path = Path(target)
    if not target_path.is_absolute():
        target_path = base / target_path
    cwd_real = Path(os.path.realpath(base))
    target_real = Path(os.path.realpath(target_path))
    groups = {}
    for root, task_key, scopes in active_scopes(conn):
        root_real = Path(os.path.realpath(root))
        if _inside(cwd_real, root_real) or _inside(target_real, root_real):
            entry = groups.setdefault(root, ([], []))
            entry[0].append(task_key)
            entry[1].extend(scopes)
    if not groups:
        return None
    for root, (keys, scopes) in sorted(groups.items()):
        names = ", ".join(sorted(keys)[:5])
        rel = _relative(target_path, root)
        if rel is None:
            return (f"Orbit write guard: an Orbit task is active here ({names}) and this file "
                    "is outside its project. Finish or release the task first.")
        if any(orbit_tasks.is_protected(r) for r in rel):
            return ("Orbit write guard: this is a protected control path (CI workflow, git "
                    "hook, agent or host settings, or credentials). Edit it yourself outside "
                    "an Orbit task.")
        if not all(_in_scope(r, scopes) for r in rel):
            return (f"Orbit write guard: this file is outside the write scope of the active "
                    f"Orbit task ({names}). Re-plan the task to include it, or finish the task first.")
    return None


def _git_changed(root):
    """Changed and untracked paths as (paths, None), or (None, reason) when git could not tell.

    Repository config is not trusted to run code during the check: fsmonitor
    and the untracked cache are switched off for this one command.
    """
    try:
        done = subprocess.run(
            ["git", "-c", "core.fsmonitor=false", "-c", "core.untrackedCache=false",
             "-C", str(root), "status", "--porcelain=v1", "-z",
             "--untracked-files=all", "--no-renames"],
            stdin=subprocess.DEVNULL, capture_output=True, timeout=GIT_TIMEOUT, check=False,
        )
    except subprocess.TimeoutExpired:
        return None, "GIT_TIMEOUT"
    except (OSError, subprocess.SubprocessError):
        return None, "GIT_UNAVAILABLE"
    if done.returncode != 0:
        return None, "GIT_STATUS_FAILED"
    if len(done.stdout) > MAX_GIT_OUTPUT:
        return None, "GIT_OUTPUT_TOO_LARGE"
    paths = []
    for entry in done.stdout.split(b"\0"):
        if len(entry) > 3:
            paths.append(os.fsdecode(entry[3:]))
    return paths, None


def observe_changes(root, changed_paths):
    """Independent look at reported changes; never raises.

    Returns which reported paths are protected or unsafe on disk, and which
    protected paths git shows as changed even if nobody reported them.
    ``clean`` is true only when git inspection completed; otherwise
    ``git_problem`` names why and acceptance must hold.
    """
    root = Path(root)
    protected = [p for p in changed_paths if orbit_tasks.is_protected(p)]
    unsafe = []
    for p in changed_paths:
        candidate = root / p.rstrip("/")
        try:
            if candidate.is_symlink():
                unsafe.append(p)
                continue
            if not candidate.exists():
                continue  # a deletion; scope_report already covers where it was
            resolved_paths = _relative(candidate, root)
            if resolved_paths is None:
                unsafe.append(p)
            elif any(orbit_tasks.is_protected(rel) for rel in resolved_paths):
                # A path may be lexically ordinary while a parent symlink
                # redirects it into a protected control directory.
                unsafe.append(p)
            elif candidate.is_file() and candidate.stat().st_nlink > 1:
                unsafe.append(p)
        except OSError:
            unsafe.append(p)
    git_paths, git_problem = _git_changed(root)
    git_protected = sorted({p for p in (git_paths or []) if orbit_tasks.is_protected(p)})[:20]
    # An unavailable or incomplete Git inspection cannot prove the worktree clean:
    # missing git, a failed or timed-out status, oversized output or a folder
    # that is not a git worktree all leave unreported changes unknown. Keep the
    # acceptance path fail-closed even though the optional edit hook is
    # deliberately allowed to make no decision when its own inputs are unavailable.
    clean = git_problem is None and not protected and not unsafe and not git_protected
    return {
        "clean": clean,
        "git_problem": git_problem,
        "protected_paths": sorted(protected)[:20],
        "unsafe_paths": sorted(unsafe)[:20],
        "unreported_protected_changes": [p for p in git_protected if p not in changed_paths],
        "git_protected_changes": git_protected,
        "git_checked": git_problem is None,
        "note": ("Point-in-time file check. Symlinks, hardlinks, paths leaving the project "
                 "and changed protected control files are flagged; it does not prove who "
                 "made a change."),
    }
