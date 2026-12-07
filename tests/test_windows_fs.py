"""Adversarial Windows filesystem tests for Orbit project scans and writes."""
from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "source" / "runtime"
sys.path.insert(0, str(RUNTIME))

import orbit_windows_fs
import orbit_project_audit
import orbit_source_audit
import orbit_agent_factory
import orbit_mcp
import orbit_security_review
import orbit_specialists


@unittest.skipUnless(os.name == "nt", "Windows handle semantics required")
class WindowsFilesystemTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "project"
        self.root.mkdir()
        self.outside = Path(self.temp.name) / "outside"
        self.outside.mkdir()
        # tempfile can inherit an 8.3 path. Direct audits take the canonical
        # root; retain the original spelling for the separate admission check.
        self.requested_root = self.root
        self.root = self.root.resolve(strict=True)
        self.outside = self.outside.resolve(strict=True)

    def test_root_identity_uses_128_bit_file_id(self):
        # ReFS file IDs are 128-bit; the 64-bit index is not unique there.
        with orbit_windows_fs.pin_directory(self.root) as a, \
                orbit_windows_fs.pin_directory(self.outside) as b:
            vol_a, id_a = orbit_windows_fs._file_id(a.handle, self.root)
            vol_b, id_b = orbit_windows_fs._file_id(b.handle, self.outside)
        self.assertEqual(len(id_a), 16)
        self.assertEqual(vol_a, vol_b)
        self.assertNotEqual(id_a, id_b)

    def test_source_audit_temp_root_pins_against_canonical_path(self):
        # Confirm whether the original runner fixture explains the old CI
        # failure. Emit the outcome without leaking any host path components.
        fs = orbit_windows_fs
        differs = self.requested_root != self.root
        if differs:
            with self.assertRaisesRegex(fs.UnsafePathError, "does not match the validated project root"):
                fs.pin_source_root(self.requested_root, expected_path=self.requested_root)[0].close()
        pins, _ = fs.pin_source_root(self.requested_root, expected_path=self.root)
        with pins:
            print(f"Windows source fixture: raw/canonical spelling differs={differs}; "
                  "canonical admission passed")

    def test_mcp_source_scan_accepts_ntfs_short_spelling_of_validated_root(self):
        import ctypes
        from ctypes import wintypes

        project = self.root / "Long Windows source fixture"
        project.mkdir()
        contents = b"value = 1\n"
        (project / "main.py").write_bytes(contents)
        get_short_path = ctypes.WinDLL("kernel32", use_last_error=True).GetShortPathNameW
        get_short_path.argtypes = [wintypes.LPCWSTR, wintypes.LPWSTR, wintypes.DWORD]
        get_short_path.restype = wintypes.DWORD
        buf = ctypes.create_unicode_buffer(32768)
        count = get_short_path(str(project), buf, len(buf))
        if not count or count >= len(buf) or Path(buf.value) == project:
            self.skipTest("Disposable volume did not supply a distinct 8.3 path")
        alias = Path(buf.value)
        self.assertEqual(alias.resolve(strict=True), project)
        conn = sqlite3.connect(":memory:")
        self.addCleanup(conn.close)
        args = {"project_root": str(alias), "project": "sample",
                "action": "source_reconcile", "confirm_read": True}
        with mock.patch.object(orbit_mcp, "source_snapshot_key", return_value=b"k" * 32):
            result = orbit_mcp.execute(conn, "orbit_project_findings", args)["source_audit"]
        self.assertEqual(result["status"], "SCANNED")
        self.assertEqual(result["summary"]["source_bytes_read"], len(contents))

    def test_rooted_relative_path_and_nul_component_are_rejected(self):
        with self.assertRaises(ValueError):
            orbit_windows_fs.safe_exists(self.root, "\\outside")
        with self.assertRaises(ValueError):
            orbit_windows_fs.ensure_directories(self.root, ("bad\x00name",))
        # Ordinary names containing "x" or "0" are valid components.
        pins, created = orbit_windows_fs.ensure_directories(self.root, ("box0",))
        pins.close()
        self.assertTrue(created.is_dir())

    def test_created_file_outside_pinned_parent_is_removed(self):
        target = self.root / "AGENT.md"
        real = orbit_windows_fs._final_path

        def elsewhere(handle):
            value = real(handle)
            return os.path.join(os.path.dirname(value), "..", "outside", "AGENT.md")

        with mock.patch.object(orbit_windows_fs, "_final_path", elsewhere):
            with self.assertRaises(orbit_windows_fs.UnsafePathError):
                orbit_windows_fs.write_new_file(target, "body")
        self.assertFalse(target.exists())

    def test_ensure_directories_creates_children_relative_to_pinned_handles(self):
        with mock.patch.object(
            orbit_windows_fs, "create_directory",
            side_effect=AssertionError("Path-based CreateDirectoryW fallback is forbidden"),
        ):
            pins, created = orbit_windows_fs.ensure_directories(
                self.root, (".orbit", "agent-candidates")
            )
        try:
            self.assertTrue(created.is_dir())
            self.assertEqual(created, self.root / ".orbit" / "agent-candidates")
            self.assertEqual(pins.handles[-2].path, self.root / ".orbit")
            self.assertEqual(pins.handles[-1].path, created)
        finally:
            pins.close()

    def test_read_through_swapped_parent_fails_closed_before_reading(self):
        target = self.root / "main.py"
        target.write_text("secret = 1\n", encoding="utf-8")
        real = orbit_windows_fs._final_path

        def elsewhere(handle):
            value = real(handle)
            return os.path.join(os.path.dirname(value), "..", "outside", "main.py")

        # A parent converted to a junction after pinning makes the opened file's
        # real path differ; the open must fail before returning a descriptor.
        with mock.patch.object(orbit_windows_fs, "_final_path", elsewhere):
            with self.assertRaises(orbit_windows_fs.UnsafePathError):
                orbit_windows_fs.open_regular_file_fd(target)

    def test_missing_128_bit_file_id_fails_closed(self):
        with mock.patch.object(orbit_windows_fs, "_GetFileInformationByHandleEx",
                               return_value=False):
            with self.assertRaises(orbit_windows_fs.UnsafePathError):
                orbit_windows_fs.pin_directory_chain(self.root)

    def test_pinned_directory_denies_rename_until_released(self):
        child = self.root / "child"
        child.mkdir()
        pinned = orbit_windows_fs.pin_directory(child)
        moved = child.with_name("moved")
        try:
            with self.assertRaises(OSError):
                os.rename(child, moved)
            self.assertTrue(child.is_dir())
            self.assertFalse(moved.exists())
        finally:
            pinned.close()
        os.rename(child, moved)
        self.assertTrue(moved.is_dir())

    def test_project_ancestor_chain_prevents_parent_replacement(self):
        outer = self.root / "outer"
        project = outer / "project"
        outer.mkdir()
        project.mkdir()
        moved = outer.with_name("outer-moved")
        pins = orbit_windows_fs.pin_directory_chain(project)
        try:
            with self.assertRaises(OSError):
                os.rename(outer, moved)
            self.assertTrue(project.is_dir())
        finally:
            pins.close()
        os.rename(outer, moved)
        os.rename(moved, outer)

    def test_hard_linked_files_are_rejected(self):
        original = self.root / "original.py"
        linked = self.root / "linked.py"
        original.write_text("owner data", encoding="utf-8")
        try:
            os.link(original, linked)
        except OSError as exc:
            self.skipTest("Hard-link creation unavailable: " + str(exc))
        with self.assertRaises(orbit_windows_fs.UnsafePathError):
            orbit_windows_fs.open_regular_file_fd(linked)

    def test_reparse_junction_is_rejected(self):
        secret = self.outside / "outside-secret.py"
        secret.write_text("SHOULD_NEVER_BE_READ = True", encoding="utf-8")
        junction = self.root / "junction"
        result = subprocess.run(
            ["cmd.exe", "/c", "mklink", "/J", str(junction), str(self.outside)],
            capture_output=True, text=True,
        )
        if result.returncode != 0:
            self.skipTest("Junction creation unavailable: " + result.stderr[-200:])
        with self.assertRaises(orbit_windows_fs.UnsafePathError):
            orbit_windows_fs.pin_directory(junction)
        with self.assertRaises(orbit_windows_fs.UnsafePathError):
            orbit_windows_fs.safe_exists(self.root, "junction/outside-secret.py")
        structural = orbit_project_audit.scan_project(self.root)
        self.assertNotIn("junction/outside-secret.py",
                         structural["discovered"]["test_files"])
        source = orbit_source_audit.scan_source(self.root)
        self.assertEqual(source["status"], "INCOMPLETE")
        self.assertEqual(source["unreadable_paths"], ["junction"])
        self.assertFalse(source["source_contents_read"])

    def _junction(self, link, target):
        result = subprocess.run(
            ["cmd.exe", "/c", "mklink", "/J", str(link), str(target)],
            capture_output=True, text=True,
        )
        if result.returncode != 0:
            self.skipTest("Junction creation unavailable: " + result.stderr[-200:])

    def test_structural_scan_rejects_junction_swapped_after_enumeration(self):
        victim = self.root / "victim"
        victim.mkdir()
        secret = self.outside / "outside-secret.py"
        secret.write_text("SHOULD_NEVER_BE_INVENTORIED", encoding="utf-8")
        original_pin = orbit_windows_fs.pin_source_child
        swapped = False

        def swap_before_pin(pin_set, parent, name, **kwargs):
            nonlocal swapped
            if parent.path == self.root and name == victim.name and not swapped:
                swapped = True
                os.rename(victim, self.root / "victim-original")
                self._junction(victim, self.outside)
            return original_pin(pin_set, parent, name, **kwargs)

        with mock.patch.object(orbit_windows_fs, "pin_source_child", side_effect=swap_before_pin):
            result = orbit_project_audit.scan_project(self.root)
        self.assertTrue(swapped, "The junction replacement must occur before the descendant pin")
        self.assertEqual(result["status"], "INCOMPLETE")
        self.assertEqual(result["summary"]["files"], 0)
        self.assertFalse(any("outside-secret.py" in path
                             for path in result["discovered"]["test_files"]))

    def test_structural_scan_never_uses_pathname_descendant_io(self):
        src = self.root / "src"
        src.mkdir()
        (src / "test_main.py").write_bytes(b"value = 1")
        fail = AssertionError("Unexpected pathname fallback or content read")
        with mock.patch.object(os, "scandir", side_effect=fail), \
                mock.patch.object(os, "read", side_effect=fail), \
                mock.patch.object(orbit_windows_fs, "open_regular_file_fd", side_effect=fail):
            result = orbit_project_audit.scan_project(self.root)
        self.assertEqual(result["status"], "SCANNED")
        self.assertEqual(result["discovered"]["test_files"], ["src/test_main.py"])
        self.assertFalse(result["source_contents_read"])

    def test_mcp_structural_scan_blocks_metadata_on_reparse_root_selection(self):
        alias = self.root / "junction"
        outside_root = self.outside / "nested"
        outside_root.mkdir()
        (outside_root / "README.md").write_text("not a selected project", encoding="utf-8")
        self._junction(alias, self.outside)
        args = {"project_root": str(alias / "nested"), "project": "sample"}
        self.assertEqual(orbit_mcp.project_root(args), outside_root)
        with mock.patch.object(orbit_mcp, "snapshot", side_effect=AssertionError("checkpoint read")), \
                mock.patch.object(orbit_windows_fs, "source_directory_entries") as entries:
            result = orbit_mcp.scan(args)
        entries.assert_not_called()
        self.assertEqual(result["project_audit"]["scan_mode"], "BLOCKED_UNSAFE_WINDOWS_PATH_TRAVERSAL")
        self.assertEqual(result["docs_found"], [])
        self.assertEqual(result["checkpoint"]["revision"], "UNAVAILABLE")

    def test_mcp_structural_scan_keeps_ancillary_reads_inside_project(self):
        (self.root / "README.md").write_text("sample", encoding="utf-8")
        (self.outside / "STATE.md").write_text("external checkpoint", encoding="utf-8")
        self._junction(self.root / ".orbit", self.outside)
        args = {"project_root": str(self.root), "project": "sample"}
        with mock.patch.object(orbit_mcp, "snapshot", side_effect=AssertionError("pathname read")):
            result = orbit_mcp.scan(args)
        self.assertEqual(result["docs_found"], ["README.md"])
        self.assertEqual(result["checkpoint"]["revision"], "UNAVAILABLE")
        self.assertEqual(result["checkpoint"]["content"], "")

    def test_mcp_structural_scan_reads_regular_local_checkpoint(self):
        args = {"project_root": str(self.root), "project": "sample"}
        self.assertEqual(orbit_mcp.scan(args)["checkpoint"]["revision"], "MISSING")
        folder = self.root / ".orbit"
        folder.mkdir()
        (folder / "STATE.md").write_bytes(b"checkpoint\r\nline\r\n")
        result = orbit_mcp.scan(args)
        self.assertIn(".orbit/STATE.md", result["docs_found"])
        self.assertEqual(result["checkpoint"], orbit_mcp.snapshot(self.root))

    def test_source_scan_fails_closed_when_an_enumerated_directory_cannot_be_pinned(self):
        child = self.root / "child"
        child.mkdir()
        (child / "main.py").write_text("value = 1", encoding="utf-8")
        original = orbit_windows_fs.pin_source_child
        observed = []

        def stale_child(pins, parent, name, **kwargs):
            if parent.path == self.root and name == child.name:
                observed.extend(pins.handles)
                raise orbit_windows_fs.UnsafePathError("Synthetic child identity failure")
            return original(pins, parent, name, **kwargs)

        with mock.patch.object(orbit_windows_fs, "pin_source_child", side_effect=stale_child), \
                mock.patch.object(orbit_windows_fs, "open_source_file_fd") as open_file:
            result = orbit_source_audit.scan_source(self.root)
        open_file.assert_not_called()
        self.assertEqual(result["status"], "INCOMPLETE")
        self.assertEqual(result["unreadable_paths"], ["child"])
        self.assertFalse(result["source_contents_read"])
        self.assertTrue(observed)
        self.assertTrue(all(pin.closed for pin in observed))

    def test_source_scan_rejects_a_multiply_linked_file_without_reading(self):
        source = self.root / "main.py"
        source.write_text("value = 1", encoding="utf-8")
        os.link(source, self.root / "linked.py")
        result = orbit_source_audit.scan_source(self.root)
        self.assertEqual(result["status"], "INCOMPLETE")
        self.assertEqual(set(result["unreadable_paths"]), {"main.py", "linked.py"})
        self.assertEqual(result["summary"]["source_bytes_read"], 0)

    def test_source_scan_revalidates_file_identity_before_reading(self):
        (self.root / "main.py").write_text("value = 1", encoding="utf-8")
        original = orbit_windows_fs.open_source_file_fd
        calls = 0

        def open_file(parent, name):
            nonlocal calls
            calls += 1
            fd, (volume, file_id) = original(parent, name)
            if calls == 2:
                file_id = bytes([file_id[0] ^ 1]) + file_id[1:]
            return fd, (volume, file_id)

        with mock.patch.object(orbit_windows_fs, "open_source_file_fd", side_effect=open_file):
            result = orbit_source_audit.scan_source(self.root)
        self.assertEqual(calls, 2)
        self.assertEqual(result["status"], "INCOMPLETE")
        self.assertEqual(result["unreadable_paths"], ["main.py"])
        self.assertEqual(result["summary"]["source_bytes_read"], 0)

    def test_source_scan_has_no_pathname_enumeration_or_leaf_fallback(self):
        nested = self.root / "src"
        nested.mkdir()
        contents = b"value = 1"
        (nested / "main.py").write_bytes(contents)
        fail = AssertionError("Source audit unexpectedly used a pathname operation")
        with mock.patch.object(os, "scandir", side_effect=fail), \
                mock.patch.object(orbit_windows_fs, "pin_directory_chain", side_effect=fail), \
                mock.patch.object(orbit_windows_fs, "open_regular_file_fd", side_effect=fail):
            result = orbit_source_audit.scan_source(self.root)
        self.assertEqual(result["status"], "SCANNED")
        self.assertEqual(result["summary"]["source_files"], 1)
        self.assertEqual(result["summary"]["source_bytes_read"], len(contents))

    def test_source_scan_holds_a_directory_open_until_the_read_finishes(self):
        child = self.root / "src"
        child.mkdir()
        (child / "main.py").write_text("value = 1", encoding="utf-8")
        original = orbit_windows_fs.open_source_file_fd
        observed = []

        def open_file(parent, name):
            if parent.path == child:
                observed.append(parent)
                with self.assertRaises(PermissionError):
                    child.rename(self.root / "renamed")
            return original(parent, name)

        with mock.patch.object(orbit_windows_fs, "open_source_file_fd", side_effect=open_file):
            result = orbit_source_audit.scan_source(self.root)
        self.assertEqual(result["status"], "SCANNED")
        self.assertEqual(result["summary"]["source_files"], 1)
        self.assertEqual(len(observed), 2)
        self.assertTrue(all(pin.closed for pin in observed))
        child.rename(self.root / "renamed")

    def test_source_scan_blocks_unverified_volume_without_enumerating(self):
        with mock.patch.object(orbit_windows_fs, "_GetDriveTypeW", return_value=4), \
                mock.patch.object(orbit_windows_fs, "_open_handle") as open_anchor:
            result = orbit_source_audit.scan_source(self.root)
        open_anchor.assert_not_called()
        self.assertEqual(result["scan_mode"], "BLOCKED_UNSAFE_WINDOWS_PATH_TRAVERSAL")
        self.assertIsNone(result["inventory_snapshot_sha256"])
        self.assertFalse(result["source_contents_read"])

    def test_mcp_source_scan_rejects_reparse_ancestor_in_original_selection(self):
        canonical = self.root / "nested"
        canonical.mkdir()
        alias = Path(self.temp.name) / "alias"
        self._junction(alias, self.root)
        conn = sqlite3.connect(":memory:")
        self.addCleanup(conn.close)
        args = {"project_root": str(alias / "nested"), "project": "sample",
                "action": "source_reconcile", "confirm_read": True}
        self.assertEqual(orbit_mcp.project_root(args), canonical.resolve())
        with mock.patch.object(orbit_mcp, "source_snapshot_key", return_value=b"k" * 32), \
                mock.patch.object(orbit_windows_fs, "source_directory_entries") as entries:
            result = orbit_mcp.execute(conn, "orbit_project_findings", args)["source_audit"]
        entries.assert_not_called()
        self.assertEqual(result["scan_mode"], "BLOCKED_UNSAFE_WINDOWS_PATH_TRAVERSAL")
        self.assertFalse(result["source_contents_read"])

    def test_safe_structural_and_source_scans_work(self):
        (self.root / "src").mkdir()
        (self.root / "tests").mkdir()
        (self.root / "README.md").write_text("# sample", encoding="utf-8")
        (self.root / "src" / "main.py").write_text(
            "value = eval(user_input)\n", encoding="utf-8"
        )
        (self.root / "tests" / "test_main.py").write_text(
            "def test_main(): pass\n", encoding="utf-8"
        )
        structural = orbit_project_audit.scan_project(self.root)
        self.assertEqual(structural["status"], "SCANNED")
        self.assertEqual(structural["summary"]["source_files"], 2)
        source = orbit_source_audit.scan_source(self.root)
        self.assertEqual(source["status"], "SCANNED")
        self.assertEqual(source["summary"]["source_files"], 2)
        self.assertTrue(any(x["id"].startswith("SOURCE_DYNAMIC_CODE_")
                            for x in source["findings"]))

    def _confirmed_candidate_args(self):
        return {
            "role": "specialist-qa",
            "mission": "Review test architecture and improve deterministic test coverage.",
            "acceptance": "Deliver a reviewed test matrix with reproducible passing evidence.",
            "resource_review": "Inspect existing project test tools before proposing new dependencies.",
            "confirm_write": True,
        }
    def test_candidate_write_is_exclusive_and_project_scoped(self):
        args = self._confirmed_candidate_args()
        result = orbit_agent_factory.candidate(self.root, "sample", args)
        self.assertEqual(result["status"], "AGENT_CANDIDATE_DRAFTED")
        path = self.root / ".orbit" / "agent-candidates" / "orbit-specialist-qa" / "AGENT.md"
        self.assertTrue(path.is_file())
        self.assertIn("Candidate specialist", path.read_text(encoding="utf-8"))
        again = orbit_agent_factory.candidate(self.root, "sample", args)
        self.assertEqual(again["status"], "HOLD_EXISTING_CANDIDATE")

    def test_candidate_writer_has_no_pathname_fallback(self):
        fail = AssertionError("Unexpected pathname operation")
        with mock.patch.object(orbit_windows_fs, "safe_exists", side_effect=fail), \
                mock.patch.object(orbit_windows_fs, "create_directory", side_effect=fail), \
                mock.patch.object(orbit_windows_fs, "write_new_file", side_effect=fail):
            outcome = orbit_agent_factory.candidate(self.root, "sample", self._confirmed_candidate_args())
        self.assertEqual(outcome["status"], "AGENT_CANDIDATE_DRAFTED")

    def test_candidate_refuses_reparse_parent_before_relative_creation(self):
        parent = self.root / ".orbit"
        parent.mkdir()
        victim = parent / "agent-candidates"
        victim.mkdir()
        original = orbit_windows_fs.pin_or_create_child

        def pin_parent(pins, directory, name):
            if name == "agent-candidates":
                victim.rename(parent / "original")
                self._junction(victim, self.outside)
            return original(pins, directory, name)

        with mock.patch.object(orbit_windows_fs, "pin_or_create_child", side_effect=pin_parent):
            result = orbit_agent_factory.candidate(self.root, "sample", self._confirmed_candidate_args())
        self.assertEqual(result["status"], "HOLD_UNSAFE_CANDIDATE_PATH")
        self.assertEqual(list(self.outside.iterdir()), [])

    def test_candidate_failed_write_rolls_back_only_the_exclusive_leaf(self):
        with mock.patch.object(os, "fsync", side_effect=OSError("fixture fsync failure")):
            result = orbit_agent_factory.candidate(self.root, "sample", self._confirmed_candidate_args())
        self.assertEqual(result["status"], "HOLD_CANDIDATE_WRITE_FAILED")
        self.assertTrue(result["rolled_back"])
        self.assertFalse(result["partial_file_may_exist"])
        self.assertTrue(result["state_written"])  # Newly created local directories remain.
        candidate = self.root / ".orbit/agent-candidates/orbit-specialist-qa/AGENT.md"
        self.assertFalse(candidate.exists())

    def test_ensure_directories_and_new_file_rejects_overwrite(self):
        pins, parent = orbit_windows_fs.ensure_directories(
            self.root, (".orbit", "safe", "child")
        )
        self.addCleanup(pins.close)
        target = parent / "data.txt"
        orbit_windows_fs.write_new_file(target, "one")
        with self.assertRaises(FileExistsError):
            orbit_windows_fs.write_new_file(target, "two")
        self.assertEqual(target.read_text(encoding="utf-8"), "one")

    def test_mcp_security_review_rejects_reparse_ancestor_in_original_selection(self):
        canonical = self.root / "nested"
        canonical.mkdir()
        (canonical / "secret.py").write_text("api_key = 'supersecretvalue1234'\n", encoding="utf-8")
        alias = Path(self.temp.name) / "sec-alias"
        self._junction(alias, self.root)
        conn = sqlite3.connect(":memory:")
        self.addCleanup(conn.close)
        args = {
            "project_root": str(alias / "nested"),
            "project": "sample",
            "objective": "Review API security",
            "project_profile": {"product_type": "api-service"},
            "permission_state": "APPROVED",
            "scan_source": True,
        }
        result = orbit_mcp.execute(conn, "orbit_security_review_plan", args)
        scan = result["static_scan"]
        self.assertEqual(scan["status"], "HOLD_UNSAFE_PROJECT_PATH")
        self.assertEqual(scan["findings"], [])
        self.assertEqual(scan["source_files_scanned"], 0)
        self.assertIsNone(scan["source_snapshot_sha256"])

    def test_mcp_visual_inventory_rejects_reparse_ancestor_in_original_selection(self):
        canonical = self.root / "nested"
        canonical.mkdir()
        src = canonical / "src"
        src.mkdir()
        (src / "App.tsx").write_text("export const App = () => null;\n", encoding="utf-8")
        alias = Path(self.temp.name) / "ui-alias"
        self._junction(alias, self.root)
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        self.addCleanup(conn.close)
        import orbit_intake
        orbit_intake.setup(conn)
        args = {
            "project_root": str(alias / "nested"),
            "project": "sample",
            "product_type": "web-app",
            "include_ui_inventory": True,
        }
        with self.assertRaisesRegex(ValueError, "pin the project root safely"):
            orbit_mcp.execute(conn, "orbit_decision_route", args)

    def test_visual_pin_root_rejects_unc_and_non_fixed_volumes(self):
        unc = Path(r"\\127.0.0.1\C$\Windows")
        with mock.patch.object(orbit_specialists, "_visual_win_api", wraps=orbit_specialists._visual_win_api) as api_spy:
            with self.assertRaises(orbit_specialists.UnsafeVisualSourceError):
                orbit_specialists._visual_pin_root(unc)
        api_spy.assert_called()
        # Non-fixed drive type (e.g. DRIVE_REMOTE=4) fails closed before opening handles.
        ctypes_mod, wintypes, kernel32, *rest = orbit_specialists._visual_win_api()
        with mock.patch.object(kernel32, "GetDriveTypeW", return_value=4), \
                mock.patch.object(kernel32, "CreateFileW") as create_file:
            with self.assertRaises(orbit_specialists.UnsafeVisualSourceError):
                orbit_specialists._visual_pin_root(self.root)
        create_file.assert_not_called()

    def test_mcp_project_root_and_scanners_reject_dotdot_segments(self):
        canonical = self.root / "nested"
        canonical.mkdir()
        (canonical / "app.py").write_text("x = 1\n", encoding="utf-8")
        alias = Path(self.temp.name) / "dotdot-alias"
        self._junction(alias, self.outside)
        dotdot_path = str(alias) + "\\..\\" + self.root.name + "\\nested"
        with self.assertRaisesRegex(ValueError, "normalized"):
            orbit_mcp.project_root({"project_root": dotdot_path})
        sec = orbit_security_review.scan_project(
            canonical, permission_state="APPROVED", windows_requested_root=Path(dotdot_path)
        )
        self.assertEqual(sec["status"], "HOLD_UNSAFE_PROJECT_PATH")
        self.assertEqual(sec["source_files_scanned"], 0)
        with self.assertRaises(ValueError):
            orbit_specialists.scan_visual_project(canonical, windows_requested_root=Path(dotdot_path))

    def test_security_review_and_visual_scan_report_skipped_reparse_and_unreadable_dirs(self):
        (self.root / "app.py").write_text("x = 1\n", encoding="utf-8")
        (self.outside / "secret.py").write_text("api_key = 'supersecretvalue1234'\n", encoding="utf-8")
        (self.root / "src").mkdir()
        (self.root / "src" / "App.tsx").write_text("export const App = () => null;\n", encoding="utf-8")
        self._junction(self.root / "src_link", self.outside)
        sec = orbit_security_review.scan_project(
            self.root, permission_state="APPROVED", windows_requested_root=self.root
        )
        self.assertIn("SYMLINK_OR_REPARSE_SKIPPED", sec["partial_reasons"])
        self.assertEqual(sec["findings"], [])
        vis = orbit_specialists.scan_visual_project(self.root, windows_requested_root=self.root)
        self.assertIn("SYMLINK_OR_REPARSE_SKIPPED", vis["partial_reasons"])
        raced_dir = self.root / "raced_dir"
        raced_dir.mkdir()
        original = orbit_specialists._visual_win_open_relative

        def race_child(parent, name, *, directory, **kwargs):
            if directory and name == "raced_dir":
                raise orbit_specialists.UnsafeVisualSourceError("Simulated race")
            return original(parent, name, directory=directory, **kwargs)

        with mock.patch.object(orbit_specialists, "_visual_win_open_relative", side_effect=race_child):
            sec_raced = orbit_security_review.scan_project(
                self.root, permission_state="APPROVED", windows_requested_root=self.root
            )
        self.assertIn("UNREADABLE_DIRECTORY", sec_raced["partial_reasons"])

    def test_mcp_checkpoint_rejects_windows_orbit_junction(self):
        self._junction(self.root / ".orbit", self.outside)
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        self.addCleanup(conn.close)
        with self.assertRaisesRegex(ValueError, "reparse"):
            orbit_mcp.snapshot(self.root)
        args = {
            "project_root": str(self.root),
            "project": "sample",
            "milestone": "m1",
            "gate": "g1",
            "last_result": "PASS",
            "last_step": "s1",
            "next_step": "s2",
            "evidence": "e1",
            "confirm_write": True,
            "expected_revision": "MISSING",
        }
        with self.assertRaisesRegex(ValueError, "reparse"):
            orbit_mcp.execute(conn, "orbit_project_checkpoint", args)
        self.assertEqual(list(self.outside.iterdir()), [])

    def test_mcp_compact_resume_rejects_windows_junction_root(self):
        (self.outside / ".orbit").mkdir()
        (self.outside / ".orbit" / "STATE.md").write_text(
            "<!-- ORBIT_NATIVE_CHECKPOINT_START -->\n"
            "Project: sample\n"
            "Milestone: leaked\n"
            "<!-- ORBIT_NATIVE_CHECKPOINT_END -->\n",
            encoding="utf-8",
        )
        junc = self.root / "junc"
        self._junction(junc, self.outside)
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        self.addCleanup(conn.close)
        with self.assertRaisesRegex(ValueError, "reparse"):
            orbit_mcp.execute(
                conn,
                "orbit_project_resume",
                {"project_root": str(junc), "project": "sample", "compact": True},
            )
        self.assertIn("<!-- ORBIT_NATIVE_CHECKPOINT_START -->", (self.outside / ".orbit" / "STATE.md").read_text(encoding="utf-8"))

    def test_build_advance_checkpoint_rejects_windows_orbit_and_root_junctions(self):
        import json
        import orbit_build

        (self.root / "main.py").write_text("x = 1\n", encoding="utf-8")
        (self.outside / "main.py").write_text("x = 2\n", encoding="utf-8")
        (self.outside / ".orbit").mkdir()
        (self.outside / ".orbit" / "STATE.md").write_text(
            "<!-- ORBIT_NATIVE_CHECKPOINT_START -->\n"
            "Project: sample\n"
            "<!-- ORBIT_NATIVE_CHECKPOINT_END -->\n",
            encoding="utf-8",
        )
        self._junction(self.root / ".orbit", self.outside / ".orbit")
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        self.addCleanup(conn.close)
        orbit_build.setup(conn)

        verify_evidence = json.dumps({
            "commands": [{"command": "unittest", "exit_code": 0}],
            "edge_cases": ["junction"],
            "security": ["checked"],
        })
        begun = orbit_build.begin(conn, self.root, {
            "project": "sample", "build_id": "b1", "objective": "Test checkpoint containment",
            "change_kind": "fix", "baseline_reference": "observed-in-test", "confirm_write": True,
        })
        rev = begun["run"]["revision"]
        for evidence in (
            "Implemented fix in test",
            verify_evidence,
            "Independent review complete",
        ):
            res = orbit_build.advance(conn, self.root, {
                "project": "sample", "build_id": "b1", "expected_revision": rev,
                "outcome": "PASS", "evidence": evidence, "confirm_write": True,
            })
            rev = res["run"]["revision"]
        self.assertEqual(res["run"]["stage"], "CHECKPOINT")

        # 1. Direct .orbit junction inside project root must fail closed
        with self.assertRaisesRegex(ValueError, "reparse"):
            orbit_build.advance(conn, self.root, {
                "project": "sample", "build_id": "b1", "expected_revision": rev,
                "outcome": "PASS", "evidence": "checkpointed", "confirm_write": True,
            })

        # 2. Junction project_root passed through orbit_mcp orbit_build_advance must fail closed
        junc = self.root / "junc"
        self._junction(junc, self.outside)
        begun_out = orbit_build.begin(conn, self.outside, {
            "project": "sample", "build_id": "b2", "objective": "Test junction root containment",
            "change_kind": "fix", "baseline_reference": "observed-in-test", "confirm_write": True,
        })
        rev_out = begun_out["run"]["revision"]
        for evidence in (
            "Implemented fix in test",
            verify_evidence,
            "Independent review complete",
        ):
            res = orbit_build.advance(conn, self.outside, {
                "project": "sample", "build_id": "b2", "expected_revision": rev_out,
                "outcome": "PASS", "evidence": evidence, "confirm_write": True,
            })
            rev_out = res["run"]["revision"]
        self.assertEqual(res["run"]["stage"], "CHECKPOINT")
        with self.assertRaisesRegex(ValueError, "reparse"):
            orbit_mcp.execute(conn, "orbit_build_advance", {
                "project_root": str(junc), "project": "sample", "build_id": "b2",
                "expected_revision": rev_out, "outcome": "PASS",
                "evidence": "checkpointed", "confirm_write": True,
            })

    def test_read_project_relative_text_accepts_ntfs_short_spelling_when_unpinned(self):
        import ctypes
        from ctypes import wintypes

        project = self.root / "Long Checkpoint Fixture"
        (project / ".orbit").mkdir(parents=True)
        (project / ".orbit" / "STATE.md").write_text(
            "<!-- ORBIT_NATIVE_CHECKPOINT_START -->\nProject: sample\n<!-- ORBIT_NATIVE_CHECKPOINT_END -->\n",
            encoding="utf-8",
        )
        get_short_path = ctypes.WinDLL("kernel32", use_last_error=True).GetShortPathNameW
        get_short_path.argtypes = [wintypes.LPCWSTR, wintypes.LPWSTR, wintypes.DWORD]
        get_short_path.restype = wintypes.DWORD
        buf = ctypes.create_unicode_buffer(32768)
        count = get_short_path(str(project), buf, len(buf))
        if not count:
            self.skipTest("GetShortPathNameW unavailable")
        short_project = Path(buf.value)
        text = orbit_windows_fs.read_project_relative_text(short_project, (".orbit", "STATE.md"))
        self.assertIn("Project: sample", text)

    def test_practice_skill_draft_rejects_windows_orbit_and_root_junctions(self):
        import orbit_evidence
        import orbit_tasks

        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        self.addCleanup(conn.close)
        orbit_tasks.setup(conn)
        orbit_evidence.setup(conn)

        for idx, root in enumerate((self.root, self.outside)):
            for tkey in (f"t1-{idx}", f"t2-{idx}"):
                conn.execute(
                    """INSERT INTO orbit_agent_tasks(
                       project,project_root,task_key,step,role,goal,reason,write_paths,
                       depends_on,status,revision,created_at,updated_at,review_evidence)
                       VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    ("sample", str(root), tkey, "verification", "qa",
                     "Verify behavior", "Fixture", "[]", "[]", "REVIEW_ACCEPTED",
                     1, "2026-01-01T00:00:00+00:00", "2026-01-01T00:00:00+00:00", "ok"),
                )
        conn.commit()

        s1 = orbit_evidence.practice_suggest(conn, self.root, "sample", {})
        key1 = s1["candidates"][0]["practice_key"]
        orbit_evidence.practice_review(conn, self.root, "sample", {
            "practice_key": key1, "action": "approve",
            "practice_text": "Verify test evidence before accepting a candidate change.",
            "rationale": "Repeated across two accepted tasks.",
            "confirm_write": True,
        })
        self._junction(self.root / ".orbit", self.outside)
        with self.assertRaisesRegex(ValueError, "Unsafe skill"):
            orbit_evidence.practice_review(conn, self.root, "sample", {
                "practice_key": key1, "action": "draft_skill",
                "expected_revision": 1, "confirm_write": True,
            })
        self.assertEqual(list(self.outside.iterdir()), [])

        s2 = orbit_evidence.practice_suggest(conn, self.outside, "sample", {})
        key2 = s2["candidates"][0]["practice_key"]
        orbit_evidence.practice_review(conn, self.outside, "sample", {
            "practice_key": key2, "action": "approve",
            "practice_text": "Verify test evidence before accepting a candidate change.",
            "rationale": "Repeated across two accepted tasks.",
            "confirm_write": True,
        })
        junc = self.root / "junc"
        self._junction(junc, self.outside)
        with self.assertRaisesRegex(ValueError, "Unsafe skill"):
            orbit_mcp.execute(conn, "orbit_practice_review", {
                "project_root": str(junc), "project": "sample",
                "practice_key": key2, "action": "draft_skill",
                "expected_revision": 1, "confirm_write": True,
            })
        self.assertEqual(list(self.outside.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
