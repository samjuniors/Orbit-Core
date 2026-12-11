"""Phase 4D: model-drafted plan -> one approval -> mission -> draft PR."""
from __future__ import annotations

import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "source" / "runtime"))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

import orbit_autopilot
import orbit_autopilot_mission as mission
import orbit_autopilot_planner as planner
import orbit_autopilot_review as review
import orbit_autopilot_runner as runner
import orbit_tasks
from test_autopilot_mission import Exited, git

GOAL = "Add a health endpoint to the API with a smoke test"
PLAN = {"tasks": [
    {"key": "api", "role": "backend", "goal": "Add health() returning True in src/api/api.py",
     "write_paths": ["src/api/"], "depends_on": []},
    {"key": "smoke", "role": "qa", "goal": "Add a pytest smoke test for health()",
     "write_paths": ["tests/"], "depends_on": ["api"]},
]}


def planned(_path, prompt, _cwd):
    assert GOAL in prompt and "untrusted" in prompt
    return "Plan below.\n```json\n" + json.dumps(PLAN) + "\n```"


def accept(_path, _prompt, _cwd):
    return "In scope.\nVERDICT: ACCEPT"


class ParseAndValidateTests(unittest.TestCase):
    def test_last_fenced_json_block_wins(self):
        text = '```json\n{"tasks": []}\n```\nrevised:\n```json\n{"tasks": [1]}\n```'
        self.assertEqual(planner.parse_plan(text), {"tasks": [1]})
        self.assertEqual(planner.parse_plan('{"tasks": []}'), {"tasks": []})
        for text in ("", None, "no plan", "```json\n[1]\n```"):
            self.assertIsNone(planner.parse_plan(text), text)

    def test_keys_are_prefixed_and_dependencies_mapped(self):
        tasks, allowed = planner.validate_plan(PLAN, "m1")
        self.assertEqual([t["task_key"] for t in tasks], ["m1-api", "m1-smoke"])
        self.assertEqual(tasks[1]["depends_on"], ["m1-api"])
        self.assertEqual(allowed, ["src/api/", "tests/"])

    def test_invalid_plans_are_refused(self):
        def task(**over):
            return dict({"key": "a", "role": "backend", "goal": "x" * 30,
                         "write_paths": ["src/"], "depends_on": []}, **over)
        bad = [
            {}, {"tasks": []}, {"tasks": [task()] * 13},
            {"tasks": [task(), task()]},                       # duplicate key
            {"tasks": [task(role="root")]},
            {"tasks": [task(goal="short")]},
            {"tasks": [task(write_paths=[])]},
            {"tasks": [task(write_paths=["../outside"])]},
            {"tasks": [task(write_paths=["/etc/passwd"])]},
            {"tasks": [task(depends_on=["missing"])]},
            {"tasks": [task(depends_on=["a"])]},               # self
            {"tasks": [task(key="a", depends_on=["b"]), task(key="b", depends_on=["a"])]},
        ]
        for body in bad:
            with self.assertRaises(ValueError, msg=json.dumps(body)[:120]):
                planner.validate_plan(body, "m1")
        with self.assertRaises(ValueError):
            planner.validate_plan({"tasks": [task()]}, "m" * 79)

    def test_draft_reports_unusable_planner_output(self):
        tasks, _, error = planner.draft_plan(Path("."), GOAL, "m1", "claude",
                                             call=lambda *a: "I would rather not.")
        self.assertIsNone(tasks)
        self.assertIn("no JSON plan", error)


class FactoryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.root = (self.tmp / "repo").resolve()
        self.root.mkdir()
        git(self.root, "init", "-b", "feat/factory-test")
        git(self.root, "config", "user.email", "orbit-test@example.invalid")
        git(self.root, "config", "user.name", "Orbit Test")
        (self.root / "README.md").write_text("# Fixture\n")
        git(self.root, "add", "README.md")
        git(self.root, "commit", "-m", "fixture baseline")
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        self.addCleanup(self.db.close)
        for module in (orbit_tasks, orbit_autopilot, runner, mission):
            module.setup(self.db)
        self.project, self.mission = "factory", "health"
        self.worker = self.tmp / "codex.exe"
        self.worker.write_text("fixture")

    def launch(self, work, prompt, logs, _executable):
        name = ("src/api/api.py", "def health():\n    return True\n") if "Task: health-api" in prompt \
            else ("tests/test_api.py", "def test_health():\n    assert True\n")
        (work / name[0]).parent.mkdir(parents=True, exist_ok=True)
        (work / name[0]).write_text(name[1])
        (logs / "codex-events.jsonl").write_text(json.dumps({"type": "turn.completed"}) + "\n")
        return Exited()

    def plan_and_activate(self):
        tasks, allowed, error = planner.draft_plan(self.root, GOAL, self.mission, "claude",
                                                   call=planned)
        self.assertIsNone(error)
        self.assertEqual(planner.preview_plan(self.db, self.root, self.project, self.mission,
                                              GOAL, tasks), [])
        self.assertEqual(orbit_tasks.read_tasks(self.db, {"project": self.project},
                                                self.root)["count"], 0)  # nothing before approval
        result = planner.apply_plan(self.db, self.root, self.project, self.mission, GOAL,
                                    "feat/factory-test", tasks, allowed, "test-operator approval")
        self.assertEqual(result["status"], "CHARTER_RECORDED")
        return result

    def test_goal_to_completed_mission_and_draft_pr(self):
        charter = self.plan_and_activate()
        self.assertEqual(charter["charter"]["objective"], GOAL)
        result = mission.run_mission(
            self.db, self.root, self.project, self.mission, charter["revision"],
            operator_confirmed=True, codex_path=str(self.worker), max_seconds=60,
            review_wait_seconds=5, poll_seconds=0.05, launch=self.launch,
            sleep=lambda _s: self.fail("must not wait for a human"),
            auto_review=review.AutoReviewConfig((sys.executable, "-c", "pass"), "claude"),
            review_call=accept)
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(result["completed_tasks"], 2)

        calls = []

        def run(command, **kwargs):
            calls.append(command)
            out = b"https://github.com/o/r/pull/7\n" if "pr" in command else b""
            return subprocess.CompletedProcess(command, 0, out, b"")

        published = planner.publish_draft_pr(self.db, self.root, self.project, self.mission,
                                             "main", gh_path="gh", run=run)
        self.assertEqual(published["status"], "DRAFT_PR_OPENED")
        self.assertEqual(published["url"], "https://github.com/o/r/pull/7")
        self.assertEqual(calls[0][-4:], ["push", "-u", "origin", "feat/factory-test"])
        self.assertNotIn("--force", calls[0])
        self.assertEqual(calls[1][:7], ["gh", "pr", "create", "--draft", "--base", "main",
                                        "--head"])
        self.assertNotIn("merge", " ".join(calls[1][:3]))

    def test_publish_refuses_unfinished_mission_and_bad_base(self):
        self.plan_and_activate()
        never = lambda *a, **k: self.fail("must not push")  # noqa: E731
        self.assertEqual(planner.publish_draft_pr(self.db, self.root, self.project,
                                                  self.mission, "main", run=never)["status"],
                         "HOLD_MISSION_NOT_COMPLETED")
        with unittest.mock.patch.object(mission, "status",
                                        return_value={"status": "COMPLETED"}):
            for base in (None, "feat/factory-test"):
                self.assertEqual(planner.publish_draft_pr(
                    self.db, self.root, self.project, self.mission, base,
                    run=never)["status"], "HOLD_PUBLISH_BASE_REQUIRED")
            git(self.root, "checkout", "-q", "-b", "feat/other")
            self.assertEqual(planner.publish_draft_pr(
                self.db, self.root, self.project, self.mission, "main",
                run=never)["status"], "HOLD_PUBLISH_WRONG_BRANCH")

    def test_preview_flags_conflicting_existing_task(self):
        tasks, _, _ = planner.draft_plan(self.root, GOAL, self.mission, "claude", call=planned)
        orbit_tasks.plan(self.db, {
            "project": self.project, "task_key": "health-api", "step": "IMPLEMENT",
            "role": "backend", "goal": "A different, older task specification",
            "reason": "Pre-existing task with the same key", "write_paths": ["src/"],
            "depends_on": [], "confirm_write": True}, self.root)
        problems = planner.preview_plan(self.db, self.root, self.project, self.mission,
                                        GOAL, tasks)
        self.assertEqual(problems, ["health-api: CONFLICT"])


class AutopilotSkillTests(unittest.TestCase):
    def test_skill_is_user_invoked_and_only_names_real_flags(self):
        import re
        skill = (ROOT / "source/claude-code/skills/autopilot/SKILL.md").read_text(encoding="utf-8")
        packaged = ROOT / "plugins/claude-code/orbit-core/skills/autopilot/SKILL.md"
        self.assertEqual(packaged.read_text(encoding="utf-8"), skill)
        self.assertIn("disable-model-invocation: true", skill)
        self.assertIn("do **not** run it yourself", skill)
        local = (ROOT / "scripts/orbit_autopilot_local.py").read_text(encoding="utf-8")
        for flag in set(re.findall(r"(--[a-z][a-z-]+)", skill)):
            self.assertIn('"' + flag + '"', local, flag)


if __name__ == "__main__":
    unittest.main()
