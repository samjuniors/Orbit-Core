"""Phase 2 local supervisor synthetic acceptance (no real models or host calls)."""
from __future__ import annotations

import contextlib
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "source" / "runtime"))
sys.path.insert(0, str(ROOT / "scripts"))

import orbit_autopilot
import orbit_autopilot_antigravity as agy
import orbit_autopilot_runner as runner
import orbit_tasks


class FakeExited:
    pid = 987654
    returncode = 0

    def poll(self):
        return 0


class FakeLive:
    pid = 987654
    returncode = None

    def poll(self):
        return None


def git(root, *params):
    result = subprocess.run(["git", "-C", str(root), *params], capture_output=True,
                            stdin=subprocess.DEVNULL, check=False)
    if result.returncode:
        raise AssertionError(result.stderr.decode(errors="replace")[-200:])
    return result.stdout


class AutopilotRunnerTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name, "approved-repository").resolve()
        self.root.mkdir()
        # Synthetic repository owned by this test, never a real project.
        git(self.root, "init", "-b", "feat/test-autopilot")
        git(self.root, "config", "user.email", "orbit-qa@example.invalid")
        git(self.root, "config", "user.name", "Orbit QA")
        (self.root / "README.md").write_text("# Synthetic approved project\n")
        git(self.root, "add", "README.md")
        git(self.root, "commit", "-m", "Synthetic baseline")
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        self.addCleanup(self.db.close)
        orbit_tasks.setup(self.db)
        orbit_autopilot.setup(self.db)
        runner.setup(self.db)
        self.project = "autopilot-test"
        self.mission = "approved-roadmap"
        self.fake_executable = Path(folder.name, "fake-codex-executable")
        self.fake_executable.write_text("not executed")
        plan = orbit_tasks.plan(self.db, {
            "project": self.project, "task_key": "api", "step": "IMPLEMENT",
            "role": "backend", "goal": "Add a minimal reviewed API source file to this fixture",
            "reason": "Deliver a contained and independently testable change",
            "write_paths": ["src/api/"], "depends_on": [],
            "confirm_write": True,
        }, self.root)
        self.assertEqual(plan["status"], "PLANNED")
        followup = orbit_tasks.plan(self.db, {
            "project": self.project, "task_key": "docs", "step": "IMPLEMENT",
            "role": "writer", "goal": "Document the reviewed API in the fixture after it passes review",
            "reason": "Demonstrate approval-bound sequential milestone progression",
            "write_paths": ["docs/"], "depends_on": ["api"],
            "confirm_write": True,
        }, self.root)
        self.assertEqual(followup["status"], "PLANNED")
        self.fields = {
            "mission_id": self.mission,
            "objective": "Implement one safe approved task in the synthetic roadmap",
            "roadmap_ref": "docs/ROADMAP.md",
            "roadmap_revision": "approved-rev-synthetic",
            "branch": "feat/test-autopilot",
            "expires_at": (datetime.now(timezone.utc)+timedelta(days=2)).
                strftime("%Y-%m-%dT%H:%M:%SZ"),
            "task_keys": ["api", "docs"],
            "allowed_paths": ["src/api/", "docs/"],
            "allowed_decisions": ["implementation_detail"],
            "max_attempts_per_task": 1,
        }
        digest = orbit_autopilot.charter(
            self.db, self.root, self.project,
            {**self.fields, "action": "preview"})["charter_digest"]
        approved = orbit_autopilot.charter(
            self.db, self.root, self.project,
            {**self.fields, "action": "activate", "expected_digest": digest,
             "approval_reference": "test-operator-claim-not-authenticated",
             "confirm_write": True})
        self.assertEqual(approved["status"], "CHARTER_RECORDED")

    def preview(self, rev=1):
        return runner.preview(self.db, self.root, self.project, self.mission, rev)

    def job(self):
        return runner._job(self.db, self.root, self.project, self.mission)

    def invoke(self, launch, **kwargs):
        return runner.run_once(
            self.db, self.root, self.project, self.mission, 1,
            operator_confirmed=True, codex_path=str(self.fake_executable),
            launch=launch, **kwargs)

    @staticmethod
    def launch_success(work, prompt, logs, executable):
        assert "Task: api" in prompt
        assert executable
        target = work / "src" / "api"
        target.mkdir(parents=True, exist_ok=True)
        (target / "api.py").write_text("def health(): return True\n")
        (logs / "codex-events.jsonl").write_text(
            json.dumps({"type": "thread.started", "thread_id": "fake"})
            + "\n" + json.dumps({"type": "turn.completed"})
            + "\n")
        return FakeExited()

    @staticmethod
    def launch_denied(work, prompt, logs, executable):
        (logs / "codex-events.jsonl").write_text(
            json.dumps({"type": "turn.completed"}) + "\n"
            + json.dumps({"type": "turn.failed", "error": {"message": "denied"}}) + "\n")
        return FakeExited()

    @staticmethod
    def launch_rogue(work, prompt, logs, executable):
        (work / "not-approved.py").write_text("print('should be blocked')\n")
        (logs / "codex-events.jsonl").write_text(json.dumps({"type": "turn.completed"})+"\n")
        return FakeExited()

    def test_preview_exact_branch_clean_and_nonmutating(self):
        before = self.db.total_changes
        p = self.preview()
        self.assertEqual(p["status"], "READY_FOR_LOCAL_OPERATOR_REVIEW")
        self.assertEqual(p["task_key"], "api")
        self.assertEqual(p["source_branch_verified"], "feat/test-autopilot")
        self.assertEqual(p["source_head_verified"], os.fsdecode(git(self.root, "rev-parse", "HEAD")).strip())
        self.assertEqual(p["max_tasks_per_run"], 1)
        self.assertFalse(p["execution_started"])
        self.assertEqual(self.db.total_changes, before)

    def test_daily_local_launch_limit_is_workspace_scoped_across_missions(self):
        day = runner._now()[:10]
        insert = """INSERT INTO orbit_autopilot_runner_history
          (run_id,project,project_root,mission_id,task_key,source_head,
           reviewed_source_head,workspace,changed_paths,review_evidence,
           handoff_at,started_at)
          VALUES(?,?,?,?,?,?,?,?,?,?,?,?)"""
        def add_run(key, root, started, handed):
            self.db.execute(insert, (
                key, "synthetic-other-project", str(root), "other-mission",
                "other-task", "old-git-head", "new-git-head", "fixture-path",
                '["src/api/change.py"]', "caller-reported-reviewed fixture",
                handed, started))
        # Other roots and previous UTC days must not spend this root's budget.
        add_run("foreign-root", self.root.parent / "other", day + "T02:00:00+00:00",
                day + "T03:00:00+00:00")
        add_run("previous-day", self.root, "2020-01-01T02:00:00+00:00",
                "2020-01-01T03:00:00+00:00")
        self.db.commit()
        self.assertEqual(self.preview()["local_launch_budget"]["used"], 0)
        for index in range(runner.MAX_LOCAL_LAUNCHES_PER_UTC_DAY - 1):
            add_run("same-day-" + str(index), self.root,
                    day + "T02:00:00+00:00", day + "T03:00:00+00:00")
        self.db.commit()
        remaining = self.preview()
        self.assertEqual(remaining["status"], "READY_FOR_LOCAL_OPERATOR_REVIEW")
        self.assertEqual(remaining["local_launch_budget"]["used"],
                         runner.MAX_LOCAL_LAUNCHES_PER_UTC_DAY - 1)
        # Legacy history without stored start day is charged conservatively on
        # the day of handoff instead of dropping the run from the quota.
        add_run("legacy-row", self.root, "", day + "T07:00:00+00:00")
        self.db.commit()
        before = self.db.total_changes
        blocked = self.preview()
        self.assertEqual(blocked["status"], "HOLD_DAILY_LOCAL_LAUNCH_BUDGET")
        self.assertEqual(blocked["local_launch_budget"]["used"],
                         runner.MAX_LOCAL_LAUNCHES_PER_UTC_DAY)
        self.assertFalse(blocked["local_launch_budget"]["model_tokens_or_cost_measured"])
        self.assertEqual(self.db.total_changes, before)
        self.assertIsNone(self.job())

    def test_legacy_runner_history_schema_migrates_without_erasing_rows(self):
        legacy = sqlite3.connect(":memory:")
        self.addCleanup(legacy.close)
        legacy.execute("""CREATE TABLE orbit_autopilot_runner_history (
            run_id TEXT PRIMARY KEY, project TEXT NOT NULL,
            project_root TEXT NOT NULL, mission_id TEXT NOT NULL,
            task_key TEXT NOT NULL, source_head TEXT NOT NULL,
            reviewed_source_head TEXT NOT NULL, workspace TEXT NOT NULL,
            changed_paths TEXT NOT NULL, review_evidence TEXT NOT NULL,
            handoff_at TEXT NOT NULL)""")
        day = runner._now()[:10]
        legacy.execute("""INSERT INTO orbit_autopilot_runner_history
            (run_id,project,project_root,mission_id,task_key,source_head,
             reviewed_source_head,workspace,changed_paths,review_evidence,handoff_at)
             VALUES(?,?,?,?,?,?,?,?,?,?,?)""", (
            "previous", self.project, str(self.root), self.mission, "api",
            "old", "new", "synthetic-workspace", "[]",
            "Previously recorded and reviewed test evidence", day + "T03:00:00+00:00"))
        legacy.commit()
        runner.setup(legacy)
        cols = {row[1] for row in legacy.execute(
            "PRAGMA table_info(orbit_autopilot_runner_history)")}
        self.assertIn("started_at", cols)
        self.assertEqual(legacy.execute(
            "SELECT started_at FROM orbit_autopilot_runner_history "
            "WHERE run_id='previous'").fetchone()[0], "")
        self.assertEqual(runner._local_launch_budget(legacy, self.root)["used"], 1)

    def test_daily_budget_counts_incomplete_local_runner_jobs(self):
        plan = self.preview()
        token = runner._claim(self.db, self.root, self.project, self.mission, plan)
        self.assertTrue(token)
        self.assertEqual(runner._local_launch_budget(self.db, self.root)["used"], 1)
        self.assertEqual(self.preview()["status"],
                         "HOLD_RECONCILE_POSSIBLE_HOST_PROCESS")

    def test_no_operator_confirmation_never_claims_or_launches(self):
        result = runner.run_once(
            self.db, self.root, self.project, self.mission, 1,
            codex_path=str(self.fake_executable),
            launch=lambda *args: self.fail("launch must not run"))
        self.assertEqual(result["status"], "HOLD_LOCAL_OPERATOR_CONFIRMATION_REQUIRED")
        self.assertIsNone(self.job())

    def test_missing_codex_binary_holds_without_run(self):
        result = runner.run_once(
            self.db, self.root, self.project, self.mission, 1,
            operator_confirmed=True,
            codex_path=str(self.root / "not-present"))
        self.assertEqual(result["status"], "HOLD_CODEX_CLI_NOT_AVAILABLE")
        self.assertIsNone(self.job())

    def test_one_successful_isolated_task_stops_for_independent_review(self):
        result = self.invoke(self.launch_success)
        self.assertEqual(result["status"], "REVIEW_REQUIRED")
        self.assertEqual(result["changed_paths"], ["src/api/api.py"])
        self.assertFalse(result["task_accepted"])
        self.assertFalse(result["tests_independently_verified"])
        self.assertFalse(result["release_authorized"])
        self.assertEqual(self.job()["state"], "REVIEW_REQUIRED")
        self.assertEqual(git(self.root, "status", "--porcelain"), b"")
        self.assertFalse((self.root / "src/api/api.py").exists())
        self.assertTrue((Path(result["workspace"]) / "src/api/api.py").is_file())
        self.assertEqual(self.preview()["status"], "HOLD_REVIEW_PREVIOUS_RUN")

    def test_stop_during_change_review_is_not_overwritten(self):
        real_review = runner._review_changes

        def review_then_stop(*args, **kwargs):
            outcome = real_review(*args, **kwargs)
            # Stop lands after the last _needs_stop() check, during review.
            self.assertEqual(runner.stop(self.db, self.root, self.project,
                                         self.mission)["status"], "STOP_REQUESTED")
            return outcome

        with patch.object(runner, "_review_changes", review_then_stop):
            result = self.invoke(self.launch_success)
        self.assertEqual(result["status"], "STOPPED")
        self.assertEqual(self.job()["state"], "STOPPED")

    def test_rework_feedback_is_not_given_to_a_different_task(self):
        never = lambda *a: self.fail("feedback for another task must not launch")
        other = self.invoke(never, rework_feedback="fix docs", expected_task_key="docs")
        self.assertEqual(other["status"], "HOLD_TASK_SELECTION_CHANGED")
        stale = self.invoke(never, rework_feedback="fix api", expected_task_key="api",
                            expected_task_revision=999)
        self.assertEqual(stale["status"], "HOLD_TASK_SELECTION_CHANGED")
        self.assertIsNone(self.job())

    def test_caller_claimed_host_denial_cannot_pass_completed_event(self):
        self.assertEqual(self.invoke(self.launch_denied)["status"], "BLOCKED")
        self.assertEqual(self.job()["state"], "BLOCKED")
        self.assertEqual(self.preview()["status"], "HOLD_PREVIOUS_RUN")

    def test_ignored_worker_outputs_are_still_scope_checked(self):
        def launch(work, prompt, logs, executable):
            process = self.launch_success(work, prompt, logs, executable)
            # The output is explicitly ignored by Git but remains an actual
            # worker-created file outside the chartered writable paths.
            with (work / ".git/info/exclude").open("a", encoding="utf-8") as fh:
                fh.write("\ngenerated/\n")
            generated = work / "generated"
            generated.mkdir()
            (generated / "hidden.txt").write_text("unreviewed fixture output")
            self.assertNotIn(b"generated/hidden.txt",
                git(work, "ls-files", "--others", "--exclude-standard", "-z"))
            return process
        result = self.invoke(launch)
        self.assertEqual(result["status"], "HOLD_OUT_OF_SCOPE_CHANGES", result)
        self.assertIn("generated/hidden.txt", result["changed_paths"])
        self.assertEqual(self.job()["state"], "BLOCKED")
        self.assertFalse((self.root / "generated").exists())

    def test_worker_git_commit_cannot_hide_changed_files(self):
        def launch(work, prompt, logs, executable):
            process = self.launch_success(work, prompt, logs, executable)
            git(work, "add", "src/api/api.py")
            git(work, "-c", "user.name=Test", "-c", "user.email=qa@example.invalid",
                "commit", "-m", "worker must not commit")
            return process
        result = self.invoke(launch)
        self.assertEqual(result["status"], "HOLD_ISOLATED_GIT_HEAD_DRIFT")
        self.assertEqual(self.job()["state"], "BLOCKED")
        self.assertFalse((self.root / "src/api/api.py").exists())

    def test_worker_added_git_remote_does_not_pass_review(self):
        def launch(work, prompt, logs, executable):
            process = self.launch_success(work, prompt, logs, executable)
            git(work, "remote", "add", "origin", "https://example.invalid/blocked.git")
            return process
        result = self.invoke(launch)
        self.assertEqual(result["status"], "HOLD_ISOLATED_GIT_REMOTE_ADDED")
        self.assertEqual(self.job()["state"], "BLOCKED")

    def test_in_scope_tracked_deletion_is_not_auto_reviewable(self):
        old = self.root / "src/api/previous.py"
        old.parent.mkdir(parents=True)
        old.write_text("preserve historical source\\n")
        git(self.root, "add", "src/api/previous.py")
        git(self.root, "commit", "-m", "Fixture tracked file for deletion test")
        def launch(work, prompt, logs, executable):
            result = self.launch_success(work, prompt, logs, executable)
            (work / "src/api/previous.py").unlink()
            return result
        result = self.invoke(launch)
        self.assertEqual(result["status"], "HOLD_UNSAFE_CHANGED_FILE", result)
        self.assertEqual(self.job()["state"], "BLOCKED")
        self.assertTrue(old.is_file())

    def test_in_scope_symlink_cannot_alias_another_file(self):
        def launch(work, prompt, logs, executable):
            result = self.launch_success(work, prompt, logs, executable)
            target = work / "src/api/symlink.py"
            try:
                target.symlink_to(work / "README.md")
            except (OSError, NotImplementedError) as exc:
                self.skipTest("Host forbids disposable symlink creation: " + str(exc))
            return result
        result = self.invoke(launch)
        self.assertEqual(result["status"], "HOLD_UNSAFE_CHANGED_FILE")
        self.assertEqual(self.job()["state"], "BLOCKED")

    def test_in_scope_hardlink_cannot_alias_another_file(self):
        def launch(work, prompt, logs, executable):
            result = self.launch_success(work, prompt, logs, executable)
            try:
                os.link(work / "README.md", work / "src/api/linked.py")
            except (OSError, NotImplementedError) as exc:
                self.skipTest("Host forbids disposable hardlink creation: " + str(exc))
            return result
        result = self.invoke(launch)
        self.assertEqual(result["status"], "HOLD_UNSAFE_CHANGED_HARDLINK")
        self.assertEqual(self.job()["state"], "BLOCKED")

    def test_out_of_scope_code_never_autoreviewed_or_applied(self):
        result = self.invoke(self.launch_rogue)
        self.assertEqual(result["status"], "HOLD_OUT_OF_SCOPE_CHANGES")
        self.assertEqual(self.job()["state"], "BLOCKED")
        self.assertEqual(result["changed_paths"], ["not-approved.py"])
        self.assertFalse((self.root / "not-approved.py").exists())

    def test_dirty_source_and_wrong_branch_hold_without_claim(self):
        (self.root / "do-not-touch.txt").write_text("owner data")
        self.assertEqual(self.preview()["status"], "HOLD_UNCLEAN_OR_INVALID_GIT")
        self.assertIsNone(self.job())
        (self.root / "do-not-touch.txt").unlink()
        git(self.root, "checkout", "-b", "feat/different-branch")
        self.assertEqual(self.preview()["status"], "HOLD_BRANCH_MISMATCH")
        self.assertIsNone(self.job())

    def test_paused_charter_and_stale_revision_hold(self):
        self.assertEqual(self.preview(4)["status"], "HOLD_STALE_REVISION")
        paused = orbit_autopilot.charter(self.db, self.root, self.project, {
            "action": "pause", "mission_id": self.mission,
            "expected_revision": 1, "confirm_write": True})
        self.assertEqual(paused["status"], "PAUSED")
        self.assertEqual(self.preview(2)["status"], "HOLD_MISSION_INACTIVE")
        self.assertIsNone(self.job())

    def test_expired_charter_holds(self):
        with patch.object(orbit_autopilot, "utc_now",
                          return_value=datetime.now(timezone.utc)+timedelta(days=5)):
            self.assertEqual(self.preview()["status"], "HOLD_MISSION_INACTIVE")

    def test_stale_active_job_blocks_relaunch_and_requests_reconciliation(self):
        p = self.preview()
        token = runner._claim(self.db, self.root, self.project, self.mission, p)
        self.assertIsNotNone(token)
        self.assertEqual(self.preview()["status"],
                         "HOLD_RECONCILE_POSSIBLE_HOST_PROCESS")
        self.assertEqual(runner.stop(self.db, self.root, self.project, self.mission)["status"],
                         "STOP_REQUESTED")
        self.assertEqual(self.job()["state"], "STOP_REQUESTED")
        self.assertFalse(runner._heartbeat(self.db, self.root,
                                            self.project, self.mission, token))
        self.assertEqual(self.job()["state"], "STOP_REQUESTED")
        self.assertEqual(self.preview()["status"],
                         "HOLD_RECONCILE_POSSIBLE_HOST_PROCESS")

    def test_concurrent_claim_does_not_overwrite_first_run(self):
        p = self.preview()
        first = runner._claim(self.db, self.root, self.project, self.mission, p)
        self.assertTrue(first)
        self.assertIsNone(runner._claim(self.db, self.root, self.project, self.mission, p))
        self.assertEqual(self.job()["run_id"], first)

    def test_stop_of_absent_or_reviewed_job_does_not_kill_pid(self):
        self.assertEqual(runner.stop(self.db, self.root, self.project, self.mission)["status"],
                         "NO_RUN")
        self.invoke(self.launch_success)
        with patch.object(runner, "_terminate_child",
                          side_effect=AssertionError("must not kill arbitrary saved PID")):
            result = runner.stop(self.db, self.root, self.project, self.mission)
        self.assertEqual(result["status"], "NO_RUNNING_ATTACHED_WORKER")

    def test_stop_during_launch_never_clears_request_and_terminates(self):
        def launch(work, prompt, logs, executable):
            r = runner.stop(self.db, self.root, self.project, self.mission)
            self.assertEqual(r["status"], "STOP_REQUESTED")
            return FakeLive()
        with patch.object(runner, "_terminate_child", return_value=True) as kill:
            result = self.invoke(launch)
        self.assertEqual(result["status"], "STOPPED")
        self.assertEqual(self.job()["state"], "STOPPED")
        self.assertTrue(kill.called)

    def test_pause_then_fast_resume_stops_live_worker_before_next_poll(self):
        """Restoring ACTIVE must not revive the old revision's host process."""
        def launch(work, prompt, logs, executable):
            self.assertFalse(runner._needs_stop(
                self.db, self.root, self.project, self.mission, self.job()["run_id"]))
            paused = orbit_autopilot.charter(self.db, self.root, self.project, {
                "action": "pause", "mission_id": self.mission,
                "expected_revision": 1, "confirm_write": True})
            self.assertEqual(paused["status"], "PAUSED")
            # The real resume path requires a separate exact-state review
            # digest and reported branch; neither authenticates host consent.
            preview = orbit_autopilot.charter(self.db, self.root, self.project, {
                "action": "resume", "mission_id": self.mission,
                "expected_revision": 2, "reported_branch": "feat/test-autopilot",
                "approval_reference": "new-operator-review-is-still-caller-claimed"})
            self.assertEqual(preview["status"], "PREVIEW_ONLY")
            resumed = orbit_autopilot.charter(self.db, self.root, self.project, {
                "action": "resume", "mission_id": self.mission,
                "expected_revision": 2, "reported_branch": "feat/test-autopilot",
                "expected_resume_digest": preview["resume_review_digest"],
                "confirm_write": True,
                "approval_reference": "new-operator-review-is-still-caller-claimed"})
            self.assertEqual(resumed["status"], "ACTIVE")
            self.assertEqual(resumed["revision"], 3)
            self.assertTrue(runner._needs_stop(
                self.db, self.root, self.project, self.mission, self.job()["run_id"]))
            return FakeLive()

        with patch.object(runner, "_terminate_child", return_value=True) as kill:
            result = self.invoke(launch)
        self.assertEqual(result["status"], "STOPPED")
        self.assertEqual(self.job()["state"], "STOPPED")
        self.assertTrue(kill.called)
        self.assertEqual(self.preview(3)["status"], "HOLD_PREVIOUS_RUN")

    def test_pause_then_fast_resume_rejects_completed_turn_before_review(self):
        """An exiting worker is not accepted after its charter revision changed."""
        def launch(work, prompt, logs, executable):
            process = self.launch_success(work, prompt, logs, executable)
            paused = orbit_autopilot.charter(self.db, self.root, self.project, {
                "action": "pause", "mission_id": self.mission,
                "expected_revision": 1, "confirm_write": True})
            self.assertEqual(paused["status"], "PAUSED")
            # The real resume path requires a separate exact-state review
            # digest and reported branch; neither authenticates host consent.
            preview = orbit_autopilot.charter(self.db, self.root, self.project, {
                "action": "resume", "mission_id": self.mission,
                "expected_revision": 2, "reported_branch": "feat/test-autopilot",
                "approval_reference": "new-operator-review-is-still-caller-claimed"})
            self.assertEqual(preview["status"], "PREVIEW_ONLY")
            resumed = orbit_autopilot.charter(self.db, self.root, self.project, {
                "action": "resume", "mission_id": self.mission,
                "expected_revision": 2, "reported_branch": "feat/test-autopilot",
                "expected_resume_digest": preview["resume_review_digest"],
                "confirm_write": True,
                "approval_reference": "new-operator-review-is-still-caller-claimed"})
            self.assertEqual(resumed["status"], "ACTIVE")
            return process

        result = self.invoke(launch)
        self.assertEqual(result["status"], "STOPPED")
        self.assertEqual(self.job()["state"], "STOPPED")
        self.assertEqual(runner.advance_reviewed(
            self.db, self.root, self.project, self.mission, 3)["status"],
            "HOLD_NO_REVIEWED_RUN")

    def test_turn_output_malformed_or_denied_fails_closed(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "events.jsonl")
            for body in (
                "not JSON",
                json.dumps({"type": "turn.completed", "denied_actions": [1]}),
                json.dumps({"type": "turn.failed"}),
                json.dumps({"type": "item.failed", "item": {"type": "mcp_tool_call"}}),
                json.dumps({"type": "item.completed", "item": {"type": "command_execution", "exit_code": 1}})
                  + "\n" + json.dumps({"type": "turn.completed"}),
                json.dumps({"type": "item.completed", "item": {"type": "command_execution", "status": "denied"}})
                  + "\n" + json.dumps({"type": "turn.completed"}),
                json.dumps({"type": "thread.started"}),
            ):
                path.write_text(body+"\n")
                self.assertFalse(runner._completed(path), body)
            path.write_text(json.dumps({"type": "turn.completed"}) + "\n")
            self.assertTrue(runner._completed(path))

    def test_approved_timeout_bound(self):
        with self.assertRaises(ValueError):
            self.invoke(self.launch_success, max_seconds=runner.MAX_SECONDS+1)
        self.assertIsNone(self.job())

    def test_real_codex_invocation_flags_never_bypass_host_policy(self):
        with tempfile.TemporaryDirectory() as folder:
            work = Path(folder, "work")
            work.mkdir()
            logdir = Path(folder)
            with patch.object(runner.subprocess, "Popen") as spawn:
                spawn.return_value = FakeExited()
                runner._codex_process(work, "Read-only fixture task", logdir, "codex")
                argv = spawn.call_args.args[0]
            self.assertEqual(argv[:4], ["codex", "--ask-for-approval", "never", "exec"])
            self.assertIn("workspace-write", argv)
            self.assertIn("--ephemeral", argv)
            self.assertIn("--ask-for-approval", argv)
            self.assertEqual(argv[argv.index("--ask-for-approval")+1], "never")
            self.assertNotIn("--dangerously-bypass-approvals-and-sandbox", argv)
            self.assertNotIn("danger-full-access", argv)
            self.assertFalse((logdir / "codex-events.jsonl").read_bytes())
            self.assertTrue((logdir / "codex-stderr.log").is_file())

    def test_claude_worker_flags_are_edit_only_and_never_bypass(self):
        with tempfile.TemporaryDirectory() as folder:
            work = Path(folder, "work")
            work.mkdir()
            logdir = Path(folder)
            with patch.object(runner.subprocess, "Popen") as spawn:
                spawn.return_value = FakeExited()
                runner._claude_process(work, "Fixture task", logdir, "claude")
                argv = spawn.call_args.args[0]
            self.assertEqual(argv[:3], ["claude", "-p", "Fixture task"])
            self.assertEqual(argv[argv.index("--permission-mode")+1], "acceptEdits")
            self.assertEqual(argv[argv.index("--permission-prompts")+1], "none")
            self.assertNotIn("Bash", argv[argv.index("--allowedTools")+1].split(","))
            self.assertIn("Bash", argv[argv.index("--disallowedTools")+1].split(","))
            self.assertIn("--strict-mcp-config", argv)
            self.assertEqual(argv[argv.index("--setting-sources")+1], "user")
            self.assertNotIn("bypassPermissions", argv)
            self.assertNotIn("--dangerously-skip-permissions", argv)
            self.assertTrue((logdir / "claude-events.jsonl").is_file())

    def test_claude_result_must_be_single_clean_success(self):
        ok = {"type": "result", "subtype": "success", "is_error": False,
              "permission_denials": []}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "events.jsonl")
            for body in (
                "not JSON",
                json.dumps({"type": "assistant"}),
                json.dumps({**ok, "is_error": True}),
                json.dumps({**ok, "subtype": "error_max_turns"}),
                json.dumps({**ok, "permission_denials": [{"tool_name": "Bash"}]}),
                json.dumps(ok) + "\n" + json.dumps(ok),
            ):
                path.write_text(body + "\n")
                self.assertFalse(runner._claude_completed(path), body)
            path.write_text(json.dumps({"type": "system"}) + "\n" + json.dumps(ok) + "\n")
            self.assertTrue(runner._claude_completed(path))

    def test_claude_provider_runs_through_same_scope_review(self):
        def launch(work, prompt, logs, executable):
            target = work / "src" / "api"
            target.mkdir(parents=True, exist_ok=True)
            (target / "api.py").write_text("def health(): return True\n")
            (logs / "claude-events.jsonl").write_text(json.dumps(
                {"type": "result", "subtype": "success", "is_error": False,
                 "permission_denials": []}) + "\n")
            return FakeExited()
        result = self.invoke(launch, provider="claude")
        self.assertEqual(result["status"], "REVIEW_REQUIRED")
        self.assertEqual(result["changed_paths"], ["src/api/api.py"])
        self.assertFalse(result["task_accepted"])

    def test_antigravity_worker_flags_are_edit_only_sandboxed_and_never_bypass(self):
        with tempfile.TemporaryDirectory() as folder:
            work = Path(folder, "work")
            work.mkdir()
            logdir = Path(folder)
            with patch.object(agy, "_platform_hold", return_value=None), \
                    patch.object(agy, "_settings_hold", return_value=None), \
                    patch.object(agy, "_shared_config_hold", return_value=None), \
                    patch.object(agy, "_project_hold", return_value=None), \
                    patch.object(agy.subprocess, "Popen") as spawn:
                spawn.return_value = FakeExited()
                agy._antigravity_process(work, "Fixture task", logdir, "agy")
                argv = spawn.call_args.args[0]
                self.assertEqual(spawn.call_args.kwargs["cwd"], str(work))
            self.assertEqual(argv, ["agy", "-p", "Fixture task", "--output-format", "json",
                                    "--mode", "accept-edits", "--sandbox",
                                    "--settings", '{"toolPermission":"request-review"}',
                                    "--project", "default-cli-project"])
            # Session-only pin: every unapproved terminal command needs review, which
            # headless agy denies. proceed-in-sandbox is never requested (#219 live probe).
            self.assertEqual(json.loads(argv[argv.index("--settings") + 1]),
                             {"toolPermission": "request-review"})
            for unsafe in ("--dangerously-skip-permissions", "--yolo", "always-proceed",
                           "auto", "proceed-in-sandbox"):
                self.assertNotIn(unsafe, " ".join(argv))
            self.assertTrue((logdir / "antigravity-events.jsonl").is_file())

    def test_antigravity_refuses_before_logs_or_spawn_when_sandbox_unsafe(self):
        for hold in ({"_platform_hold": "HOLD_ANTIGRAVITY_SANDBOX_UNAVAILABLE: x",
                      "_settings_hold": None, "_shared_config_hold": None,
                      "_project_hold": None},
                     {"_platform_hold": None,
                      "_settings_hold": "HOLD_ANTIGRAVITY_TOOL_PERMISSION_TOO_BROAD: x",
                      "_shared_config_hold": None, "_project_hold": None},
                     {"_platform_hold": None, "_settings_hold": None,
                      "_shared_config_hold": "HOLD_ANTIGRAVITY_ALLOW_RULES_PRESENT: x",
                      "_project_hold": None},
                     {"_platform_hold": None, "_settings_hold": None,
                      "_shared_config_hold": None,
                      "_project_hold": "HOLD_ANTIGRAVITY_ALLOW_RULES_PRESENT: x"}):
            with tempfile.TemporaryDirectory() as folder, \
                    patch.object(agy, "_platform_hold", return_value=hold["_platform_hold"]), \
                    patch.object(agy, "_settings_hold", return_value=hold["_settings_hold"]), \
                    patch.object(agy, "_shared_config_hold",
                                 return_value=hold["_shared_config_hold"]), \
                    patch.object(agy, "_project_hold", return_value=hold["_project_hold"]), \
                    patch.object(agy.subprocess, "Popen") as spawn:
                with self.assertRaisesRegex(RuntimeError, "^HOLD_ANTIGRAVITY_"):
                    agy._antigravity_process(Path(folder), "Fixture task", Path(folder), "agy")
                spawn.assert_not_called()
                self.assertEqual(list(Path(folder).iterdir()), [])

    def test_antigravity_settings_must_not_allow_unsandboxed_commands(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "settings.json")
            self.assertIsNone(agy._settings_hold(path))  # absent: agy default request-review
            for body in ({}, {"toolPermission": "request-review"},
                         {"toolPermission": "proceed-in-sandbox"}, {"toolPermission": "strict"},
                         {"toolPermission": "proceed-in-sandbox", "permissions": {"allow": []}}):
                path.write_text(json.dumps(body))
                self.assertIsNone(agy._settings_hold(path), body)
            for body, reason in (
                    (json.dumps({"toolPermission": "always-proceed"}), "TOO_BROAD"),
                    (json.dumps({"toolPermission": "anything-new"}), "TOO_BROAD"),
                    (json.dumps({"permissions": {"allow": ["run_command(*)"]}}), "ALLOW_RULES"),
                    (json.dumps({"permissions": ["run_command(*)"]}), "UNREADABLE"),
                    (json.dumps(["toolPermission"]), "UNREADABLE"),
                    (json.dumps({"nonWorkspaceFileAccessPolicy": "AGENT_SETTING_POLICY_ALLOW"}),
                     "NON_WORKSPACE_ACCESS_ALLOWED"),
                    ("{not json", "UNREADABLE")):
                path.write_text(body)
                before = path.read_bytes()
                self.assertIn(reason, agy._settings_hold(path) or "", body)
                self.assertEqual(path.read_bytes(), before)  # never rewritten

    def test_antigravity_shared_config_grants_and_outside_access_are_refused(self):
        # Shape of ~/.gemini/config/config.json seen on a live Windows host (#219).
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "config.json")
            self.assertIsNone(agy._shared_config_hold(path))  # absent
            for body in ({}, {"plugins": {}}, {"userSettings": {}},
                         {"userSettings": {"globalPermissionGrants": {"allow": []},
                                           "toolPermission": "strict",
                                           "nonWorkspaceFileAccessPolicy":
                                               "AGENT_SETTING_POLICY_REQUEST_REVIEW"}}):
                path.write_text(json.dumps(body))
                self.assertIsNone(agy._shared_config_hold(path), body)
            for body, reason in (
                    (json.dumps({"userSettings": {"globalPermissionGrants": {
                        "allow": ["command(npx)", "execute_url(localhost)"]}}}), "ALLOW_RULES"),
                    (json.dumps({"userSettings": {"toolPermission": "always-proceed"}}),
                     "TOO_BROAD"),
                    (json.dumps({"userSettings": {
                        "nonWorkspaceFileAccessPolicy": "AGENT_SETTING_POLICY_ALLOW"}}),
                     "NON_WORKSPACE_ACCESS_ALLOWED"),
                    (json.dumps({"userSettings": {"nonWorkspaceFileAccessPolicy": 1}}),
                     "NON_WORKSPACE_ACCESS_ALLOWED"),
                    (json.dumps({"userSettings": {"globalPermissionGrants": ["command(*)"]}}),
                     "UNREADABLE"),
                    (json.dumps({"userSettings": {"globalPermissionGrants": {"allow": "x"}}}),
                     "UNREADABLE"),
                    (json.dumps({"userSettings": []}), "UNREADABLE"),
                    ("{not json", "UNREADABLE")):
                path.write_text(body)
                before = path.read_bytes()
                self.assertIn(reason, agy._shared_config_hold(path) or "", body)
                self.assertEqual(path.read_bytes(), before)  # never rewritten

    def test_antigravity_cli_project_grants_are_refused(self):
        # Shapes of ~/.gemini/config/projects/*.json seen on a live Windows host (#219,
        # Codex review on #224): each project keeps its own permissionGrants layer.
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "default-cli-project.json")
            self.assertIsNone(agy._project_hold(path))  # absent: not created yet, no grants
            for body in ({"id": "default-cli-project", "name": "CLI Project",
                          "projectResources": {}},
                         {"permissionGrants": {"v2Migrated": True}, "settings": {}},
                         {"permissionGrants": {"permissionGrants": {}, "v2Migrated": True},
                          "settings": {"artifactReviewMode": "x",
                                       "toolPermission": "proceed-in-sandbox"}}):
                path.write_text(json.dumps(body))
                self.assertIsNone(agy._project_hold(path), body)
            for body, reason in (
                    (json.dumps({"permissionGrants": {"permissionGrants": {
                        "allow": ["command(git)"]}}}), "ALLOW_RULES"),
                    (json.dumps({"permissionGrants": {"permissionGrants": {"x": {}}}}),
                     "ALLOW_RULES"),
                    (json.dumps({"permissionGrants": {"allow": []}}), "ALLOW_RULES"),
                    (json.dumps({"permissionGrants": {"v2Migrated": "yes"}}), "ALLOW_RULES"),
                    (json.dumps({"settings": {"toolPermission": "always-proceed"}}),
                     "TOO_BROAD"),
                    (json.dumps({"settings": {
                        "nonWorkspaceFileAccessPolicy": "AGENT_SETTING_POLICY_ALLOW"}}),
                     "NON_WORKSPACE_ACCESS_ALLOWED"),
                    (json.dumps({"permissionGrants": ["command(*)"]}), "UNREADABLE"),
                    (json.dumps({"settings": []}), "UNREADABLE"),
                    (json.dumps([]), "UNREADABLE"),
                    ("{not json", "UNREADABLE")):
                path.write_text(body)
                before = path.read_bytes()
                self.assertIn(reason, agy._project_hold(path) or "", body)
                self.assertEqual(path.read_bytes(), before)  # never rewritten
        self.assertEqual(agy.PROJECT_CONFIG_PATH.name, agy.CLI_PROJECT_ID + ".json")

    def test_antigravity_malformed_tool_permission_holds_instead_of_raising(self):
        # Codex review on #224: an unhashable value raised TypeError after the job was claimed.
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "settings.json")
            for hold, shape in ((agy._settings_hold, lambda v: {"toolPermission": v}),
                                (agy._shared_config_hold,
                                 lambda v: {"userSettings": {"toolPermission": v}}),
                                (agy._project_hold, lambda v: {"settings": {"toolPermission": v}})):
                for value in (["request-review"], {"x": 1}, 1, None):
                    with self.subTest(hold=hold.__name__, value=value):
                        path.write_text(json.dumps(shape(value)))
                        self.assertIn("TOO_BROAD", hold(path) or "")

    def test_antigravity_unknown_outside_workspace_policy_fails_closed(self):
        # Only the value seen live as "require review" passes; anything else holds in
        # every settings file agy reads, so a new or renamed enum can never fail open.
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "settings.json")
            checks = ((agy._settings_hold, lambda v: {"nonWorkspaceFileAccessPolicy": v}),
                      (agy._shared_config_hold,
                       lambda v: {"userSettings": {"nonWorkspaceFileAccessPolicy": v}}),
                      (agy._project_hold,
                       lambda v: {"settings": {"nonWorkspaceFileAccessPolicy": v}}))
            for hold, shape in checks:
                path.write_text(json.dumps(shape("AGENT_SETTING_POLICY_REQUEST_REVIEW")))
                self.assertIsNone(hold(path), hold.__name__)
                for value in ("AGENT_SETTING_POLICY_ALWAYS_PROCEED",
                              "AGENT_SETTING_POLICY_AUTO_APPROVE",
                              "AGENT_SETTING_POLICY_UNSPECIFIED", "PERMIT", "", 1,
                              ["AGENT_SETTING_POLICY_REQUEST_REVIEW"]):
                    with self.subTest(hold=hold.__name__, value=value):
                        path.write_text(json.dumps(shape(value)))
                        self.assertIn("NON_WORKSPACE_ACCESS_ALLOWED", hold(path) or "")

    def test_antigravity_fails_closed_where_os_sandbox_is_unavailable_or_unknown(self):
        with tempfile.TemporaryDirectory() as folder:
            proc = Path(folder)
            (proc / "user").mkdir()
            (proc / "kernel").mkdir()
            hold = agy._platform_hold
            self.assertIn("UNAVAILABLE", hold("win32", windows_build=22631))
            self.assertIn("UNAVAILABLE", hold("win32", windows_build=20348))
            self.assertIn("VERSION_UNVERIFIED", hold("win32", windows_build=26100,
                                                       windows_ubr=9105))
            self.assertIsNone(hold("win32", windows_build=26100, windows_ubr=9106))
            self.assertIn("VERSION_UNVERIFIED", hold("win32", windows_build=26200, windows_ubr=9105))
            self.assertIsNone(hold("win32", windows_build=26200, windows_ubr=9106))
            self.assertIsNone(hold("win32", windows_build=26300))
            # Stub the registry so the host's real UBR (e.g. a Windows CI runner) cannot leak in.
            class Registry:
                HKEY_LOCAL_MACHINE = object()

                def __init__(self, ubr):
                    self.ubr = ubr

                def OpenKey(self, *_):
                    if self.ubr is None:
                        raise OSError("registry unreadable")
                    return contextlib.nullcontext()

                def QueryValueEx(self, _key, _name):
                    return self.ubr, 4

            with patch.object(agy, "winreg", Registry(None), create=True):
                self.assertIn("VERSION_UNVERIFIED", hold("win32", windows_build=26100))
            with patch.object(agy, "winreg", Registry(9105), create=True):
                self.assertIn("VERSION_UNVERIFIED", hold("win32", windows_build=26100))
            with patch.object(agy, "winreg", Registry(9106), create=True):
                self.assertIsNone(hold("win32", windows_build=26100))
            self.assertIn("UNAVAILABLE", hold("darwin", sandbox_exec=proc / "missing"))
            self.assertIn("UNVERIFIED", hold("linux", proc_sys=proc))
            (proc / "user" / "max_user_namespaces").write_text("0\n")
            self.assertIn("UNAVAILABLE", hold("linux", proc_sys=proc))
            (proc / "user" / "max_user_namespaces").write_text("63000\n")
            (proc / "kernel" / "unprivileged_userns_clone").write_text("0\n")
            self.assertIn("UNAVAILABLE", hold("linux", proc_sys=proc))
            (proc / "kernel" / "unprivileged_userns_clone").write_text("1\n")
            self.assertIsNone(hold("linux", proc_sys=proc))
            (proc / "user" / "max_user_namespaces").unlink()
            (proc / "kernel" / "unprivileged_userns_clone").unlink()
            self.assertIn("UNVERIFIED", hold("linux", proc_sys=proc))
            self.assertIn("UNAVAILABLE", hold("freebsd14"))

    def test_antigravity_sandbox_refusal_blocks_the_run_without_a_worker(self):
        with patch.object(agy, "_platform_hold",
                          return_value="HOLD_ANTIGRAVITY_SANDBOX_UNAVAILABLE: test"), \
                patch.object(agy, "_antigravity_command") as command:
            result = self.invoke(agy._antigravity_process, provider="antigravity")
        command.assert_not_called()  # built only immediately before Popen
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("HOLD_ANTIGRAVITY_SANDBOX_UNAVAILABLE", result["reason"])
        self.assertEqual(self.job()["state"], "BLOCKED")

    def test_antigravity_result_needs_success_and_no_denials(self):
        ok = {"status": "SUCCESS", "denied_actions": []}
        # Envelopes recorded from live agy 1.5.25 on Windows (#219): a clean run omits
        # denied_actions; a denied terminal command lists it while status stays SUCCESS.
        live_clean = {"conversation_id": "c", "status": "SUCCESS", "response": "done",
                      "duration_seconds": 17.1, "num_turns": 1, "usage": {}}
        live_denied = {**live_clean, "response": "",
                       "denied_actions": [{"action": "command", "display_name": "Bash"}]}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "events.json")
            for body in ("not JSON", "[]", json.dumps({"denied_actions": []}),
                         json.dumps({**ok, "status": "ERROR"}),
                         json.dumps({**live_clean, "status": "ERROR"}),
                         json.dumps({**ok, "denied_actions": ["run_command"]}),
                         json.dumps({**ok, "denied_actions": None}),
                         json.dumps({**ok, "denied_actions": ""}),
                         json.dumps({**ok, "denied_actions": {}}),
                         json.dumps(live_denied)):
                path.write_text(body)
                self.assertFalse(agy._antigravity_completed(path), body)
            for body in (ok, live_clean):
                path.write_text(json.dumps(body, indent=2))
                self.assertTrue(agy._antigravity_completed(path), body)

    def test_antigravity_provider_runs_through_same_scope_review(self):
        def launch(work, prompt, logs, executable):
            target = work / "src" / "api"
            target.mkdir(parents=True, exist_ok=True)
            (target / "api.py").write_text("def health(): return True\n")
            (logs / "antigravity-events.jsonl").write_text(
                json.dumps({"status": "SUCCESS", "denied_actions": []}))
            return FakeExited()
        result = self.invoke(launch, provider="antigravity")
        self.assertEqual(result["status"], "REVIEW_REQUIRED")
        self.assertEqual(result["changed_paths"], ["src/api/api.py"])

    def test_unknown_provider_is_rejected(self):
        with self.assertRaises(ValueError):
            self.invoke(self.launch_success, provider="gemini")
        self.assertIsNone(self.job())

    def test_runner_status_never_attests_os_liveness(self):
        self.assertEqual(runner._public(None)["status"], "NO_RUN")
        self.invoke(self.launch_success)
        status = runner._public(self.job())
        self.assertFalse(status["worker_running_verified"])
        self.assertTrue(status["worker_pid_recorded"])

    def test_changed_git_commit_between_preview_and_claim_is_rejected(self):
        first = self.preview()
        (self.root / "README.md").write_text("# Changed after operator reviewed\n")
        git(self.root, "add", "README.md")
        git(self.root, "commit", "-m", "Synthetic post-review drift")
        self.assertEqual(self.preview()["status"], "READY_FOR_LOCAL_OPERATOR_REVIEW")
        self.assertIsNone(runner._claim(
            self.db, self.root, self.project, self.mission, first))
        self.assertIsNone(self.job())

    def test_public_cli_refuses_headless_run_without_launching_codex(self):
        with tempfile.TemporaryDirectory() as folder:
            dbpath = Path(folder, "qa.sqlite3")
            external = sqlite3.connect(str(dbpath))
            try:
                self.db.backup(external)
            finally:
                external.close()
            cli = ROOT / "scripts" / "orbit_autopilot_local.py"
            command = [
                sys.executable, str(cli), "run",
                "--project-root", str(self.root),
                "--project", self.project, "--mission-id", self.mission,
                "--revision", "1", "--local-db", str(dbpath),
            ]
            outcome = subprocess.run(
                command, stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                timeout=20, check=False)
            self.assertEqual(outcome.returncode, 2,
                             outcome.stderr.decode(errors="replace")[-2000:])
            self.assertIn(b"interactive local terminal", outcome.stderr)
            self.assertEqual(git(self.root, "status", "--porcelain"), b"")

    def test_public_cli_status_reports_and_exits_zero(self):
        with tempfile.TemporaryDirectory() as folder:
            dbpath = Path(folder, "qa.sqlite3")
            external = sqlite3.connect(str(dbpath))
            try:
                self.db.backup(external)
            finally:
                external.close()
            cli = ROOT / "scripts" / "orbit_autopilot_local.py"
            outcome = subprocess.run(
                [sys.executable, str(cli), "status", "--project-root", str(self.root),
                 "--project", self.project, "--mission-id", self.mission,
                 "--local-db", str(dbpath)],
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                timeout=20, check=False)
            self.assertEqual(outcome.returncode, 0,
                             outcome.stderr.decode(errors="replace")[-2000:])
            self.assertEqual(json.loads(outcome.stdout)["status"], "STATUS_REPORTED")

    def test_clone_separate_clean_git_and_existing_files_unchanged(self):
        isolated = runner._clone_local(self.root)
        self.assertNotEqual(isolated, self.root)
        self.assertEqual(runner._source_branch(isolated), "feat/test-autopilot")
        self.assertEqual(git(isolated, "remote"), b"")
        self.assertEqual(git(isolated, "rev-parse", "HEAD"),
                         git(self.root, "rev-parse", "HEAD"))
        self.assertEqual((isolated / "README.md").read_bytes(),
                         (self.root / "README.md").read_bytes())
        self.assertEqual(git(self.root, "status", "--porcelain"), b"")


    def review_fixture_as_accepted(self, result, *, same_content=True):
        # Synthetic external reviewer and source integration, not a model claim.
        target = self.root / "src" / "api"
        target.mkdir(parents=True, exist_ok=True)
        source = Path(result["workspace"]) / "src" / "api" / "api.py"
        value = source.read_bytes() if same_content else b"not the worker's source\n"
        (target / "api.py").write_bytes(value)
        git(self.root, "add", "src/api/api.py")
        git(self.root, "commit", "-m", "Synthetic reviewer source integration")
        self.db.execute(
            """UPDATE orbit_agent_tasks
               SET status='REVIEW_ACCEPTED', revision=revision+1,
                   review_evidence='Synthetic reviewer independently ran fixture QA'
               WHERE project=? AND project_root=? AND task_key='api'""",
            (self.project, str(self.root)))
        self.db.commit()

    def test_review_handoff_enables_next_task_only_after_matching_commit(self):
        result = self.invoke(self.launch_success)
        self.assertEqual(runner.advance_reviewed(
            self.db, self.root, self.project, self.mission, 1)["status"],
            "HOLD_REVIEWED_SOURCE_NOT_COMMITTED")
        self.review_fixture_as_accepted(result)
        before = self.db.total_changes
        ready = runner.advance_reviewed(self.db, self.root, self.project, self.mission, 1)
        self.assertEqual(ready["status"], "REVIEW_HANDOFF_READY")
        self.assertEqual(self.db.total_changes, before)
        recorded = runner.advance_reviewed(
            self.db, self.root, self.project, self.mission, 1, confirm_write=True)
        self.assertEqual(recorded["status"], "REVIEW_HANDOFF_RECORDED")
        self.assertFalse(recorded["next_worker_started"])
        self.assertIsNone(self.job())
        history = self.db.execute(
            "SELECT * FROM orbit_autopilot_runner_history WHERE run_id=?",
            (result.get("run_id", ready["run_id"]),)).fetchone()
        self.assertIsNotNone(history)
        next_plan = self.preview()
        self.assertEqual(next_plan["status"], "READY_FOR_LOCAL_OPERATOR_REVIEW")
        self.assertEqual(next_plan["task_key"], "docs")
        self.assertFalse(next_plan["execution_started"])

    def test_handoff_rejects_unreviewed_or_mismatched_source(self):
        result = self.invoke(self.launch_success)
        self.review_fixture_as_accepted(result, same_content=False)
        response = runner.advance_reviewed(
            self.db, self.root, self.project, self.mission, 1, confirm_write=True)
        self.assertEqual(response["status"], "HOLD_REVIEWED_SOURCE_MISMATCH")
        self.assertEqual(self.job()["state"], "REVIEW_REQUIRED")
        self.assertEqual(self.db.execute(
            "SELECT count(*) FROM orbit_autopilot_runner_history").fetchone()[0], 0)

    def test_handoff_requires_ledger_acceptance_not_a_claim(self):
        result = self.invoke(self.launch_success)
        target = self.root / "src" / "api"
        target.mkdir(parents=True)
        (target / "api.py").write_bytes(
            (Path(result["workspace"]) / "src/api/api.py").read_bytes())
        git(self.root, "add", "src/api/api.py")
        git(self.root, "commit", "-m", "Synthetic source integration without review")
        response = runner.advance_reviewed(
            self.db, self.root, self.project, self.mission, 1, confirm_write=True)
        self.assertEqual(response["status"], "HOLD_INDEPENDENT_REVIEW_REQUIRED")
        self.assertIsNotNone(self.job())

    def test_handoff_noninteractive_apply_never_consumes_review(self):
        result = self.invoke(self.launch_success)
        self.review_fixture_as_accepted(result)
        with tempfile.TemporaryDirectory() as folder:
            dbpath = Path(folder, "synthetic-db.sqlite3")
            out = sqlite3.connect(str(dbpath))
            try:
                self.db.backup(out)
            finally:
                out.close()
            cli = ROOT / "scripts" / "orbit_autopilot_local.py"
            response = subprocess.run(
                [sys.executable, str(cli), "review-handoff", "--apply",
                 "--project-root", str(self.root), "--project", self.project,
                 "--mission-id", self.mission, "--revision", "1",
                 "--local-db", str(dbpath)],
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, timeout=20, check=False)
            self.assertEqual(response.returncode, 2)
            self.assertIn(b"interactive local terminal", response.stderr)
        self.assertIsNotNone(self.job())

    def test_handoff_refuses_stopped_or_failed_previous_run(self):
        self.assertEqual(runner.advance_reviewed(
            self.db, self.root, self.project, self.mission, 1)["status"],
            "HOLD_NO_REVIEWED_RUN")
        self.invoke(self.launch_denied)
        self.assertEqual(runner.advance_reviewed(
            self.db, self.root, self.project, self.mission, 1)["status"],
            "HOLD_NO_REVIEWED_RUN")


if __name__ == "__main__":
    unittest.main()
