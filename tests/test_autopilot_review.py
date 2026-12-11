"""Phase 4C: Orbit-run tests, model reviewer and feature-branch auto-commit."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "source" / "runtime"))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

import orbit_autopilot_mission as mission
import orbit_autopilot_review as review
import orbit_autopilot_runner as runner
import test_autopilot_mission as fixture
from test_autopilot_mission import git

PASS = (sys.executable, "-c", "raise SystemExit(0)")
FAIL = (sys.executable, "-c", "raise SystemExit(3)")


def accept(_path, prompt, _cwd):
    assert "Orbit ran the project tests itself: PASS" in prompt
    return "Looks correct and in scope.\nVERDICT: ACCEPT"


class VerdictTests(unittest.TestCase):
    def test_only_a_final_exact_verdict_line_counts(self):
        self.assertEqual(review.parse_verdict("ok\nVERDICT: ACCEPT"), ("ACCEPT", "ok"))
        self.assertEqual(review.parse_verdict("fix x\n VERDICT: REWORK \n"), ("REWORK", "fix x"))
        for text in ("", None, "VERDICT: ACCEPT\nmore text", "VERDICT: MAYBE",
                     "verdict accept"):
            self.assertIsNone(review.parse_verdict(text)[0], text)

    def test_config_is_validated_and_digested(self):
        with self.assertRaises(ValueError):
            review.AutoReviewConfig((), "claude")
        with self.assertRaises(ValueError):
            review.AutoReviewConfig(PASS, "gemini")
        a = review.AutoReviewConfig(PASS, "claude").public()["digest"]
        b = review.AutoReviewConfig(FAIL, "claude").public()["digest"]
        self.assertNotEqual(a, b)

    def test_claude_review_requires_clean_json_success(self):
        ok = {"type": "result", "subtype": "success", "is_error": False,
              "permission_denials": [], "result": "fine\nVERDICT: ACCEPT"}
        cases = [(ok, "fine\nVERDICT: ACCEPT"),
                 ({**ok, "is_error": True}, None),
                 ({**ok, "permission_denials": [{"tool_name": "Edit"}]}, None)]
        for body, expected in cases:
            done = subprocess.CompletedProcess([], 0, json.dumps(body).encode(), b"")
            with mock.patch.object(review.subprocess, "run", return_value=done) as run:
                self.assertEqual(review._claude_review("claude", "p", Path(".")), expected)
            argv = run.call_args.args[0]
            self.assertIn("Edit", argv[argv.index("--disallowedTools") + 1].split(","))
            self.assertEqual(run.call_args.kwargs["input"], b"p")

    def test_codex_review_reads_last_agent_message_of_completed_turn(self):
        lines = [{"type": "item.completed", "item": {"type": "agent_message", "text": "x\nVERDICT: REWORK"}},
                 {"type": "turn.completed"}]
        out = "\n".join(json.dumps(line) for line in lines).encode()
        done = subprocess.CompletedProcess([], 0, out, b"")
        with mock.patch.object(review.subprocess, "run", return_value=done) as run:
            self.assertEqual(review._codex_review("codex", "p", Path(".")), "x\nVERDICT: REWORK")
        self.assertIn("read-only", run.call_args.args[0])
        unfinished = subprocess.CompletedProcess([], 0, json.dumps(lines[0]).encode(), b"")
        with mock.patch.object(review.subprocess, "run", return_value=unfinished):
            self.assertIsNone(review._codex_review("codex", "p", Path(".")))


class RunTestsTests(unittest.TestCase):
    def test_tests_run_in_a_copy_and_report_exit_status(self):
        with tempfile.TemporaryDirectory() as folder:
            work = Path(folder, "work")
            work.mkdir()
            writes_file = (sys.executable, "-c", "open('generated.txt','w').write('x')")
            ok, _ = review.run_tests(work, review.AutoReviewConfig(writes_file, "claude"))
            self.assertTrue(ok)
            self.assertFalse((work / "generated.txt").exists())
            ok, summary = review.run_tests(work, review.AutoReviewConfig(FAIL, "claude"))
            self.assertFalse(ok)
            self.assertIn("exit 3", summary)


class AutoReviewMissionTests(unittest.TestCase):
    """Reuses the three-task fixture; no person reviews or commits anything."""

    setUp = fixture.MissionSupervisorTests.setUp
    launch = fixture.MissionSupervisorTests.launch

    def run_auto(self, test_command=PASS, call=accept, **kwargs):
        return mission.run_mission(
            self.db, self.root, self.project, self.mission, 1,
            operator_confirmed=True, codex_path=str(self.codex),
            max_seconds=60, review_wait_seconds=5, poll_seconds=0.05,
            launch=self.launch, sleep=lambda _s: self.fail("must not wait for a human"),
            auto_review=review.AutoReviewConfig(test_command, "claude"),
            review_call=call, **kwargs)

    def commits(self):
        return git(self.root, "log", "--format=%s").decode().splitlines()

    def test_mission_completes_with_orbit_tests_model_review_and_commits(self):
        result = self.run_auto()
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(result["completed_tasks"], 3)
        self.assertEqual(git(self.root, "status", "--porcelain"), b"")
        self.assertEqual([c.split(" (run")[0] for c in self.commits()[:3]],
                         ["orbit(autopilot): smoke", "orbit(autopilot): docs",
                          "orbit(autopilot): api"])
        events = [e["event"] for e in mission.status(
            self.db, self.root, self.project, self.mission)["timeline"]]
        self.assertEqual(events.count("TASK_AUTO_REVIEWED"), 3)
        self.assertEqual(events.count("TASK_AUTO_COMMITTED"), 3)

    def test_failing_tests_rework_without_asking_the_model_or_committing(self):
        result = self.run_auto(FAIL, call=lambda *a: self.fail("model must not be asked"))
        self.assertNotEqual(result["status"], "COMPLETED")
        self.assertEqual(self.commits(), ["fixture baseline"])
        task = mission._task(self.db, self.root, self.project, "api")
        self.assertEqual(task["status"], "REWORK")
        self.assertIn("tests=FAIL", task["review_evidence"])

    def test_model_rework_verdict_does_not_commit(self):
        result = self.run_auto(call=lambda *a: "Missing tests.\nVERDICT: REWORK")
        self.assertNotEqual(result["status"], "COMPLETED")
        self.assertEqual(self.commits(), ["fixture baseline"])

    def test_unusable_reviewer_output_blocks(self):
        result = self.run_auto(call=lambda *a: "I think it is fine")
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["auto_review"]["status"], "HOLD_MODEL_REVIEW_UNAVAILABLE")
        self.assertEqual(self.commits(), ["fixture baseline"])

    def test_dirty_checkout_blocks_auto_commit(self):
        original = self.launch

        def launch_then_owner_edits(*args):
            # The owner starts editing while the worker runs.
            (self.root / "notes.txt").write_text("owner's uncommitted work\n")
            return original(*args)
        self.launch = launch_then_owner_edits
        result = self.run_auto()
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["auto_commit"]["status"], "HOLD_AUTO_COMMIT_DIRTY_CHECKOUT")
        self.assertEqual((self.root / "notes.txt").read_text(), "owner's uncommitted work\n")

    def test_resume_cannot_change_the_approved_auto_review(self):
        first = mission.run_mission(
            self.db, self.root, self.project, self.mission, 1,
            operator_confirmed=True, codex_path=str(self.codex),
            max_seconds=2, review_wait_seconds=1, poll_seconds=0.05,
            launch=self.launch, sleep=lambda _s: None)
        self.assertEqual(first["status"], "WAITING_REVIEW")
        resumed = self.run_auto()
        self.assertEqual(resumed["status"], "HOLD_AUTO_REVIEW_CONFIG_CHANGED")
        self.assertIsNone(resumed["approved_auto_review"])

    def test_commit_reviewed_refuses_wrong_branch(self):
        job = {"workspace": str(self.root), "changed_paths": "[]",
               "source_head": "0" * 40, "task_key": "api", "run_id": "r" * 32}
        self.assertEqual(review.commit_reviewed(self.root, job, "main")["status"],
                         "HOLD_AUTO_COMMIT_WRONG_BRANCH")


if __name__ == "__main__":
    unittest.main()
