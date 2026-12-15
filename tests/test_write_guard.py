"""v0.36 write guard: protected control paths, the opt-in edit hook and the done-time file check.

All tests use disposable folders and in-memory SQLite; no host agent runs.
"""
from __future__ import annotations

import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path
from unittest import mock

RUNTIME = Path(__file__).resolve().parents[1] / "source" / "runtime"
sys.path.insert(0, str(RUNTIME))
import orbit_mcp
import orbit_tasks
import orbit_write_guard
import orbit_write_guard_hook

PLUGIN = Path(__file__).resolve().parents[1] / "plugins" / "claude-code" / "orbit-core"


class ProtectedPathTests(unittest.TestCase):
    def test_new_control_paths_are_protected(self):
        for path in (".github/workflows/ci.yml", ".github/workflows/", ".GitHub/Workflows/x.yml",
                     ".github/", ".husky/pre-commit", ".devcontainer/devcontainer.json",
                     ".pre-commit-config.yaml", "sub/.husky/x", ".claude/settings.json",
                     ".env.local", ".git /config"):
            with self.subTest(path=path):
                self.assertTrue(orbit_tasks.is_protected(path))

    def test_ordinary_paths_and_other_github_files_are_not(self):
        for path in ("src/app.py", "docs/", ".github/ISSUE_TEMPLATE/bug.md",
                     ".github/CODEOWNERS", "workflows/ci.yml", "src/.github-notes.md"):
            with self.subTest(path=path):
                self.assertFalse(orbit_tasks.is_protected(path))

    def test_plans_cannot_assign_protected_paths(self):
        for path in (".github/workflows/ci.yml", ".github/", ".husky/", ".pre-commit-config.yaml"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                orbit_tasks._scopes([path])
        self.assertEqual(orbit_tasks._scopes([".github/ISSUE_TEMPLATE/"]), [".github/ISSUE_TEMPLATE/"])


class TaskFixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = (Path(self.tmp.name) / "project").resolve()
        (self.root / "src").mkdir(parents=True)
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        self.addCleanup(self.db.close)
        orbit_tasks.setup(self.db)

    def call(self, tool, **args):
        return orbit_mcp.execute(self.db, tool, {
            "project_root": str(self.root), "project": "write-guard", **args})

    def plan(self, key="alpha", paths=("src/",)):
        out = self.call("orbit_task_plan", task_key=key, step="IMPLEMENT", role="backend",
                        goal="Change source files for the write guard fixture",
                        reason="Exercise the write guard against a real task scope",
                        depends_on=[], write_paths=list(paths), confirm_write=True)
        self.assertEqual(out["status"], "PLANNED")

    def reserve(self, key="alpha"):
        out = self.call("orbit_task_reserve", task_key=key, expected_revision=1,
                        approval_reference="fixture-owner-approved", confirm_write=True)
        self.assertEqual(out["status"], "RESERVED")

    def start(self, key="alpha"):
        out = self.call("orbit_task_started", task_key=key, expected_revision=2,
                        host_session="session-" + key, confirm_write=True)
        self.assertEqual(out["status"], "RUNNING_REPORTED")

    def report_done(self, paths, key="alpha"):
        return self.call("orbit_task_report", task_key=key, expected_revision=3,
                         outcome="REPORTED_DONE", evidence="Fixture changed the reported files",
                         observed_host_session="session-" + key, host_state="COMPLETED",
                         changed_paths=paths, confirm_write=True)


class EditHookTests(TaskFixture):
    def decide(self, target, cwd=None):
        return orbit_write_guard.decide_write(self.db, str(cwd or self.root), str(target))

    def test_no_active_task_makes_no_decision(self):
        self.assertIsNone(self.decide(self.root / ".github" / "workflows" / "ci.yml"))
        self.plan()  # planned but not reserved is not active
        self.assertIsNone(self.decide(self.root / "README.md"))

    def test_active_task_limits_edits_to_its_scope(self):
        self.plan()
        self.reserve()
        self.assertIsNone(self.decide(self.root / "src" / "app.py"))
        self.assertIsNone(self.decide("src/app.py"))
        self.assertIn("outside the write scope", self.decide(self.root / "README.md"))
        self.assertIn("protected control path", self.decide(self.root / ".github" / "workflows" / "ci.yml"))
        self.assertIn("outside its project", self.decide(Path(self.tmp.name) / "elsewhere.txt"))
        self.assertIn("outside the write scope", self.decide(self.root / "src" / ".." / "README.md"))

    def test_symlink_into_protected_path_is_denied(self):
        if not hasattr(os, "symlink"):
            self.skipTest("symlinks unavailable")
        self.plan()
        self.reserve()
        (self.root / ".husky").mkdir()
        try:
            os.symlink(self.root / ".husky", self.root / "src" / "hooks", target_is_directory=True)
        except OSError:
            self.skipTest("symlink creation not permitted")
        self.assertIn("protected control path", self.decide(self.root / "src" / "hooks" / "pre-commit"))

    def test_union_of_active_tasks_and_finished_tasks_release_scope(self):
        self.plan("alpha", ["src/a.py"])
        self.plan("beta", ["src/b.py"])
        self.reserve("alpha")
        self.assertIsNone(self.decide(self.root / "src" / "a.py"))
        self.assertIn("alpha", self.decide(self.root / "src" / "b.py"))
        self.start("alpha")
        (self.root / "src" / "a.py").write_text("x\n", encoding="utf-8")
        self.assertEqual(self.report_done(["src/a.py"])["status"], "REPORTED_DONE")
        self.assertIsNone(self.decide(self.root / "README.md"))

    def test_hook_payload_shape(self):
        self.plan()
        self.reserve()
        payload = {"hook_event_name": "PreToolUse", "tool_name": "Write", "cwd": str(self.root),
                   "tool_input": {"file_path": str(self.root / "README.md"), "content": "x"}}
        out = orbit_write_guard_hook.decision(payload, self.db)
        self.assertEqual(out["hookSpecificOutput"]["hookEventName"], "PreToolUse")
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")
        notebook = dict(payload, tool_name="NotebookEdit",
                        tool_input={"notebook_path": str(self.root / "nb.ipynb")})
        self.assertEqual(orbit_write_guard_hook.decision(notebook, self.db)
                         ["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertIsNone(orbit_write_guard_hook.decision(dict(payload, tool_name="Read"), self.db))
        self.assertIsNone(orbit_write_guard_hook.decision(dict(payload, hook_event_name="PostToolUse"), self.db))
        inside = dict(payload, tool_input={"file_path": str(self.root / "src" / "x.py")})
        self.assertIsNone(orbit_write_guard_hook.decision(inside, self.db))


class HookProcessTests(TaskFixture):
    def run_hook(self, payload, env):
        return subprocess.run([sys.executable, str(RUNTIME / "orbit_write_guard_hook.py")],
                              input=json.dumps(payload).encode(), capture_output=True,
                              env=env, timeout=60, check=False)

    def test_hook_process_denies_and_never_creates_a_database(self):
        db_file = Path(self.tmp.name) / "orbit.sqlite3"
        env = dict(os.environ, ORBIT_LOCAL_DB=str(db_file))
        payload = {"hook_event_name": "PreToolUse", "tool_name": "Edit", "cwd": str(self.root),
                   "tool_input": {"file_path": str(self.root / "README.md")}}
        done = self.run_hook(payload, env)
        self.assertEqual((done.returncode, done.stdout), (0, b""))
        self.assertFalse(db_file.exists())
        disk = sqlite3.connect(db_file)
        orbit_tasks.setup(disk)
        disk.execute(
            "INSERT INTO orbit_agent_tasks(project,project_root,task_key,step,role,goal,reason,"
            "write_paths,depends_on,status,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            ("p", str(self.root), "alpha", "S", "r", "g", "r", json.dumps(["src/"]), "[]",
             "RUNNING", "2026-12-13T00:00:00+00:00", "2026-12-13T00:00:00+00:00"))
        disk.commit()
        disk.close()
        done = self.run_hook(payload, env)
        self.assertEqual(done.returncode, 0)
        self.assertEqual(json.loads(done.stdout)["hookSpecificOutput"]["permissionDecision"], "deny")
        done = self.run_hook({"not": "a hook"}, env)
        self.assertEqual((done.returncode, done.stdout), (0, b""))

    def test_hook_stays_opt_in(self):
        default = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))
        self.assertNotIn("PreToolUse", default["hooks"])
        optional = json.loads((PLUGIN / "hooks" / "optional" / "orbit-write-guard.hooks.json")
                              .read_text(encoding="utf-8"))
        [group] = optional["hooks"]["PreToolUse"]
        self.assertEqual(group["matcher"], "Write|Edit|MultiEdit|NotebookEdit")
        [handler] = group["hooks"]
        self.assertEqual(handler["args"], ["${CLAUDE_PLUGIN_ROOT}/runtime/orbit-launcher.js",
                                           "${CLAUDE_PLUGIN_ROOT}/runtime/orbit_write_guard_hook.py"])


class DoneTimeFileCheckTests(TaskFixture):
    def git(self, *args):
        subprocess.run(["git", "-C", str(self.root), *args], check=True, capture_output=True,
                       env=dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid",
                                GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid"))

    def running(self, paths=("src/",), git=True):
        if git:
            self.init_git()
        self.plan(paths=paths)
        self.reserve()
        self.start()

    def init_git(self):
        if shutil.which("git") is None:
            self.skipTest("git unavailable")
        self.git("init", "-q")
        (self.root / "src" / "base.py").write_text("base\n", encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "base")

    def current(self):
        return self.call("orbit_task_list")["tasks"][0]

    def assert_accept_refused_for_git(self, problem):
        (self.root / "src" / "a.py").write_text("x\n", encoding="utf-8")
        out = self.report_done(["src/a.py"])
        check = out["scope_report"]["file_check"]
        self.assertEqual(check["git_problem"], problem)
        self.assertFalse(check["git_checked"])
        self.assertFalse(check["clean"])
        self.assertFalse(out["scope_report"]["allowed"])
        with self.assertRaisesRegex(ValueError, "git check"):
            self.review()
        self.assertEqual(self.current()["status"], "REPORTED_DONE")

    def review(self, revision=4):
        return self.call("orbit_task_review", task_key="alpha", expected_revision=revision,
                         verdict="ACCEPT", review_evidence="Reviewer inspected the fixture diff",
                         confirm_write=True)

    def test_clean_report_is_allowed_and_accepted(self):
        self.running()
        (self.root / "src" / "a.py").write_text("x\n", encoding="utf-8")
        out = self.report_done(["src/a.py"])
        self.assertTrue(out["scope_report"]["allowed"])
        self.assertTrue(out["scope_report"]["file_check"]["clean"])
        self.assertEqual(self.review()["status"], "REVIEW_ACCEPTED")

    def test_git_inspection_failures_are_not_clean(self):
        cases = [
            ("missing_git", FileNotFoundError("git")),
            ("nonzero_exit", subprocess.CompletedProcess(["git"], 128, stdout=b"", stderr=b"fatal")),
            ("timeout", subprocess.TimeoutExpired(["git"], 20)),
            ("output_limit", subprocess.CompletedProcess(
                ["git"], 0, stdout=b"x" * (orbit_write_guard.MAX_GIT_OUTPUT + 1), stderr=b"")),
        ]
        for name, failure in cases:
            # A CompletedProcess is what subprocess.run returns; exceptions are raised.
            outcome = ({"side_effect": failure} if isinstance(failure, BaseException)
                       else {"return_value": failure})
            with self.subTest(name=name), mock.patch(
                "orbit_write_guard.subprocess.run", **outcome
            ):
                check = orbit_write_guard.observe_changes(self.root, [])
                self.assertFalse(check["git_checked"])
                self.assertFalse(check["clean"])

    def test_accept_refuses_when_git_inspection_is_unavailable(self):
        self.running()
        (self.root / "src" / "a.py").write_text("x\n", encoding="utf-8")
        with mock.patch("orbit_write_guard._git_changed", return_value=(None, "GIT_UNAVAILABLE")):
            out = self.report_done(["src/a.py"])
            self.assertFalse(out["scope_report"]["allowed"])
            self.assertFalse(out["scope_report"]["file_check"]["git_checked"])
            with self.assertRaisesRegex(ValueError, "Cannot accept"):
                self.review()

    def test_hardlinked_change_blocks_acceptance(self):
        self.running()
        outside = Path(self.tmp.name) / "outside.txt"
        outside.write_text("secret\n", encoding="utf-8")
        try:
            os.link(outside, self.root / "src" / "a.py")
        except OSError:
            self.skipTest("hardlinks unavailable")
        out = self.report_done(["src/a.py"])
        self.assertFalse(out["scope_report"]["allowed"])
        self.assertEqual(out["scope_report"]["file_check"]["unsafe_paths"], ["src/a.py"])
        with self.assertRaises(ValueError):
            self.review()

    def test_reported_symlink_alias_into_protected_path_is_unsafe(self):
        self.running()
        workflows = self.root / ".github" / "workflows"
        workflows.mkdir(parents=True)
        target = workflows / "ci.yml"
        target.write_text("on: push\\n", encoding="utf-8")
        alias = self.root / "src" / "workflow-alias"
        try:
            os.symlink(workflows, alias, target_is_directory=True)
        except OSError:
            self.skipTest("directory symlink creation not permitted")
        check = orbit_write_guard.observe_changes(self.root, ["src/workflow-alias/ci.yml"])
        self.assertIn("src/workflow-alias/ci.yml", check["unsafe_paths"])
        self.assertFalse(check["clean"])

    def test_unreported_workflow_change_is_found_through_git(self):
        self.running()
        (self.root / "src" / "a.py").write_text("y\n", encoding="utf-8")
        workflows = self.root / ".github" / "workflows"
        workflows.mkdir(parents=True)
        (workflows / "ci.yml").write_text("on: push\n", encoding="utf-8")
        out = self.report_done(["src/a.py"])
        check = out["scope_report"]["file_check"]
        self.assertTrue(check["git_checked"])
        self.assertEqual(check["unreported_protected_changes"], [".github/workflows/ci.yml"])
        self.assertFalse(out["scope_report"]["allowed"])
        with self.assertRaises(ValueError):
            self.review()
        (workflows / "ci.yml").unlink()
        self.assertEqual(self.review()["status"], "REVIEW_ACCEPTED")

    def test_folder_that_is_not_a_git_worktree_cannot_be_accepted(self):
        if shutil.which("git") is None:
            self.skipTest("git unavailable")
        env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(self.root.parent))
        with mock.patch.dict(os.environ, env):
            self.running(git=False)
            self.assert_accept_refused_for_git("GIT_STATUS_FAILED")

    def test_missing_git_cannot_be_accepted(self):
        self.running()
        with mock.patch.object(orbit_write_guard.subprocess, "run",
                               side_effect=FileNotFoundError("git")):
            self.assert_accept_refused_for_git("GIT_UNAVAILABLE")

    def test_non_zero_git_exit_cannot_be_accepted(self):
        self.running()
        failed = subprocess.CompletedProcess(["git"], 128, b"", b"fatal")
        with mock.patch.object(orbit_write_guard.subprocess, "run", return_value=failed):
            self.assert_accept_refused_for_git("GIT_STATUS_FAILED")

    def test_git_timeout_cannot_be_accepted(self):
        self.running()
        with mock.patch.object(orbit_write_guard.subprocess, "run",
                               side_effect=subprocess.TimeoutExpired(["git"], 20)):
            self.assert_accept_refused_for_git("GIT_TIMEOUT")

    def test_oversized_git_output_cannot_be_accepted(self):
        self.running()
        with mock.patch.object(orbit_write_guard, "MAX_GIT_OUTPUT", 4):
            self.assert_accept_refused_for_git("GIT_OUTPUT_TOO_LARGE")

    def test_git_check_does_not_run_repository_fsmonitor(self):
        self.running()
        marker = Path(self.tmp.name) / "fsmonitor-ran"
        script = Path(self.tmp.name) / "fsmonitor.py"
        script.write_text("import pathlib\npathlib.Path(%r).write_text('x')\n" % str(marker),
                          encoding="utf-8")
        self.git("config", "core.fsmonitor", f"{sys.executable} {script}")
        files = orbit_write_guard.observe_changes(self.root, [])
        self.assertTrue(files["git_checked"])
        self.assertFalse(marker.exists())

    def test_edit_hook_still_makes_no_decision_on_error(self):
        broken = sqlite3.connect(":memory:")
        self.addCleanup(broken.close)
        payload = {"hook_event_name": "PreToolUse", "tool_name": "Write", "cwd": str(self.root),
                   "tool_input": {"file_path": str(self.root / "README.md")}}
        self.assertIsNone(orbit_write_guard_hook.decision(payload, broken))

    def test_scope_check_tool_includes_file_check(self):
        self.running()
        out = self.call("orbit_task_scope_check", task_key="alpha", changed_paths=["src/a.py"])
        self.assertTrue(out["allowed"])
        self.assertIn("file_check", out)


if __name__ == "__main__":
    unittest.main()
