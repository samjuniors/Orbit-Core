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
        self.script = script
        self.batch = self.package / "Orbit Setup.cmd"
        shutil.copyfile(ROOT / self.batch.name, self.batch)
        self.system = Path(os.environ["SystemRoot"]) / "System32"
        self.python = Path(sys.executable).resolve()
        try:
            import tkinter  # noqa: F401
        except ImportError:
            self.skipTest("test interpreter has no Tkinter")

    def check(self, entries=(), override=None, process_policy=None, consent="Y"):
        env = {key: value for key, value in os.environ.items()
               if key.upper() not in {"PATH", "ORBIT_PYTHON", "PSEXECUTIONPOLICYPREFERENCE"}}
        env["PATH"] = os.pathsep.join(str(item) for item in entries)
        if override is not None:
            env["ORBIT_PYTHON"] = str(override)
        if process_policy is not None:
            env["PSExecutionPolicyPreference"] = process_policy
        cmd = self.system / "cmd.exe"
        return subprocess.run(f'"{cmd}" /d /s /c ""{self.batch}" --check-python"',
                              cwd=self.workspace, env=env, input=consent + "\n",
                              capture_output=True, text=True, errors="replace", timeout=30)

    def assert_selected(self, result, expected=None):
        self.assertEqual(result.returncode, 0, (result.stdout, result.stderr))
        self.assertEqual(Path(result.stdout.splitlines()[-1].strip()).resolve(),
                         Path(expected or self.python).resolve())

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
        self.assertEqual(Path(result.stdout.splitlines()[-1].strip()).resolve(),
                         (runtime / "Scripts" / "python.exe").resolve())

    def test_absolute_override_works_without_path(self):
        self.assert_selected(self.check(override=self.python))

    def test_explicit_workspace_override_is_refused_without_fallback(self):
        candidate = self.workspace / "python.exe"
        shutil.copyfile(self.python, candidate)
        result = self.check([self.python.parent], override=candidate)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ORBIT_PYTHON must name", result.stderr)
        self.assertIn("PowerShell policy: using a temporary process-only override", result.stdout)

    def test_invalid_override_is_not_silently_replaced(self):
        result = self.check([self.python.parent], override="python.exe")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ORBIT_PYTHON must name", result.stderr)
        self.assertIn("PowerShell policy: using a temporary process-only override", result.stdout)

    def test_setup_cmd_requires_explicit_consent_before_process_only_override(self):
        batch = self.batch.read_text(encoding="utf-8")
        self.assertIn("$securityModule = Join-Path $PSHOME", batch)
        self.assertIn("Microsoft.PowerShell.Security\\Microsoft.PowerShell.Security.psd1", batch)
        self.assertIn("Import-Module -Name $securityModule -ErrorAction Stop", batch)
        self.assertLess(batch.index("Import-Module -Name $securityModule"),
                        batch.index("Get-ExecutionPolicy -Scope MachinePolicy"))
        self.assertIn("Get-ExecutionPolicy -Scope UserPolicy", batch)
        self.assertIn("System32\\choice.exe", batch)
        self.assertIn("/C YN /N /M", batch)
        self.assertIn("if errorlevel 2 goto policy_declined", batch)
        self.assertIn("if not errorlevel 1 goto policy_declined", batch)
        self.assertLess(batch.index("choice.exe"), batch.index("-ExecutionPolicy Bypass -File"))
        self.assertIn("-ExecutionPolicy Bypass -File", batch)
        self.assertIn("process-scoped", batch)
        self.assertNotIn("Set-ExecutionPolicy", batch)

    def test_declining_process_override_does_not_run_bootstrap(self):
        result = self.check([self.python.parent], override="invalid-python.exe", consent="N")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("cancelled", result.stdout.lower())
        self.assertNotIn("ORBIT_PYTHON must name", result.stderr)

    def test_empty_process_override_consent_fails_closed(self):
        result = self.check([self.python.parent], override="invalid-python.exe", consent="")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("cancelled", result.stdout.lower())
        self.assertNotIn("ORBIT_PYTHON must name", result.stderr)

    def test_marked_download_runs_without_persisting_policy_changes(self):
        # Simulate the Mark-of-the-Web stream added to a downloaded ZIP's
        # extracted PowerShell file. The wrapper must use only a child-process
        # override and leave the caller's policy configuration unchanged.
        stream = Path(str(self.script) + ":Zone.Identifier")
        stream.write_text("[ZoneTransfer]\r\nZoneId=3\r\n", encoding="utf-8")
        powershell = Path(os.environ["SystemRoot"]) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
        policy_query = (
            "$securityModule = Join-Path $PSHOME "
            "'Modules\\Microsoft.PowerShell.Security\\Microsoft.PowerShell.Security.psd1'; "
            "Import-Module -Name $securityModule -ErrorAction Stop; "
            "Get-ExecutionPolicy -List | ConvertTo-Json -Compress"
        )
        before = subprocess.run(
            [str(powershell), "-NoProfile", "-NonInteractive", "-Command", policy_query],
            capture_output=True, text=True, timeout=15, check=True,
        ).stdout
        result = self.check([self.python.parent])
        after = subprocess.run(
            [str(powershell), "-NoProfile", "-NonInteractive", "-Command", policy_query],
            capture_output=True, text=True, timeout=15, check=True,
        ).stdout
        self.assertEqual(before, after)
        self.assert_selected(result)

    def test_inherited_process_policy_does_not_break_cmd_bootstrap(self):
        # Model common restrictive Process-scope preferences. The .cmd must
        # explicitly scope its own override to the PowerShell child only.
        for policy in ("Restricted", "RemoteSigned", "AllSigned"):
            with self.subTest(policy=policy):
                result = self.check([self.python.parent], process_policy=policy)
                self.assert_selected(result)
