"""Windows Python discovery, Store-alias rejection, and batch launcher tests."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import venv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import installer


class WindowsPythonDiscoveryTests(unittest.TestCase):
    def test_python_binary_rejects_windowsapps_store_alias(self):
        with (
            mock.patch.object(installer.os, "name", "nt"),
            mock.patch.object(
                installer.sys,
                "executable",
                r"C:\Users\Demo\AppData\Local\Microsoft\WindowsApps\python.exe",
            ),
        ):
            with self.assertRaisesRegex(installer.SetupError, "WindowsApps"):
                installer.python_binary()

    @unittest.skipUnless(os.name == "nt", "Windows PowerShell and cmd.exe required")
    def test_orbit_ps1_discovery_rejects_store_alias_and_supports_spaces(self):
        tmp = tempfile.TemporaryDirectory(prefix="orbit ps1 discovery ")
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        package = root / "verified package"
        package.mkdir()
        shutil.copyfile(ROOT / "Orbit.ps1", package / "Orbit.ps1")
        # Minimal disposable stub for orbit_cli.py so we observe the exact
        # selected interpreter and forwarded arguments cleanly.
        (package / "orbit_cli.py").write_text(
            "import json, sys; print(json.dumps({'exe': sys.executable, 'argv': sys.argv[1:]}))\n",
            encoding="utf-8",
        )
        workspace = root / "caller workspace"
        workspace.mkdir()
        store = root / "WindowsApps"
        store.mkdir()
        (store / "py.exe").write_text("store-alias-stub", encoding="utf-8")
        (store / "python.exe").write_text("store-alias-stub", encoding="utf-8")
        (store / "python3.exe").write_text("store-alias-stub", encoding="utf-8")
        (package / "python.exe").write_text("local-untrusted-stub", encoding="utf-8")
        (workspace / "python.exe").write_text("caller-untrusted-stub", encoding="utf-8")

        spaced_venv = root / "python with spaces"
        venv.create(spaced_venv, with_pip=False)
        spaced_py = (spaced_venv / "Scripts" / "python.exe").resolve()

        powershell = (
            Path(os.environ["SystemRoot"]) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
        )

        def run_ps1(path_entries=(), override=None, args=("--version",)):
            env = {
                k: v
                for k, v in os.environ.items()
                if k.upper() not in {"PATH", "ORBIT_PYTHON"}
            }
            env["PATH"] = os.pathsep.join(str(p) for p in path_entries)
            if override is not None:
                env["ORBIT_PYTHON"] = str(override)
            cmd = [
                str(powershell),
                "-NoProfile",
                "-NonInteractive",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(package / "Orbit.ps1"),
                *args,
            ]
            return subprocess.run(
                cmd, cwd=workspace, env=env, capture_output=True, text=True, timeout=30
            )

        # 1. Store alias + package/workspace stubs on PATH are skipped for real interpreter with spaces.
        res = run_ps1([".", store, package, workspace, spaced_py.parent], args=("status", "--json"))
        self.assertEqual(res.returncode, 0, (res.stdout, res.stderr))
        import json
        payload = json.loads(res.stdout.strip().splitlines()[-1])
        self.assertEqual(Path(payload["exe"]).resolve(), spaced_py)
        self.assertEqual(payload["argv"], ["status", "--json"])

        # 2. ORBIT_PYTHON pointing to WindowsApps alias fails closed without falling back to PATH.
        bad_store = run_ps1([spaced_py.parent], override=store / "python.exe")
        self.assertNotEqual(bad_store.returncode, 0)
        self.assertIn("ORBIT_PYTHON must name", bad_store.stderr)

        # 3. Invalid / missing ORBIT_PYTHON fails closed without falling back to PATH.
        bad_missing = run_ps1([spaced_py.parent], override=root / "does-not-exist" / "python.exe")
        self.assertNotEqual(bad_missing.returncode, 0)
        self.assertIn("ORBIT_PYTHON must name", bad_missing.stderr)

        # 4. Valid ORBIT_PYTHON with spaces succeeds even when PATH is empty.
        good_override = run_ps1([], override=spaced_py, args=("--help",))
        self.assertEqual(good_override.returncode, 0, (good_override.stdout, good_override.stderr))
        payload2 = json.loads(good_override.stdout.strip().splitlines()[-1])
        self.assertEqual(Path(payload2["exe"]).resolve(), spaced_py)
        self.assertEqual(payload2["argv"], ["--help"])

        # 5. Store-only PATH without ORBIT_PYTHON skips WindowsApps (falls back to registry if present, or fails explicitly).
        reg_fallback = run_ps1([store], args=("registry-check",))
        if reg_fallback.returncode == 0:
            payload3 = json.loads(reg_fallback.stdout.strip().splitlines()[-1])
            self.assertNotIn("windowsapps", payload3["exe"].lower())
        else:
            self.assertIn("WindowsApps", reg_fallback.stderr)

    @unittest.skipUnless(os.name == "nt", "Windows cmd.exe launcher test")
    def test_installed_cmd_launchers_upgrade_cleanly_and_bypass_store_py_stub(self):
        tmp = tempfile.TemporaryDirectory(prefix="orbit cmd launcher ")
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        home = root / "home"
        bin_dir = home / ".orbit-universal" / "bin"
        bin_dir.mkdir(parents=True)

        # Seed recognized legacy v0.33.x stock batch files that used `py -3`.
        old_orbit_cmd = b'@echo off\r\npy -3 "%~dp0..\\orbit_cli.py" %*\r\n'
        old_manager_cmd = b'@echo off\r\npy -3 "%~dp0..\\orbit_cli.py" manager\r\n'
        (bin_dir / "orbit.cmd").write_bytes(old_orbit_cmd)
        (bin_dir / "Orbit Update Manager.cmd").write_bytes(old_manager_cmd)

        spaced_venv = root / "venv with spaces"
        venv.create(spaced_venv, with_pip=False)
        spaced_py = (spaced_venv / "Scripts" / "python.exe").resolve()

        with mock.patch.dict(os.environ, {"ORBIT_SETUP_HOME": str(home), "ORBIT_UNIVERSAL_HOME": str(home / ".orbit-universal")}):
            changes = installer.plan(None, ["claude-code"], "machine")
            installer.install(changes)

        orbit_cmd_text = (bin_dir / "orbit.cmd").read_text(encoding="utf-8")
        manager_cmd_text = (bin_dir / "Orbit Update Manager.cmd").read_text(encoding="utf-8")
        self.assertNotIn("py -3", orbit_cmd_text)
        self.assertNotIn("py -3", manager_cmd_text)

        # Replace orbit_cli.py in disposable home with argument probe and confirm WindowsApps `py.exe` is bypassed.
        (home / ".orbit-universal" / "orbit_cli.py").write_text(
            "import json, sys; print(json.dumps({'exe': sys.executable, 'argv': sys.argv[1:]}))\n",
            encoding="utf-8",
        )
        store = root / "WindowsApps"
        store.mkdir()
        (store / "py.exe").write_text("store-alias-stub", encoding="utf-8")
        cmd_exe = Path(os.environ["SystemRoot"]) / "System32" / "cmd.exe"
        env = {k: v for k, v in os.environ.items() if k.upper() not in {"PATH", "ORBIT_PYTHON"}}
        env["PATH"] = str(store)

        res_default = subprocess.run(
            f'"{cmd_exe}" /d /c ""{bin_dir / "orbit.cmd"}" status --brief"',
            cwd=root, env=env, capture_output=True, text=True, timeout=20,
        )
        self.assertEqual(res_default.returncode, 0, (res_default.stdout, res_default.stderr))
        import json
        out1 = json.loads(res_default.stdout.strip().splitlines()[-1])
        self.assertEqual(Path(out1["exe"]).resolve(), Path(installer.python_binary()).resolve())
        self.assertEqual(out1["argv"], ["status", "--brief"])

        # ORBIT_PYTHON with spaces overrides cleanly inside orbit.cmd as well.
        env["ORBIT_PYTHON"] = str(spaced_py)
        res_override = subprocess.run(
            f'"{cmd_exe}" /d /c ""{bin_dir / "orbit.cmd"}" --version"',
            cwd=root, env=env, capture_output=True, text=True, timeout=20,
        )
        self.assertEqual(res_override.returncode, 0, (res_override.stdout, res_override.stderr))
        out2 = json.loads(res_override.stdout.strip().splitlines()[-1])
        self.assertEqual(Path(out2["exe"]).resolve(), spaced_py)
        self.assertEqual(out2["argv"], ["--version"])


if __name__ == "__main__":
    unittest.main()
