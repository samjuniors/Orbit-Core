"""Native Windows setup discovery; all generated files are disposable."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import venv


ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(os.name == "nt", "native Windows setup launcher")
class WindowsSetupDiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="orbit setup discovery ")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.workspace = self.root / "workspace"
        self.workspace.mkdir()
        self.package = self.root / "verified package"
        script = self.package / "source" / "windows" / "orbit_setup_launcher.ps1"
        script.parent.mkdir(parents=True)
        shutil.copyfile(ROOT / "source" / "windows" / script.name, script)
        self.batch = self.package / "Orbit Setup.cmd"
        shutil.copyfile(ROOT / self.batch.name, self.batch)
        self.system = Path(os.environ["SystemRoot"]) / "System32"
        self.python = Path(sys.executable).resolve()
        try:
            import tkinter  # noqa: F401
        except ImportError:
            self.skipTest("test interpreter has no Tkinter")

    def check(self, entries=(), override=None):
        env = {key: value for key, value in os.environ.items()
               if key.upper() not in {"PATH", "ORBIT_PYTHON"}}
        env["PATH"] = os.pathsep.join(str(item) for item in entries)
        if override is not None:
            env["ORBIT_PYTHON"] = str(override)
        cmd = self.system / "cmd.exe"
        return subprocess.run(f'"{cmd}" /d /s /c ""{self.batch}" --check-python"',
                              cwd=self.workspace, env=env, capture_output=True,
                              text=True, errors="replace", timeout=30)

    def assert_selected(self, result):
        self.assertEqual(result.returncode, 0, (result.stdout, result.stderr))
        self.assertEqual(Path(result.stdout.strip()).resolve(), self.python)

    def test_store_alias_and_workspace_path_are_not_selected(self):
        # These are ordinary, inert stand-ins for selection tests; never use
        # the owner's Store or runtime directory to construct a fixture.
        store = self.root / "WindowsApps"
        store.mkdir()
        (store / "python.exe").touch()
        for directory in (self.workspace, self.package):
            (directory / "python.exe").touch()
            (directory / "py.exe").touch()
        self.assert_selected(self.check([".", store, self.workspace, self.package, self.python.parent]))

    def test_working_supported_path_precedes_registry(self):
        runtime = self.root / "external runtime"
        venv.create(runtime, with_pip=False)
        result = self.check([runtime / "Scripts", self.python.parent])
        self.assertEqual(result.returncode, 0, (result.stdout, result.stderr))
        self.assertEqual(Path(result.stdout.strip()).resolve(), runtime / "Scripts" / "python.exe")

    def test_absolute_override_works_without_path(self):
        self.assert_selected(self.check(override=self.python))

    def test_explicit_workspace_override_is_refused_without_fallback(self):
        candidate = self.workspace / "python.exe"
        shutil.copyfile(self.python, candidate)
        result = self.check([self.python.parent], override=candidate)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ORBIT_PYTHON must name", result.stderr)
        self.assertEqual(result.stdout.strip(), "")

    def test_invalid_override_is_not_silently_replaced(self):
        result = self.check([self.python.parent], override="python.exe")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ORBIT_PYTHON must name", result.stderr)
        self.assertEqual(result.stdout.strip(), "")
