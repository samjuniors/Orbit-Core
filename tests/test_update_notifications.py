"""Published-release update notices are read-only and the installer stays opt-in."""
import json
import os
import sys
import threading
import time
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "source/runtime"))
import orbit_updates
import orbit_cli
import orbit_mcp
import installer


def release(version, prerelease=True, complete=True, draft=False):
    name = "ORBIT-Universal-Setup-v" + version + ".zip"
    base = "https://github.com/samjuniors/Orbit-Core/releases/download/v" + version + "/"
    assets = [{"name": name, "browser_download_url": base + name},
              {"name": name + ".sha256",
               "browser_download_url": base + name + ".sha256"}] if complete else [
              {"name": name, "browser_download_url": base + name}]
    return {"tag_name": "v" + version, "prerelease": prerelease, "draft": draft,
            "assets": assets, "name": "What's new in Orbit " + version,
            "body": "New: one-click Update Manager. Fixed: safe user data preservation."}


class UpdateNotificationsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.cache = Path(self.temp.name) / "update.json"
        with patch.dict(os.environ, {"ORBIT_UPDATE_CHECK": "1", "ORBIT_UPDATE_CHANNEL": "candidate"}):
            pass

    def test_default_auto_notice_channel_follows_published_stable(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(orbit_updates.channel(), "stable")

    def test_only_published_complete_release_is_offered(self):
        options = [release("0.25.1"), release("0.25.2", complete=False),
                   release("0.25.3", draft=True), release("0.24.9"),
                   release("1.0.0", prerelease=False)]
        found = orbit_updates._newest(options, "candidate")
        self.assertEqual(found["version"], "0.25.1")
        self.assertEqual(orbit_updates._newest(options, "stable")["version"], "1.0.0")

    def test_update_notice_includes_real_published_release_notes_as_data(self):
        with patch.dict(os.environ, {"ORBIT_UPDATE_CHECK": "1",
                                     "ORBIT_UPDATE_CHANNEL": "candidate"}):
            state = orbit_updates.check_now(
                self.cache, fetch=lambda: [release("0.25.2")], now=100)
            self.assertEqual(state["latest"]["title"], "What's new in Orbit 0.25.2")
            notice = orbit_updates.notice("0.25.1", self.cache, now=101)
            self.assertEqual(notice["status"], "UPDATE_AVAILABLE")
            self.assertIn("one-click Update Manager", notice["whats_new"])
            self.assertTrue(notice["notes_are_untrusted_display_text"])

    def test_cli_latest_reads_notes_from_published_release_only(self):
        published = release("0.25.2")
        draft = release("0.25.3", draft=True)
        payload = json.dumps([published, draft]).encode()
        with patch.object(orbit_cli, "download", return_value=payload):
            found = orbit_cli.latest("candidate")
        self.assertEqual(found["version"], "0.25.2")
        self.assertIn("safe user data preservation", found["release_notes"])
        self.assertEqual(found["release_name"], "What's new in Orbit 0.25.2")

    def test_release_notes_are_bounded_and_terminal_safe(self):
        info = {"release_notes": "Added quick fixes.\x1b[2J\rImportant security note."}
        notes = orbit_cli.display_release_notes(info, limit=80)
        self.assertIn("Added quick fixes.", notes)
        self.assertNotIn("\x1b", notes)
        self.assertNotIn("\r", notes)
        self.assertIn("Important security note.", notes)
        self.assertEqual(orbit_cli.display_release_notes({}, limit=40),
                         "No release notes supplied. Review the official release page before updating.")
        self.assertEqual(len(orbit_cli.display_release_notes({"release_notes": "X"*8000}, limit=500)), 500)

    def test_older_versions_command_never_downloads_or_downgrades(self):
        self.assertEqual(
            orbit_cli.RELEASE_ARCHIVE_URL,
            "https://github.com/samjuniors/Orbit-Core/releases")
        with patch.object(orbit_cli, "download", side_effect=AssertionError("download forbidden")):
            self.assertEqual(orbit_cli.main(["versions"]), 0)

    def test_read_only_notice_from_cache_and_new_version(self):
        with patch.dict(os.environ, {"ORBIT_UPDATE_CHECK": "1",
                                     "ORBIT_UPDATE_CHANNEL": "candidate"}):
            result = orbit_updates.check_now(self.cache, fetch=lambda: [release("0.25.2")], now=100)
            self.assertEqual(result["status"], "OK")
            notification = orbit_updates.notice("0.25.1", self.cache, now=120)
            self.assertEqual(notification["status"], "UPDATE_AVAILABLE")
            self.assertIn("orbit manager", notification["action"].replace("update --gui", "manager"))
            self.assertTrue(notification["install_requires_explicit_user_action"])
            self.assertFalse(notification["cache_stale"])
            self.assertEqual(orbit_updates.notice("0.25.2", self.cache, now=120)["status"], "UP_TO_DATE")
            self.assertTrue(orbit_updates.notice("0.25.1", self.cache, now=100000)["cache_stale"])

    def test_no_auto_install_or_code_download(self):
        with patch.dict(os.environ, {"ORBIT_UPDATE_CHECK": "1",
                                     "ORBIT_UPDATE_CHANNEL": "candidate"}):
            with patch("orbit_updates.urllib.request.urlopen", side_effect=AssertionError("should not fetch")):
                self.assertEqual(orbit_updates.notice("0.25.1", self.cache)["status"], "NOT_CHECKED")
            with patch("orbit_updates._fetch", return_value=[release("0.25.2")]):
                result = orbit_updates.check_now(self.cache, now=10)
            self.assertEqual(result["status"], "OK")
            self.assertEqual(orbit_updates._read(self.cache)["latest"]["version"], "0.25.2")

    def test_opt_out_disables_automatic_checks(self):
        with patch.dict(os.environ, {"ORBIT_UPDATE_CHECK": "0"}):
            self.assertEqual(orbit_updates.notice("0.25.1", self.cache)["status"], "DISABLED")
            self.assertFalse(orbit_updates.start_background_check())
            self.assertFalse(self.cache.exists())

    def test_auto_check_opt_out_preserves_explicit_refresh(self):
        with patch.dict(os.environ, {"ORBIT_UPDATE_CHECK": "1",
                                     "ORBIT_UPDATE_AUTO_CHECK": "0",
                                     "ORBIT_UPDATE_CHANNEL": "candidate"}):
            self.assertTrue(orbit_updates.enabled())
            self.assertFalse(orbit_updates.auto_check_enabled())
            self.assertFalse(orbit_updates.start_background_check())
            with patch.object(orbit_updates, "_fetch", return_value=[release("0.25.2")]):
                state = orbit_updates.check_now(self.cache, now=100)
            self.assertEqual(state["status"], "OK")
            self.assertEqual(state["latest"]["version"], "0.25.2")

    def test_cache_missing_invalid_symlink_is_not_trusted(self):
        self.cache.write_text("{invalid")
        self.assertEqual(orbit_updates._read(self.cache), {})
        self.cache.unlink()
        old = Path(self.temp.name) / "target.json"
        old.write_text("{}")
        try:
            self.cache.symlink_to(old)
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks require elevated privileges on this system")
        self.assertEqual(orbit_updates._read(self.cache), {})
        self.assertEqual(old.read_text(), "{}")
        with patch.dict(os.environ, {"ORBIT_UPDATE_CHECK": "1", "ORBIT_UPDATE_CHANNEL": "candidate"}):
            orbit_updates.check_now(self.cache, fetch=lambda: [release("0.25.1")])
        self.assertEqual(old.read_text(), "{}")

    def test_failed_network_check_is_bounded_to_cache_and_never_installs(self):
        with patch.dict(os.environ, {"ORBIT_UPDATE_CHECK": "1", "ORBIT_UPDATE_CHANNEL": "candidate"}):
            state = orbit_updates.check_now(self.cache,
                fetch=lambda: (_ for _ in ()).throw(OSError("offline")), now=100)
            self.assertEqual(state["status"], "CHECK_FAILED")
            self.assertEqual(orbit_updates.notice("0.25.1", self.cache, now=100)["status"],
                             "CHECK_FAILED")

    def test_mcp_tool_is_read_only_status_and_no_workspace_argument(self):
        entry = next(x for x in orbit_mcp.TOOLS if x["name"] == "orbit_update_status")
        self.assertTrue(entry["annotations"]["readOnlyHint"])
        self.assertTrue(entry["annotations"]["openWorldHint"])
        with patch.object(orbit_mcp.orbit_updates, "notice",
                          return_value={"status": "UP_TO_DATE"}) as notice:
            self.assertEqual(orbit_mcp.execute(None, "orbit_update_status", {}),
                             {"status": "UP_TO_DATE"})
            notice.assert_called_once_with(orbit_mcp.VERSION)
        with self.assertRaises(ValueError):
            orbit_mcp.validate("orbit_update_status", {"confirm_write": True})

    def test_cli_version_pin_rejects_changed_release_before_download(self):
        with patch.object(orbit_cli, "latest", return_value={
             "version": "0.25.2", "url": "https://github.com/x",
             "sha": "https://github.com/y", "zip": "https://github.com/z"}):
            with patch.object(orbit_cli, "download", side_effect=AssertionError("not called")):
                self.assertEqual(orbit_cli.main(["update", "--apply",
                    "--expect-version", "0.25.1", "--hosts", "codex"]), 1)

    def test_manager_command_launches_local_ui_without_auto_apply(self):
        with patch("orbit_update_gui.launch") as launch:
            self.assertEqual(orbit_cli.main(["manager"]), 0)
            launch.assert_called_once_with()

    def test_stalled_cache_write_does_not_block_shutdown(self):
        target_home = Path(self.temp.name) / "stalled-user"
        in_save = threading.Event()
        release_save = threading.Event()
        real_save = orbit_updates._save

        def stalled_save(location, result):
            in_save.set()
            release_save.wait(5)
            return real_save(location, result)

        with patch.dict(os.environ, {"ORBIT_UPDATE_HOME": str(target_home),
                                     "ORBIT_UPDATE_CHECK": "1",
                                     "ORBIT_UPDATE_CHANNEL": "candidate"}):
            with patch.object(orbit_updates, "_fetch", return_value=[release("0.25.2")]), \
                    patch.object(orbit_updates, "_save", side_effect=stalled_save):
                try:
                    self.assertTrue(orbit_updates.start_background_check())
                    self.assertTrue(in_save.wait(2), "cache write did not start")
                    started = time.monotonic()
                    # The write is stalled on the filesystem; shutdown must still
                    # return at its own deadline instead of waiting on a lock.
                    self.assertFalse(orbit_updates.shutdown_background_check(timeout=0.2))
                    self.assertLess(time.monotonic() - started, 2.0)
                finally:
                    release_save.set()
                    worker = orbit_updates._BACKGROUND_THREAD
                    if worker is not None:
                        worker.join(5)
                    orbit_updates.shutdown_background_check(timeout=0.01)

    def test_background_check_shutdown_cancels_late_cache_write(self):
        target_home = Path(self.temp.name) / "background-user"
        cache = target_home / ".orbit-universal" / "update-status.json"
        entered = threading.Event()
        release_fetch = threading.Event()

        def blocked_fetch():
            entered.set()
            release_fetch.wait(2)
            return [release("0.25.2")]

        with patch.dict(os.environ, {"ORBIT_UPDATE_HOME": str(target_home),
                                     "ORBIT_UPDATE_CHECK": "1",
                                     "ORBIT_UPDATE_CHANNEL": "candidate"}):
            with patch.object(orbit_updates, "_fetch", side_effect=blocked_fetch):
                try:
                    self.assertTrue(orbit_updates.start_background_check())
                    self.assertTrue(entered.wait(2), "background fetch did not start")
                    # Simulate a network read that does not stop immediately. Shutdown
                    # must return at its deadline and mark the worker cancelled.
                    self.assertFalse(orbit_updates.shutdown_background_check(timeout=0.01))
                    worker = orbit_updates._BACKGROUND_THREAD
                    self.assertIsNotNone(worker)
                    self.assertTrue(worker.is_alive())
                finally:
                    release_fetch.set()
                    worker = orbit_updates._BACKGROUND_THREAD
                    if worker is not None:
                        worker.join(2)
                    self.assertTrue(orbit_updates.shutdown_background_check(timeout=0.01))
                self.assertFalse(worker.is_alive())
                self.assertFalse(cache.exists(), "cancelled worker wrote cache after shutdown began")

    def test_mcp_skips_finalization_only_when_updater_outlives_clean_shutdown(self):
        # #188: a worker stuck in native DNS/TLS must not be alive during finalization.
        class Conn:
            closed = False
            def close(self):
                self.closed = True
        for stopped, expected_exits in ((False, [0]), (True, [])):
            conn, exits = Conn(), []
            stdin = type("In", (), {"buffer": __import__("io").BytesIO(b"")})()
            with patch.object(orbit_mcp, "db_connect", return_value=conn), \
                    patch.object(orbit_mcp.orbit_updates, "start_background_check"), \
                    patch.object(orbit_mcp.orbit_updates, "shutdown_background_check",
                                 return_value=stopped), \
                    patch.object(orbit_mcp.orbit_preview, "shutdown_all") as previews, \
                    patch.object(orbit_mcp.sys, "stdin", stdin), \
                    patch.object(orbit_mcp.os, "_exit", side_effect=exits.append):
                orbit_mcp.main()
            self.assertEqual(exits, expected_exits)
            self.assertTrue(conn.closed)
            previews.assert_called_once_with()

    def test_mcp_does_not_mask_errors_when_updater_is_still_running(self):
        stdin = type("In", (), {"buffer": None})()
        with patch.object(orbit_mcp, "db_connect", return_value=type("C", (), {"close": lambda self: None})()), \
                patch.object(orbit_mcp.orbit_updates, "start_background_check"), \
                patch.object(orbit_mcp.orbit_updates, "shutdown_background_check", return_value=False), \
                patch.object(orbit_mcp.orbit_preview, "shutdown_all"), \
                patch.object(orbit_mcp.sys, "stdin", stdin), \
                patch.object(orbit_mcp.os, "_exit") as hard_exit:
            with self.assertRaises(AttributeError):
                orbit_mcp.main()
        hard_exit.assert_not_called()

    def test_cached_daily_check_does_not_spawn_background_network_worker(self):
        target_home = Path(self.temp.name) / "user"
        cached = target_home / ".orbit-universal/update-status.json"
        cached.parent.mkdir(parents=True)
        cached.write_text(json.dumps({
            "checked_at": 1000, "channel": "candidate",
            "latest": {"version": "0.25.1"},
            "status": "OK"}), encoding="utf-8")
        with patch.dict(os.environ, {"ORBIT_UPDATE_HOME": str(target_home),
                                     "ORBIT_UPDATE_CHECK": "1",
                                     "ORBIT_UPDATE_CHANNEL": "candidate"}):
            with patch("orbit_updates.time.time", return_value=1001):
                with patch("orbit_updates.threading.Thread") as thread:
                    self.assertFalse(orbit_updates.start_background_check())
                    thread.assert_not_called()

    def test_installer_packages_stable_manager_and_notification_module(self):
        with patch.dict(os.environ, {"ORBIT_SETUP_HOME": self.temp.name}):
            project = Path(self.temp.name) / "project"
            project.mkdir()
            actions = installer.plan(project, ["codex"], scope="project")
            self.assertTrue(any(x.target.name == "orbit_update_gui.py" for x in actions))
            installer.install(actions)
            self.assertTrue((Path(self.temp.name) / ".orbit-universal/orbit_update_gui.py").is_file())
            binary = "Orbit Update Manager.cmd" if os.name == "nt" else "orbit-manager"
            self.assertTrue((Path(self.temp.name) / ".orbit-universal/bin" / binary).is_file())
            self.assertTrue((Path(self.temp.name) / ".orbit-universal" / installer.VERSION / "orbit_updates.py").is_file())


if __name__ == "__main__":
    unittest.main()
