"""scripts/measure_adoption.py: transcript parsing, scoring and scratch setup. No claude CLI runs."""
from __future__ import annotations

import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "source" / "runtime"))
import measure_adoption as m
import orbit_session_context

P = m.ORBIT_TOOL_PREFIX


def event(*names):
    return json.dumps({"type": "assistant", "message": {"content": [
        {"type": "text", "text": "x"}, *({"type": "tool_use", "name": n, "input": {}} for n in names)]}})


class ParseTests(unittest.TestCase):
    def test_tool_calls_and_score(self):
        stream = "\n".join([
            json.dumps({"type": "system", "subtype": "init", "tools": [P + "orbit_task_plan"]}),
            event("ToolSearch", P + "orbit_project_resume"),
            "not json",
            event(P + "orbit_task_plan", "Edit"),
            json.dumps({"type": "user", "message": {"content": [{"type": "tool_use", "name": P + "orbit_x"}]}}),
        ])
        names = m.tool_calls(stream)
        self.assertEqual(names, ["ToolSearch", P + "orbit_project_resume", P + "orbit_task_plan", "Edit"])
        result = m.score(names)
        self.assertEqual(result["orbit_calls"], 2)
        self.assertTrue(result["registered"])
        self.assertTrue(result["resumed"])
        self.assertEqual(result["orbit_tools"], ["orbit_project_resume", "orbit_task_plan"])

    def test_summary_target(self):
        def row(name, registered, calls):
            return {"scenario": name, "registered": registered, "orbit_calls": calls, "resumed": False}
        multi = [row(n, i < 4, 3 if i < 4 else 0) for i, n in enumerate(m.MULTI_STEP)]
        control = [row(n, False, 0) for n in m.CONTROL]
        summary = m.summarize(multi + control)
        self.assertEqual(summary["multi_step_registered"], "4/6")
        self.assertTrue(summary["target_met"])
        control[0]["orbit_calls"] = 1
        self.assertFalse(m.summarize(multi + control)["target_met"])
        self.assertNotIn("target_met", m.summarize(multi[:2]))

    def test_prompts_never_name_orbit_tools(self):
        for name, prompt in m.ALL.items():
            self.assertNotIn("orbit_", prompt, name)
        for name in m.MULTI_STEP:
            self.assertNotIn("orbit", m.ALL[name].lower(), name)


class ScratchTests(unittest.TestCase):
    def test_child_env_isolates_database_and_drops_session_variables(self):
        import os
        old = dict(os.environ)
        os.environ.update(CLAUDECODE="1", ANTHROPIC_BASE_URL="http://gateway.invalid", ORBIT_TRUSTED_ROOTS="/x")
        try:
            db_file = Path("/tmp/db.sqlite3")
            env = m.child_env(db_file, keep_env=False)
        finally:
            os.environ.clear()
            os.environ.update(old)
        # str(Path) uses the platform's separator, so compare against it.
        self.assertEqual(env["ORBIT_LOCAL_DB"], str(db_file))
        self.assertNotIn("CLAUDECODE", env)
        self.assertNotIn("ANTHROPIC_BASE_URL", env)
        self.assertNotIn("ORBIT_TRUSTED_ROOTS", env)

    def test_project_and_resume_seed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = m.build_project(Path(tmp) / "shop")
            self.assertTrue((root / "shop" / "pricing.py").is_file())
            allow = json.loads((root / ".claude" / "settings.json").read_text())["permissions"]["allow"]
            self.assertNotIn("Bash", allow)
            db_file = Path(tmp) / "orbit.sqlite3"
            m.seed_resume_state(root, db_file)
            conn = sqlite3.connect(db_file)
            try:
                summary = orbit_session_context.summarize(conn, str(root / "shop"))
            finally:
                conn.close()
            self.assertEqual(summary["project"], "shop")
            self.assertEqual([t[1] for t in summary["tasks"]], ["fix-percent-discount"])
            self.assertIn("Fix percent discount", summary["checkpoint"]["Next step"])

    def test_dry_run(self):
        self.assertEqual(m.main(["--dry-run"]), 0)


if __name__ == "__main__":
    unittest.main()
