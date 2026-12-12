"""Synthetic acceptance tests for the bounded multi-task mission supervisor."""
from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "source" / "runtime"))
sys.path.insert(0, str(ROOT / "scripts"))

import orbit_autopilot
import orbit_autopilot_mission as mission
import orbit_autopilot_runner as runner
import orbit_tasks


class Exited:
    pid = 987650
    returncode = 0
    def poll(self):
        return 0


def git(root, *args):
    result = subprocess.run(["git", "-C", str(root), *args],
                            stdin=subprocess.DEVNULL, capture_output=True)
    if result.returncode:
        raise AssertionError(result.stderr.decode(errors="replace")[-300:])
    return result.stdout


class MissionSupervisorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name, "repo").resolve()
        self.root.mkdir()
        git(self.root, "init", "-b", "feat/mission-test")
        git(self.root, "config", "user.email", "orbit-test@example.invalid")
        git(self.root, "config", "user.name", "Orbit Test")
        (self.root / "README.md").write_text("# Fixture\n")
        git(self.root, "add", "README.md")
        git(self.root, "commit", "-m", "fixture baseline")

        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        self.addCleanup(self.db.close)
        orbit_tasks.setup(self.db)
        orbit_autopilot.setup(self.db)
        runner.setup(self.db)
        mission.setup(self.db)
        self.project = "mission-fixture"
        self.mission = "three-task-delivery"
        self.codex = Path(self.tmp.name, "codex.exe")
        self.codex.write_text("fixture")

        tasks = [
            ("api", "Add the API implementation", ["src/api/"], []),
            ("docs", "Document the approved API", ["docs/"], ["api"]),
            ("smoke", "Add the API smoke test", ["tests/"], ["docs"]),
        ]
        for key, goal, paths, deps in tasks:
            result = orbit_tasks.plan(self.db, {
                "project": self.project, "task_key": key, "step": "IMPLEMENT",
                "role": "backend" if key == "api" else "writer",
                "goal": goal, "reason": "Bounded mission integration fixture",
                "write_paths": paths, "depends_on": deps, "confirm_write": True,
            }, self.root)
            self.assertEqual(result["status"], "PLANNED")

        self.charter_fields = {
            "mission_id": self.mission,
            "objective": "Complete a three-task synthetic delivery",
            "roadmap_ref": "docs/ROADMAP.md",
            "roadmap_revision": "fixture-r1",
            "branch": "feat/mission-test",
            "expires_at": (datetime.now(timezone.utc) + timedelta(days=2)).strftime(
                "%Y-%m-%dT%H:%M:%SZ"),
            "task_keys": ["api", "docs", "smoke"],
            "allowed_paths": ["src/api/", "docs/", "tests/"],
            "allowed_decisions": ["implementation_detail"],
            "max_attempts_per_task": 1,
        }
        preview = orbit_autopilot.charter(
            self.db, self.root, self.project,
            {**self.charter_fields, "action": "preview"})
        approved = orbit_autopilot.charter(
            self.db, self.root, self.project,
            {**self.charter_fields, "action": "activate",
             "expected_digest": preview["charter_digest"],
             "approval_reference": "fixture-approval-reference",
             "confirm_write": True})
        self.assertEqual(approved["status"], "CHARTER_RECORDED")

    def launch(self, work, prompt, logs, executable):
        if "Task: api" in prompt:
            target = work / "src" / "api" / "api.py"
            target.parent.mkdir(parents=True)
            target.write_text("def health():\n    return True\n")
        elif "Task: docs" in prompt:
            target = work / "docs" / "api.md"
            target.parent.mkdir(parents=True)
            target.write_text("# API\n\nThe health endpoint is available.\n")
        elif "Task: smoke" in prompt:
            target = work / "tests" / "test_api.py"
            target.parent.mkdir(parents=True)
            target.write_text("def test_health():\n    assert True\n")
        else:
            raise AssertionError("unexpected task prompt")
        (logs / "codex-events.jsonl").write_text(
            json.dumps({"type": "turn.completed"}) + "\n")
        return Exited()

    def reviewer_and_commit(self, mission_id=None, *, root=None, project=None):
        """Simulate a separate reviewer after inspecting the isolated diff."""
        mission_id = mission_id or self.mission
        root = root or self.root
        project = project or self.project
        job = runner._job(self.db, root, project, mission_id)
        self.assertEqual(job["state"], "REVIEW_REQUIRED")
        task = mission._task(self.db, root, project, job["task_key"])
        self.assertEqual(task["status"], "REPORTED_DONE")
        reviewed = orbit_tasks.review(self.db, {
            "project": project, "task_key": job["task_key"],
            "expected_revision": task["revision"], "verdict": "ACCEPT",
            "review_evidence": "Independent fixture review inspected the isolated diff and verified the expected files.",
            "confirm_write": True,
        }, root)
        self.assertEqual(reviewed["status"], "REVIEW_ACCEPTED")

        work = Path(job["workspace"])
        changed = json.loads(job["changed_paths"])
        for name in changed:
            source = work / name
            destination = root / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(source.read_bytes())
        git(root, "add", "--", *changed)
        git(root, "commit", "-m", "reviewed " + job["task_key"])

    def test_one_charter_approval_runs_three_tasks_with_review_gates(self):
        accepted = []

        def review_wait(_seconds):
            self.reviewer_and_commit()
            accepted.append(True)

        result = mission.run_mission(
            self.db, self.root, self.project, self.mission, 1,
            operator_confirmed=True, codex_path=str(self.codex),
            max_seconds=60, review_wait_seconds=5, poll_seconds=0.05,
            launch=self.launch, sleep=review_wait)
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(len(accepted), 3)
        self.assertEqual(result["completed_tasks"], 3)
        self.assertIsNone(runner._job(self.db, self.root, self.project, self.mission))
        self.assertEqual(git(self.root, "status", "--porcelain"), b"")
        self.assertTrue((self.root / "src/api/api.py").is_file())
        self.assertTrue((self.root / "docs/api.md").is_file())
        self.assertTrue((self.root / "tests/test_api.py").is_file())
        state = mission.status(self.db, self.root, self.project, self.mission)
        self.assertEqual(state["status"], "COMPLETED")
        self.assertFalse(state["worker_running_verified"])
        self.assertEqual(state["event_integrity_warnings"], 0)
        finished = [item for item in state["timeline"]
                    if item["event"] == "TASK_RUN_FINISHED"]
        self.assertEqual(len(finished), 3)
        self.assertTrue(all(item["payload"]["execution_adapter"] ==
                            "codex-cli-isolated-clone" for item in finished))
        self.assertTrue(all(item["payload"]["provider_id"] == "codex"
                            and item["payload"]["host_native"] is False
                            and item["payload"]["model_selection_verified"] is False
                            and item["payload"]["provider_usage_verified"] is False
                            for item in finished))

    def test_cold_resume_after_review_wait_timeout_continues_mission(self):
        first = mission.run_mission(
            self.db, self.root, self.project, self.mission, 1,
            operator_confirmed=True, codex_path=str(self.codex),
            max_seconds=2, review_wait_seconds=1, poll_seconds=0.05,
            launch=self.launch, sleep=lambda _seconds: None)
        # On failure, show the whole result: a resumed run that ends BLOCKED
        # names the failing gate (runner, task_report, handoff or scheduler).
        self.assertEqual(first["status"], "WAITING_REVIEW", first)
        self.reviewer_and_commit()

        second = mission.run_mission(
            self.db, self.root, self.project, self.mission, 1,
            operator_confirmed=True, codex_path=str(self.codex),
            max_seconds=30, review_wait_seconds=5, poll_seconds=0.05,
            launch=self.launch, sleep=lambda _seconds: self.reviewer_and_commit())
        self.assertEqual(second["status"], "COMPLETED", second)
        self.assertEqual(second["completed_tasks"], 3)

    def test_budget_expiring_during_worker_still_records_report(self):
        """Regression: a worker that uses up the whole time budget must not
        leave its finished run unrecorded (task PLANNED) while the mission
        says WAITING_REVIEW. Slow Windows CI runners hit this race."""
        import time as _time

        def slow_launch(work, prompt, logs, executable):
            _time.sleep(1.3)  # outlasts max_seconds=1 on every platform
            return self.launch(work, prompt, logs, executable)

        first = mission.run_mission(
            self.db, self.root, self.project, self.mission, 1,
            operator_confirmed=True, codex_path=str(self.codex),
            max_seconds=1, review_wait_seconds=30, poll_seconds=0.05,
            launch=slow_launch, sleep=lambda _seconds: None)
        self.assertEqual(first["status"], "WAITING_REVIEW")
        job = runner._job(self.db, self.root, self.project, self.mission)
        self.assertEqual(job["state"], "REVIEW_REQUIRED")
        task = mission._task(self.db, self.root, self.project, job["task_key"])
        self.assertEqual(task["status"], "REPORTED_DONE")
        events = [item["event"] for item in
                  mission.status(self.db, self.root, self.project, self.mission)["timeline"]]
        self.assertIn("TASK_REVIEW_REQUIRED", events)
        # The review gate is reachable straight away, and the mission resumes.
        self.reviewer_and_commit()
        second = mission.run_mission(
            self.db, self.root, self.project, self.mission, 1,
            operator_confirmed=True, codex_path=str(self.codex),
            max_seconds=30, review_wait_seconds=5, poll_seconds=0.05,
            launch=self.launch, sleep=lambda _seconds: self.reviewer_and_commit())
        self.assertEqual(second["status"], "COMPLETED")
        self.assertEqual(second["completed_tasks"], 3)

    def test_post_budget_pass_skips_auto_review_tests_and_model(self):
        """The extra pass after the budget only records the worker's report.
        It must not start the auto-review test command or reviewer model,
        which can run for many minutes past the mission budget."""
        import time as _time

        def slow_launch(work, prompt, logs, executable):
            _time.sleep(1.3)
            return self.launch(work, prompt, logs, executable)

        config = mock.Mock()
        config.public.return_value = {"test_command": ["fixture-tests"]}
        with mock.patch.object(mission.auto_review_mod, "review_task") as review:
            review.return_value = {"status": "AUTO_REVIEW_RECORDED"}
            first = mission.run_mission(
                self.db, self.root, self.project, self.mission, 1,
                operator_confirmed=True, codex_path=str(self.codex),
                max_seconds=1, review_wait_seconds=30, poll_seconds=0.05,
                launch=slow_launch, sleep=lambda _seconds: None,
                auto_review=config)
        review.assert_not_called()
        self.assertEqual(first["status"], "WAITING_REVIEW")
        job = runner._job(self.db, self.root, self.project, self.mission)
        task = mission._task(self.db, self.root, self.project, job["task_key"])
        self.assertEqual(task["status"], "REPORTED_DONE")

    def test_paused_run_without_charter_resume_events_fails_closed(self):
        first = mission.run_mission(
            self.db, self.root, self.project, self.mission, 1,
            operator_confirmed=True, codex_path=str(self.codex),
            max_seconds=2, review_wait_seconds=1, poll_seconds=0.05,
            launch=self.launch, sleep=lambda _seconds: None)
        self.assertEqual(first["status"], "WAITING_REVIEW")

        # Simulate an inconsistent/tampered supervisor checkpoint: the mission
        # charter is still ACTIVE and no PAUSE/RESUME events authorize adoption.
        self.db.execute("""UPDATE orbit_autopilot_mission_runs
            SET state='PAUSED' WHERE project=? AND project_root=? AND mission_id=?""",
            (self.project, str(self.root), self.mission))
        self.db.commit()
        second = mission.run_mission(
            self.db, self.root, self.project, self.mission, 1,
            operator_confirmed=True, codex_path=str(self.codex),
            max_seconds=5, review_wait_seconds=2, poll_seconds=0.05,
            launch=lambda *args: self.fail("unverified resume must not launch a worker"),
            sleep=lambda _seconds: None)
        self.assertEqual(second["status"], "RECOVERY_REQUIRED")
        self.assertEqual(mission._run(
            self.db, self.root, self.project, self.mission)["state"],
            "RECOVERY_REQUIRED")

    def test_status_alone_does_not_complete_mission_without_handoff(self):
        # Tasks marked accepted out-of-band, with no handoff recorded by a supervisor.
        with self.db:
            self.db.execute("UPDATE orbit_agent_tasks SET status='REVIEW_ACCEPTED' "
                            "WHERE project=? AND project_root=?", (self.project, str(self.root)))
        self.assertFalse(mission._all_accepted(
            self.db, self.root, self.project, self.mission, ["api", "docs", "smoke"]))
        result = mission.run_mission(
            self.db, self.root, self.project, self.mission, 1,
            operator_confirmed=True, codex_path=str(self.codex),
            max_seconds=5, review_wait_seconds=1, poll_seconds=0.05,
            launch=lambda *a: self.fail("no task is runnable"), sleep=lambda _s: None)
        self.assertNotEqual(result["status"], "COMPLETED")

    def test_rework_verdict_for_another_run_cannot_archive_this_run(self):
        first = mission.run_mission(
            self.db, self.root, self.project, self.mission, 1,
            operator_confirmed=True, codex_path=str(self.codex),
            max_seconds=5, review_wait_seconds=1, poll_seconds=0.05,
            launch=self.launch, sleep=lambda _seconds: None)
        self.assertEqual(first["status"], "WAITING_REVIEW")
        task = mission._task(self.db, self.root, self.project, "api")
        reviewed = orbit_tasks.review(self.db, {
            "project": self.project, "task_key": "api",
            "expected_revision": task["revision"], "verdict": "REWORK",
            "review_evidence": "Correct the API contract while staying inside src/api/.",
            "confirm_write": True}, self.root)
        self.assertEqual(reviewed["status"], "REWORK")
        # A later report from a different attempt is what the verdict now refers to.
        with self.db:
            self.db.execute("UPDATE orbit_agent_tasks SET note=note||'; LOCAL_CODEX_RUN_REPORTED:"
                            "0123456789abcdef0123456789abcdef' WHERE project=? AND task_key='api'",
                            (self.project,))
        held = runner.archive_rework(self.db, self.root, self.project, self.mission, 1,
                                     confirm_write=True)
        self.assertEqual(held["status"], "HOLD_REWORK_VERDICT_NOT_FOR_THIS_RUN")

    def test_worker_stop_ends_supervisor_without_replacement_launch(self):
        launches = []

        test = self

        class Live:
            pid = 987651
            returncode = None
            stopped = False
            def poll(self):
                if not self.stopped:
                    # Operator stops the running worker; the charter stays ACTIVE.
                    self.stopped = True
                    test.assertEqual(runner.stop(test.db, test.root, test.project,
                                                 test.mission)["status"], "STOP_REQUESTED")
                return None

        def launch(work, prompt, logs, executable):
            launches.append(prompt)
            return Live()

        with mock.patch.object(runner, "_terminate_child", return_value=True):
            result = mission.run_mission(
                self.db, self.root, self.project, self.mission, 1,
                operator_confirmed=True, codex_path=str(self.codex),
                max_seconds=30, review_wait_seconds=1, poll_seconds=0.05,
                launch=launch, sleep=lambda _s: None)
        self.assertEqual(result["status"], "PAUSED")
        self.assertEqual(len(launches), 1)

    def test_live_pause_resume_uses_recorded_charter_events(self):
        sleep_calls = 0

        def pause_resume_and_review(_seconds):
            nonlocal sleep_calls
            sleep_calls += 1
            if sleep_calls == 1:
                paused = orbit_autopilot.charter(self.db, self.root, self.project, {
                    "mission_id": self.mission, "action": "pause",
                    "expected_revision": 1, "confirm_write": True})
                self.assertEqual(paused["status"], "PAUSED")
            elif sleep_calls == 2:
                resume_args = {
                    "mission_id": self.mission, "action": "resume",
                    "expected_revision": 2, "reported_branch": "feat/mission-test",
                    "approval_reference": "live-resume-approval-reference",
                }
                preview = orbit_autopilot.charter(
                    self.db, self.root, self.project, resume_args)
                self.assertEqual(preview["status"], "PREVIEW_ONLY")
                resumed = orbit_autopilot.charter(self.db, self.root, self.project, {
                    **resume_args,
                    "expected_resume_digest": preview["resume_review_digest"],
                    "confirm_write": True})
                self.assertEqual(resumed["status"], "ACTIVE")
            else:
                self.reviewer_and_commit()

        result = mission.run_mission(
            self.db, self.root, self.project, self.mission, 1,
            operator_confirmed=True, codex_path=str(self.codex),
            max_seconds=60, review_wait_seconds=5, poll_seconds=0.05,
            launch=self.launch, sleep=pause_resume_and_review)
        self.assertEqual(result["status"], "COMPLETED")
        self.assertGreaterEqual(sleep_calls, 5)
        self.assertEqual(result["completed_tasks"], 3)

    def test_cold_pause_resume_revision_is_adopted_only_from_charter_events(self):
        first = mission.run_mission(
            self.db, self.root, self.project, self.mission, 1,
            operator_confirmed=True, codex_path=str(self.codex),
            max_seconds=2, review_wait_seconds=1, poll_seconds=0.05,
            launch=self.launch, sleep=lambda _seconds: None)
        self.assertEqual(first["status"], "WAITING_REVIEW")

        paused = orbit_autopilot.charter(self.db, self.root, self.project, {
            "mission_id": self.mission, "action": "pause",
            "expected_revision": 1, "confirm_write": True})
        self.assertEqual(paused["status"], "PAUSED")
        resume_args = {
            "mission_id": self.mission, "action": "resume",
            "expected_revision": 2, "reported_branch": "feat/mission-test",
            "approval_reference": "fresh-cold-resume-reference",
        }
        preview = orbit_autopilot.charter(
            self.db, self.root, self.project, resume_args)
        self.assertEqual(preview["status"], "PREVIEW_ONLY")
        resumed = orbit_autopilot.charter(self.db, self.root, self.project, {
            **resume_args, "expected_resume_digest": preview["resume_review_digest"],
            "confirm_write": True})
        self.assertEqual(resumed["status"], "ACTIVE")
        self.assertEqual(resumed["revision"], 3)

        self.reviewer_and_commit()
        second = mission.run_mission(
            self.db, self.root, self.project, self.mission, 3,
            operator_confirmed=True, codex_path=str(self.codex),
            max_seconds=30, review_wait_seconds=5, poll_seconds=0.05,
            launch=self.launch, sleep=lambda _seconds: self.reviewer_and_commit())
        self.assertEqual(second["status"], "COMPLETED")

    def test_tampered_runner_path_record_is_not_reported(self):
        result = runner.run_once(
            self.db, self.root, self.project, self.mission, 1,
            operator_confirmed=True, codex_path=str(self.codex),
            launch=self.launch)
        self.assertEqual(result["status"], "REVIEW_REQUIRED")
        self.db.execute("""UPDATE orbit_autopilot_runner_jobs
            SET changed_paths=? WHERE project=? AND project_root=? AND mission_id=?""",
            (json.dumps(["docs/forged.py"]), self.project,
             str(self.root), self.mission))
        self.db.commit()
        job = runner._job(self.db, self.root, self.project, self.mission)
        report = mission._record_local_report(
            self.db, self.root, self.project, job)
        self.assertEqual(report["status"], "HOLD_LOCAL_RUN_WORKSPACE_REVIEW")
        self.assertEqual(mission._task(
            self.db, self.root, self.project, "api")["status"], "PLANNED")

    def test_cli_mission_refuses_headless_approval(self):
        with tempfile.TemporaryDirectory() as folder:
            db_path = Path(folder, "orbit.sqlite3")
            disk = sqlite3.connect(db_path)
            self.db.backup(disk)
            disk.close()
            env = os.environ.copy()
            env["ORBIT_LOCAL_DB"] = str(db_path)
            script = ROOT / "scripts" / "orbit_autopilot_local.py"
            result = subprocess.run([
                sys.executable, str(script), "mission",
                "--project-root", str(self.root), "--project", self.project,
                "--mission-id", self.mission, "--revision", "1",
            ], input=b"", capture_output=True, env=env, timeout=15)
            self.assertEqual(result.returncode, 2)
            self.assertIn(b"interactive local terminal", result.stderr)
            check = sqlite3.connect(db_path)
            self.assertEqual(check.execute(
                "SELECT COUNT(*) FROM orbit_autopilot_mission_runs").fetchone()[0], 0)
            self.assertEqual(check.execute(
                "SELECT COUNT(*) FROM orbit_autopilot_runner_jobs").fetchone()[0], 0)
            check.close()

    def test_rework_stops_when_charter_attempt_limit_is_one(self):
        first = mission.run_mission(
            self.db, self.root, self.project, self.mission, 1,
            operator_confirmed=True, codex_path=str(self.codex),
            max_seconds=2, review_wait_seconds=1, poll_seconds=0.05,
            launch=self.launch, sleep=lambda _seconds: None)
        self.assertEqual(first["status"], "WAITING_REVIEW")
        job = runner._job(self.db, self.root, self.project, self.mission)
        task = mission._task(self.db, self.root, self.project, job["task_key"])
        reviewed = orbit_tasks.review(self.db, {
            "project": self.project, "task_key": job["task_key"],
            "expected_revision": task["revision"], "verdict": "REWORK",
            "review_evidence": "Reviewer-recorded feedback requires a new task plan.",
            "confirm_write": True,
        }, self.root)
        self.assertEqual(reviewed["status"], "REWORK")
        second = mission.run_mission(
            self.db, self.root, self.project, self.mission, 1,
            operator_confirmed=True, codex_path=str(self.codex),
            max_seconds=5, review_wait_seconds=2, poll_seconds=0.05,
            launch=lambda *args: self.fail("attempt limit must prevent another launch"))
        self.assertEqual(second["status"], "BLOCKED")
        self.assertEqual(second["block_reason"], "REWORK")
        self.assertEqual(second["completed_tasks"], 0)
        self.assertEqual(second["tasks"], [
            {"task_key": "api", "status": "REWORK", "depends_on": []},
            {"task_key": "docs", "status": "PLANNED", "depends_on": ["api"]},
            {"task_key": "smoke", "status": "PLANNED", "depends_on": ["docs"]},
        ])
        self.assertIsNone(runner._job(self.db, self.root, self.project, self.mission))
        history = self.db.execute(
            "SELECT review_verdict FROM orbit_autopilot_runner_history "
            "WHERE project=? AND project_root=? AND mission_id=?",
            (self.project, str(self.root), self.mission)).fetchall()
        self.assertEqual([row[0] for row in history], ["REWORK"])
        self.assertEqual(mission._task(
            self.db, self.root, self.project, "api")["status"], "REWORK")

    def test_attempt_exhaustion_continues_independent_dag_tasks_only(self):
        replan_mission = "dag-replan"
        replan_project = "dag-replan-fixture"
        replan_root = Path(self.tmp.name, "dag-replan-repo").resolve()
        replan_root.mkdir()
        git(replan_root, "init", "-b", "feat/mission-test")
        git(replan_root, "config", "user.email", "orbit-test@example.invalid")
        git(replan_root, "config", "user.name", "Orbit Test")
        (replan_root / "README.md").write_text("# DAG replan fixture\\n")
        git(replan_root, "add", "README.md")
        git(replan_root, "commit", "-m", "DAG replan baseline")
        tasks = [
            ("api", "Add the API implementation", ["src/api/"], []),
            ("docs", "Document the approved API", ["docs/"], []),
            ("smoke", "Add the API smoke test", ["tests/"], ["api"]),
        ]
        for key, goal, paths, deps in tasks:
            planned = orbit_tasks.plan(self.db, {
                "project": replan_project, "task_key": key, "step": "IMPLEMENT",
                "role": "backend" if key == "api" else "writer",
                "goal": goal, "reason": "Bounded DAG replan fixture",
                "write_paths": paths, "depends_on": deps, "confirm_write": True,
            }, replan_root)
            self.assertEqual(planned["status"], "PLANNED")
        fields = dict(self.charter_fields)
        fields.update({
            "mission_id": replan_mission,
            "objective": "Finish independent work while preserving a blocked dependency",
            "task_keys": ["api", "docs", "smoke"],
            "allowed_paths": ["src/api/", "docs/", "tests/"],
            "max_attempts_per_task": 1,
        })
        preview = orbit_autopilot.charter(
            self.db, replan_root, replan_project, {**fields, "action": "preview"})
        activated = orbit_autopilot.charter(
            self.db, replan_root, replan_project,
            {**fields, "action": "activate",
             "expected_digest": preview["charter_digest"],
             "approval_reference": "dag-replan-approval-reference",
             "confirm_write": True})
        self.assertEqual(activated["status"], "CHARTER_RECORDED")
        review_count = 0

        def review_wait(_seconds):
            nonlocal review_count
            job = runner._job(self.db, replan_root, replan_project, replan_mission)
            self.assertIsNotNone(job)
            task = mission._task(
                self.db, replan_root, replan_project, job["task_key"])
            if job["task_key"] == "api":
                result = orbit_tasks.review(self.db, {
                    "project": replan_project, "task_key": "api",
                    "expected_revision": task["revision"], "verdict": "REWORK",
                    "review_evidence": "Correct the API contract before its dependent smoke test can proceed.",
                    "confirm_write": True,
                }, replan_root)
                self.assertEqual(result["status"], "REWORK")
            elif job["task_key"] == "docs":
                self.reviewer_and_commit(
                    replan_mission, root=replan_root, project=replan_project)
            else:
                self.fail("A task depending on the unresolved API must not launch")
            review_count += 1

        result = mission.run_mission(
            self.db, replan_root, replan_project, replan_mission, 1,
            operator_confirmed=True, codex_path=str(self.codex),
            max_seconds=30, review_wait_seconds=5, poll_seconds=0.05,
            launch=self.launch, sleep=review_wait)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["block_reason"], "REWORK")
        self.assertEqual(result["completed_tasks"], 1)
        self.assertEqual(review_count, 2)
        statuses = {item["task_key"]: item["status"] for item in result["tasks"]}
        self.assertEqual(statuses, {
            "api": "REWORK", "docs": "REVIEW_ACCEPTED", "smoke": "PLANNED"})
        smoke = next(item for item in result["tasks"] if item["task_key"] == "smoke")
        self.assertEqual(smoke["depends_on"], ["api"])
        state = mission.status(self.db, replan_root, replan_project, replan_mission)
        events = [item["event"] for item in state["timeline"]]
        self.assertIn("TASK_RETRY_LIMIT_REACHED", events)
        self.assertIn("TASK_REVIEW_ACCEPTED", events)
        self.assertIn("MISSION_BLOCKED_BY_REWORK", events)
        blocked = next(item for item in state["timeline"]
                       if item["event"] == "MISSION_BLOCKED_BY_REWORK")
        self.assertFalse(blocked["payload"]["task_graph_changed"])
        self.assertEqual(blocked["payload"]["rework_tasks"], ["api"])

    def test_rework_retries_once_within_charter_and_preserves_scope(self):
        retry_mission = "bounded-rework"
        retry_project = "retry-fixture"
        retry_root = Path(self.tmp.name, "retry-repo").resolve()
        retry_root.mkdir()
        git(retry_root, "init", "-b", "feat/mission-test")
        git(retry_root, "config", "user.email", "orbit-test@example.invalid")
        git(retry_root, "config", "user.name", "Orbit Test")
        (retry_root / "README.md").write_text("# Retry fixture\\n")
        git(retry_root, "add", "README.md")
        git(retry_root, "commit", "-m", "retry fixture baseline")
        planned = orbit_tasks.plan(self.db, {
            "project": retry_project, "task_key": "api", "step": "IMPLEMENT",
            "role": "backend", "goal": "Add the API implementation",
            "reason": "Bounded reviewer-directed retry fixture",
            "write_paths": ["src/api/"], "depends_on": [],
            "confirm_write": True,
        }, retry_root)
        self.assertEqual(planned["status"], "PLANNED")
        fields = dict(self.charter_fields)
        fields.update({
            "mission_id": retry_mission,
            "objective": "Complete one API task with one bounded reviewer-directed retry",
            "branch": "feat/mission-test",
            "task_keys": ["api"],
            "allowed_paths": ["src/api/"],
            "max_attempts_per_task": 2,
        })
        preview = orbit_autopilot.charter(
            self.db, retry_root, retry_project, {**fields, "action": "preview"})
        activated = orbit_autopilot.charter(
            self.db, retry_root, retry_project,
            {**fields, "action": "activate",
             "expected_digest": preview["charter_digest"],
             "approval_reference": "bounded-rework-approval-reference",
             "confirm_write": True})
        self.assertEqual(activated["status"], "CHARTER_RECORDED")
        before = mission._task(self.db, retry_root, retry_project, "api")
        original_spec = (before["goal"], before["reason"],
                         before["write_paths"], before["depends_on"])
        prompts = []
        review_count = 0

        def launch(work, prompt, logs, executable):
            prompts.append(prompt)
            return self.launch(work, prompt, logs, executable)

        def review_wait(_seconds):
            nonlocal review_count
            job = runner._job(self.db, retry_root, retry_project, retry_mission)
            task = mission._task(self.db, retry_root, retry_project, job["task_key"])
            if review_count == 0:
                result = orbit_tasks.review(self.db, {
                    "project": retry_project, "task_key": job["task_key"],
                    "expected_revision": task["revision"], "verdict": "REWORK",
                    "review_evidence": "Correct the API response contract while staying inside src/api/.",
                    "confirm_write": True,
                }, retry_root)
                self.assertEqual(result["status"], "REWORK")
            else:
                self.reviewer_and_commit(
                    retry_mission, root=retry_root, project=retry_project)
            review_count += 1

        result = mission.run_mission(
            self.db, retry_root, retry_project, retry_mission, 1,
            operator_confirmed=True, codex_path=str(self.codex),
            max_seconds=30, review_wait_seconds=5, poll_seconds=0.05,
            launch=launch, sleep=review_wait)
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(review_count, 2)
        self.assertEqual(len(prompts), 2)
        self.assertIn("Correct the API response contract", prompts[1])
        self.assertIn("does not authorize any change to the approved goal", prompts[1])
        after = mission._task(self.db, retry_root, retry_project, "api")
        self.assertEqual((after["goal"], after["reason"],
                          after["write_paths"], after["depends_on"]), original_spec)
        history = self.db.execute(
            "SELECT review_verdict FROM orbit_autopilot_runner_history "
            "WHERE project=? AND project_root=? AND mission_id=? ORDER BY started_at",
            (retry_project, str(retry_root), retry_mission)).fetchall()
        self.assertEqual([row[0] for row in history], ["REWORK", "ACCEPT"])
        state = mission.status(self.db, retry_root, retry_project, retry_mission)
        requeued = [item for item in state["timeline"]
                    if item["event"] == "TASK_REWORK_REQUEUED"]
        self.assertEqual(len(requeued), 1)
        self.assertTrue(requeued[0]["payload"]["write_scope_unchanged"])
        self.assertTrue(requeued[0]["payload"]["task_spec_unchanged"])

    @unittest.skipIf(os.name == "nt", "POSIX allows non-UTF-8 path bytes")
    def test_mission_lock_accepts_non_utf8_project_path(self):
        raw = os.fsencode(self.root) + b"/bad\xff"
        try:
            os.mkdir(raw)
        except OSError:
            self.skipTest("Filesystem rejects non-UTF-8 names")
        with mission._mission_lock(os.fsdecode(raw), "p", "m") as lock:
            self.assertEqual(lock, mission.LOCK_ACQUIRED)

    def test_second_supervisor_is_held_by_exclusive_process_lock(self):
        with mission._mission_lock(self.root, self.project, self.mission) as lock:
            self.assertEqual(lock, mission.LOCK_ACQUIRED)
            result = mission.run_mission(
                self.db, self.root, self.project, self.mission, 1,
                operator_confirmed=True,
                launch=lambda *args: self.fail("concurrent worker must not launch"))
        self.assertEqual(result["status"], "HOLD_SUPERVISOR_ALREADY_RUNNING")
        self.assertIsNone(mission._run(self.db, self.root, self.project, self.mission))

    def test_event_metadata_tampering_is_detected(self):
        result = mission.run_mission(
            self.db, self.root, self.project, self.mission, 1,
            operator_confirmed=True, codex_path=str(self.codex),
            max_seconds=2, review_wait_seconds=1, poll_seconds=0.05,
            launch=self.launch, sleep=lambda _seconds: None)
        self.assertEqual(result["status"], "WAITING_REVIEW")
        event = dict(self.db.execute("""SELECT * FROM orbit_autopilot_mission_events
            ORDER BY event_id LIMIT 1""").fetchone())
        self.db.execute("""INSERT INTO orbit_autopilot_mission_events
            (run_id,project,project_root,mission_id,event_type,task_key,state,
             recorded_at,payload_json,payload_sha256,event_sha256)
            VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
            (event["run_id"], event["project"], event["project_root"],
             event["mission_id"], "FORGED_EVENT", event["task_key"],
             event["state"], event["recorded_at"], event["payload_json"],
             event["payload_sha256"], event["event_sha256"]))
        self.db.commit()
        report = mission.status(self.db, self.root, self.project, self.mission)
        self.assertEqual(report["event_integrity_warnings"], 1)
        self.assertEqual(report["timeline"][-1]["event"], "UNTRUSTED_EVENT")

    def test_no_mission_approval_never_launches(self):
        result = mission.run_mission(
            self.db, self.root, self.project, self.mission, 1,
            launch=lambda *args: self.fail("worker must not launch"))
        self.assertEqual(result["status"], "HOLD_LOCAL_OPERATOR_CONFIRMATION_REQUIRED")
        self.assertIsNone(mission._run(self.db, self.root, self.project, self.mission))

    def test_worker_output_is_not_auto_accepted(self):
        # Budget well above review_wait_seconds: a slow runner must reach the
        # review-wait return, not the process-budget return (also WAITING_REVIEW).
        result = mission.run_mission(
            self.db, self.root, self.project, self.mission, 1,
            operator_confirmed=True, codex_path=str(self.codex),
            max_seconds=30, review_wait_seconds=1, poll_seconds=0.05,
            launch=self.launch, sleep=lambda _seconds: None)
        self.assertEqual(result["status"], "WAITING_REVIEW")
        self.assertEqual(result.get("task_key"), "api")
        task = mission._task(self.db, self.root, self.project, "api")
        self.assertEqual(task["status"], "REPORTED_DONE")
        self.assertEqual(mission._task(self.db, self.root, self.project, "docs")["status"],
                         "PLANNED")
        self.assertEqual(runner._job(self.db, self.root, self.project, self.mission)["state"],
                         "REVIEW_REQUIRED")

    def test_event_ledger_is_append_only(self):
        mission.run_mission(
            self.db, self.root, self.project, self.mission, 1,
            operator_confirmed=True, codex_path=str(self.codex),
            max_seconds=2, review_wait_seconds=1, poll_seconds=0.05,
            launch=self.launch, sleep=lambda _seconds: None)
        with self.assertRaises(sqlite3.DatabaseError):
            self.db.execute("UPDATE orbit_autopilot_mission_events SET state='FORGED'")
        with self.assertRaises(sqlite3.DatabaseError):
            self.db.execute("DELETE FROM orbit_autopilot_mission_events")
        self.db.rollback()


if __name__ == "__main__":
    unittest.main()


class MissionAdapterSelectionTests(unittest.TestCase):
    def test_adapters_pass_their_provider_to_the_runner(self):
        context = mission.MissionTaskContext(
            project_root=Path("/p"), project="p", mission_id="m",
            mission_revision=1, task_key="t", max_seconds=60)
        for provider, adapter_id in (("claude", "claude-cli-isolated-clone"),
                                     ("antigravity", "antigravity-cli-isolated-clone")):
            adapter = mission.ADAPTERS[provider](codex_path="/bin/" + provider)
            self.assertEqual(adapter.adapter_id, adapter_id)
            with mock.patch.object(mission.runner, "run_once",
                                   return_value={"status": "X"}) as run:
                adapter.execute_task(None, context)
            self.assertEqual(run.call_args.kwargs["provider"], provider)
        self.assertEqual(set(mission.ADAPTERS), set(mission.runner.PROVIDERS))

    def test_unknown_provider_is_rejected_before_locking(self):
        with self.assertRaises(ValueError):
            mission.run_mission(None, Path("/p"), "p", "m", 1, provider="gemini")


@unittest.skipIf(os.name == "nt", "POSIX lock-directory adversarial checks")
class MissionLockDirectoryTests(unittest.TestCase):
    """Issue #189: the lock directory is pinned by descriptor and validated."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name).resolve()
        patcher = mock.patch.object(mission.tempfile, "gettempdir",
                                    return_value=str(self.base))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self.tmp.cleanup)
        self.folder = self.base / f"orbit-mission-locks-{os.geteuid()}"
        self.outside = self.base / "outside"
        self.outside.mkdir(mode=0o700)

    def lock_state(self):
        with mission._mission_lock(self.base, "p", "m") as lock:
            return lock

    def lock_name(self):
        with mission._mission_lock(self.base, "p", "m"):
            pass
        names = os.listdir(self.folder)
        self.assertEqual(len(names), 1)
        return names[0]

    def test_private_directory_is_created_and_lock_acquired(self):
        self.assertEqual(self.lock_state(), mission.LOCK_ACQUIRED)
        self.assertEqual(self.folder.stat().st_mode & 0o777, 0o700)

    def test_symlinked_temp_ancestor_fails_before_lock_directory_creation(self):
        real = self.outside / "inner"
        real.mkdir()
        alias = self.base / "alias"
        alias.symlink_to(self.outside, target_is_directory=True)
        with mock.patch.object(mission.tempfile, "gettempdir", return_value=str(alias / "inner")):
            self.assertEqual(self.lock_state(), mission.LOCK_UNSAFE)
        self.assertEqual(list(real.iterdir()), [])

    def test_shared_nonsticky_temp_ancestor_fails_before_mkdir(self):
        shared = self.base / "shared"
        shared.mkdir()
        shared.chmod(0o777)
        inner = shared / "inner"
        inner.mkdir()
        with mock.patch.object(mission.tempfile, "gettempdir", return_value=str(inner)):
            self.assertEqual(self.lock_state(), mission.LOCK_UNSAFE)
        self.assertEqual(list(inner.iterdir()), [])

    def test_symlinked_lock_directory_fails_closed(self):
        self.folder.symlink_to(self.outside, target_is_directory=True)
        self.assertEqual(self.lock_state(), mission.LOCK_UNSAFE)
        self.assertEqual(os.listdir(self.outside), [])

    def test_shared_permission_lock_directory_fails_closed(self):
        self.folder.mkdir(mode=0o700)
        os.chmod(self.folder, 0o777)
        self.assertEqual(self.lock_state(), mission.LOCK_UNSAFE)

    def test_symlinked_lock_file_fails_closed(self):
        name = self.lock_name()
        (self.folder / name).unlink()
        (self.folder / name).symlink_to(self.outside / "target")
        self.assertEqual(self.lock_state(), mission.LOCK_UNSAFE)
        self.assertFalse((self.outside / "target").exists())

    def test_hard_linked_lock_file_fails_closed(self):
        name = self.lock_name()
        os.link(self.folder / name, self.outside / "alias")
        self.assertEqual(self.lock_state(), mission.LOCK_UNSAFE)

    def test_parent_replacement_after_pinning_does_not_redirect(self):
        with mission._mission_lock(self.base, "p", "m") as lock:
            self.assertEqual(lock, mission.LOCK_ACQUIRED)
            self.folder.rename(self.base / "moved")
            self.folder.symlink_to(self.outside, target_is_directory=True)
        self.assertEqual(os.listdir(self.outside), [])
        self.assertEqual(len(os.listdir(self.base / "moved")), 1)

    def test_unsafe_lock_holds_supervisor_without_launch(self):
        self.folder.symlink_to(self.outside, target_is_directory=True)
        result = mission.run_mission(
            None, self.base, "p", "m", 1, operator_confirmed=True,
            launch=lambda *args: self.fail("unsafe lock must not launch"))
        self.assertEqual(result["status"], "HOLD_MISSION_LOCK_UNSAFE")
