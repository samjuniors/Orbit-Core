"""Regression tests for automatic Orbit activation in repository agent instructions."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class AgentActivationTests(unittest.TestCase):
    def test_agents_make_orbit_default_for_multistep_project_work(self):
        text = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("Orbit Core automatic coordination", text)
        self.assertIn("even if the user does not name Orbit", text)
        self.assertIn("orbit_project_resume", text)
        self.assertIn("orbit_project_scan", text)
        self.assertIn("confirm_write=false", text)
        self.assertIn("one-file/one-step edits", text)
        self.assertIn("If the user declines Orbit or the tools are unavailable", text)


if __name__ == "__main__":
    unittest.main()
