"""Native Windows DPAPI source-snapshot key storage and recovery tests."""
from concurrent.futures import ThreadPoolExecutor
import ctypes
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

RUNTIME = Path(__file__).resolve().parents[1] / "source" / "runtime"
sys.path.insert(0, str(RUNTIME))
import orbit_windows_key as store
import orbit_windows_fs as winfs


class TrustedObjectOwnerPolicyTests(unittest.TestCase):
    def setUp(self):
        self.equal_sid = lambda left, right: left == right

    def test_current_user_owner_is_accepted(self):
        self.assertTrue(store._is_trusted_object_owner(
            "user", "user", "untrusted-group", ("administrators", "system"),
            self.equal_sid,
        ))

    def test_explicitly_trusted_token_owner_group_is_accepted(self):
        self.assertTrue(store._is_trusted_object_owner(
            "administrators", "user", "administrators", ("administrators", "system"),
            self.equal_sid,
        ))

    def test_untrusted_default_owner_group_is_rejected(self):
        self.assertFalse(store._is_trusted_object_owner(
            "custom-group", "user", "custom-group", ("administrators", "system"),
            self.equal_sid,
        ))

    def test_trusted_group_is_rejected_when_not_the_token_default_owner(self):
        self.assertFalse(store._is_trusted_object_owner(
            "administrators", "user", "user", ("administrators", "system"),
            self.equal_sid,
        ))


@unittest.skipUnless(os.name == "nt", "Windows DPAPI and NTFS required")
class WindowsSourceKeyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="orbit source key ", dir=os.environ["LOCALAPPDATA"])
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.db_dir = self.root / "db"
        self.db_dir.mkdir()
        self.db = self.db_dir / "memory.sqlite3"
        self.db.write_bytes(b"disposable sqlite placeholder")
        self.key_file = self.db_dir / store.KEY_NAME
        self.protected_key_file = self.db_dir / store.PROTECTED_KEY_NAME
        self.env = mock.patch.dict(os.environ, {"ORBIT_LOCAL_DB": str(self.db)})
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_new_key_is_current_user_dpapi_blob_and_persists(self):
        key = store.load_windows_key(self.db)
        self.assertIsInstance(key, bytes)
        self.assertEqual(len(key), 32)
        payload = self.protected_key_file.read_bytes()
        self.assertTrue(payload.startswith(store.MAGIC))
        self.assertNotEqual(payload, key)
        self.assertFalse(self.key_file.exists())
        self.assertEqual(store.load_windows_key(self.db), key)
        self.assertEqual(self.protected_key_file.read_bytes(), payload)

    def test_legacy_raw_key_migrates_to_dpapi_sidecar_without_changing_snapshot_key(
        self,
    ):
        import orbit_source_audit
        project = self.root / "project"
        project.mkdir()
        (project / "main.py").write_text("value = 1\n", encoding="utf-8")
        legacy = bytes(range(32))
        before = orbit_source_audit.scan_source(project, legacy)
        self.key_file.write_bytes(legacy)
        recovered = store.load_windows_key(self.db)
        self.assertEqual(recovered, legacy)
        payload = self.protected_key_file.read_bytes()
        self.assertTrue(payload.startswith(store.MAGIC))
        self.assertNotEqual(payload, legacy)
        self.assertEqual(self.key_file.read_bytes(), legacy)  # rollback-compatible copy
        self.assertEqual(store.load_windows_key(self.db), legacy)
        self.assertEqual(store._unprotect(payload), legacy)
        after = orbit_source_audit.scan_source(project, recovered)
        self.assertEqual(after["inventory_snapshot_sha256"],
                         before["inventory_snapshot_sha256"])

    def test_legacy_key_survives_failed_dpapi_sidecar_creation(self):
        legacy = bytes(range(32))
        self.key_file.write_bytes(legacy)
        with mock.patch.object(store, "_create_protected_key",
                               side_effect=OSError("simulated interrupted sidecar creation")):
            self.assertIsNone(store.load_windows_key(self.db))
        self.assertEqual(self.key_file.read_bytes(), legacy)
        self.assertFalse(self.protected_key_file.exists())

    def test_concurrent_legacy_migration_preserves_the_same_key(self):
        legacy = bytes(range(32))
        self.key_file.write_bytes(legacy)
        with ThreadPoolExecutor(max_workers=2) as pool:
            first, second = pool.map(store.load_windows_key, (self.db, self.db))
        self.assertEqual(first, legacy)
        self.assertEqual(second, legacy)
        payload = self.protected_key_file.read_bytes()
        self.assertTrue(payload.startswith(store.MAGIC))
        self.assertEqual(store._unprotect(payload), legacy)
        self.assertEqual(self.key_file.read_bytes(), legacy)
        self.assertEqual(store.load_windows_key(self.db), legacy)

    def test_interrupted_sidecar_flush_removes_partial_file(self):
        with mock.patch.object(store.os, "fsync", side_effect=OSError("simulated flush failure")):
            self.assertIsNone(store.load_windows_key(self.db))
        self.assertFalse(self.protected_key_file.exists())
        self.assertFalse(self.key_file.exists())

    def test_new_key_is_not_published_when_exclusive_sidecar_creation_fails(self):
        with mock.patch.object(store, "_create_protected_key",
                               side_effect=OSError("simulated interrupted creation")):
            self.assertIsNone(store.load_windows_key(self.db))
        self.assertFalse(self.protected_key_file.exists())
        self.assertFalse(self.key_file.exists())
        self.assertEqual(list(self.db_dir.glob(".source-snapshot-*.tmp")), [])

    def test_concurrent_creators_read_the_same_complete_key(self):
        with ThreadPoolExecutor(max_workers=2) as pool:
            first, second = pool.map(store.load_windows_key, (self.db, self.db))
        self.assertIsInstance(first, bytes)
        self.assertEqual(len(first), 32)
        self.assertEqual(first, second)
        self.assertEqual(store._unprotect(self.protected_key_file.read_bytes()), first)

    def test_corrupt_dpapi_blob_fails_closed_without_replacement(self):
        legacy = bytes(range(32))
        corrupt = store.MAGIC + b"not-a-dpapi-blob"
        self.key_file.write_bytes(legacy)
        self.protected_key_file.write_bytes(corrupt)
        self.assertIsNone(store.load_windows_key(self.db))
        self.assertEqual(self.protected_key_file.read_bytes(), corrupt)
        self.assertEqual(self.key_file.read_bytes(), legacy)

    def test_mismatched_dpapi_sidecar_and_legacy_copy_fail_closed(self):
        legacy = bytes(range(32))
        different = bytes(reversed(range(32)))
        protected = store._protect(different)
        self.key_file.write_bytes(legacy)
        self.protected_key_file.write_bytes(protected)
        self.assertIsNone(store.load_windows_key(self.db))
        self.assertEqual(self.key_file.read_bytes(), legacy)
        self.assertEqual(self.protected_key_file.read_bytes(), protected)

    def test_non_32_byte_legacy_file_fails_closed_without_replacement(self):
        malformed = b"old-key-is-not-32-bytes"
        self.key_file.write_bytes(malformed)
        self.assertIsNone(store.load_windows_key(self.db))
        self.assertEqual(self.key_file.read_bytes(), malformed)

    def test_hard_linked_database_is_rejected(self):
        alias = self.db_dir / "database-alias.sqlite3"
        try:
            os.link(self.db, alias)
        except OSError as exc:
            self.skipTest(f"Filesystem does not permit disposable hard links: {exc}")
        self.assertIsNone(store.load_windows_key(self.db))
        self.assertFalse(self.key_file.exists())
        self.assertFalse(self.protected_key_file.exists())

    def test_hard_linked_key_file_is_rejected_without_replacing_legacy_bytes(self):
        legacy = bytes(range(32))
        self.key_file.write_bytes(legacy)
        alias = self.db_dir / "key-alias"
        os.link(self.key_file, alias)
        self.assertIsNone(store.load_windows_key(self.db))
        self.assertEqual(self.key_file.read_bytes(), legacy)

    def test_hard_linked_dpapi_sidecar_is_rejected_without_replacement(self):
        payload = store._protect(bytes(range(32)))
        self.protected_key_file.write_bytes(payload)
        alias = self.db_dir / "sidecar-alias"
        os.link(self.protected_key_file, alias)
        self.assertIsNone(store.load_windows_key(self.db))
        self.assertEqual(self.protected_key_file.read_bytes(), payload)
        self.assertTrue(alias.exists())

    def test_key_file_with_untrusted_write_access_is_rejected(self):
        payload = store._protect(bytes(range(32)))
        self.protected_key_file.write_bytes(payload)
        grant = subprocess.run(
            ["icacls.exe", str(self.protected_key_file), "/grant", "*S-1-1-0:M"],
            capture_output=True, text=True, timeout=15,
        )
        if grant.returncode:
            self.skipTest(f"Disposable key-file DACL setup unavailable: {grant.stderr}")
        self.assertIsNone(store.load_windows_key(self.db))
        self.assertEqual(self.protected_key_file.read_bytes(), payload)

    def test_database_parent_junction_is_rejected(self):
        alias_parent = self.root / "db-alias"
        result = subprocess.run(
            ["cmd.exe", "/d", "/c", "mklink", "/J", str(alias_parent), str(self.db_dir)],
            capture_output=True, text=True, timeout=15,
        )
        if result.returncode:
            self.skipTest(f"Disposable junction creation unavailable: {result.stderr}")
        alias_db = alias_parent / self.db.name
        self.assertIsNone(store.load_windows_key(alias_db))
        self.assertFalse(self.key_file.exists())

    def test_parent_with_untrusted_write_access_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix="orbit unsafe key ",
                                         dir=os.environ["LOCALAPPDATA"]) as folder:
            parent = Path(folder) / "db"
            parent.mkdir()
            grant = subprocess.run(
                ["icacls.exe", str(parent), "/grant", "*S-1-1-0:(OI)(CI)M"],
                capture_output=True, text=True, timeout=15,
            )
            if grant.returncode:
                self.skipTest(f"Disposable DACL setup unavailable: {grant.stderr}")
            db = parent / "memory.sqlite3"
            db.write_bytes(b"disposable")
            self.assertIsNone(store.load_windows_key(db))
            self.assertFalse((parent / store.KEY_NAME).exists())
            self.assertFalse((parent / store.PROTECTED_KEY_NAME).exists())

    def _open_raw_handle(self, path, access, share, *, directory=False):
        flags = winfs._FILE_FLAG_OPEN_REPARSE_POINT
        if directory:
            flags |= winfs._FILE_FLAG_BACKUP_SEMANTICS
        handle = winfs._CreateFileW(
            winfs._win_path(path), access, share, None, winfs._OPEN_EXISTING, flags, None,
        )
        raw = ctypes.cast(handle, ctypes.c_void_p).value
        if raw == winfs._INVALID_HANDLE_VALUE or raw is None:
            return None, ctypes.get_last_error()
        return handle, 0

    def test_existing_key_writer_handle_blocks_key_admission(self):
        key = bytes(range(32))
        payload = store._protect(key)
        self.protected_key_file.write_bytes(payload)
        handle, error = self._open_raw_handle(self.protected_key_file, 0x40000000, 0x7)
        self.assertIsNotNone(handle, f"CreateFileW writer open failed: {error}")
        try:
            self.assertIsNone(store.load_windows_key(self.db))
            self.assertEqual(self.protected_key_file.read_bytes(), payload)
        finally:
            winfs._CloseHandle(handle)

    def test_key_reader_blocks_subsequent_writer_open(self):
        self.protected_key_file.write_bytes(store._protect(bytes(range(32))))
        fd = winfs.open_regular_file_fd(
            self.protected_key_file, share_write=False, share_delete=False
        )
        try:
            handle, error = self._open_raw_handle(
                self.protected_key_file, 0x40000000, 0x7
            )
            self.assertIsNone(handle)
            self.assertEqual(error, 32, "writer must fail with ERROR_SHARING_VIOLATION")
        finally:
            os.close(fd)

    def test_existing_parent_writer_handle_blocks_key_admission(self):
        handle, error = self._open_raw_handle(self.db_dir, 0x0002, 0x7, directory=True)
        self.assertIsNotNone(handle, f"CreateFileW directory writer open failed: {error}")
        try:
            self.assertIsNone(store.load_windows_key(self.db))
            self.assertFalse(self.key_file.exists())
            self.assertFalse(self.protected_key_file.exists())
        finally:
            winfs._CloseHandle(handle)

    def test_pinned_key_parent_blocks_subsequent_directory_writer_open(self):
        pins, _parent = winfs.pin_source_root(
            self.db_dir, expected_path=str(self.db_dir.resolve(strict=True)),
            deny_write_sharing=True,
        )
        with pins:
            handle, error = self._open_raw_handle(self.db_dir, 0x0002, 0x7, directory=True)
            if handle is not None:
                winfs._CloseHandle(handle)
            self.assertIsNone(handle)
            self.assertEqual(error, 32, "directory writer must fail with ERROR_SHARING_VIOLATION")

    def test_key_and_database_admission_use_only_pinned_relative_opens(self):
        # Reopening absolute paths after pinning the database directory would
        # re-traverse ancestors that intentionally allow compatible write opens.
        with mock.patch.object(
            winfs, "open_regular_file_fd",
            side_effect=AssertionError("pathname-based key/database open is forbidden"),
        ):
            key = store.load_windows_key(self.db)
        self.assertIsInstance(key, bytes)
        self.assertEqual(len(key), 32)
        self.assertEqual(store.load_windows_key(self.db), key)

    def test_key_parent_pin_does_not_exclude_ancestor_directory_writers(self):
        pins, _parent = winfs.pin_source_root(
            self.db_dir, expected_path=str(self.db_dir.resolve(strict=True)),
            deny_write_sharing=True,
        )
        with pins:
            handle, error = self._open_raw_handle(self.root, 0x0002, 0x7, directory=True)
            if handle is not None:
                winfs._CloseHandle(handle)
            self.assertIsNotNone(
                handle, f"ancestor directory writer should remain compatible: {error}"
            )

    def test_repeated_migration_downgrade_and_reupgrade_preserve_snapshot_digest(self):
        import orbit_source_audit
        project = self.root / "downgrade-project"
        project.mkdir()
        (project / "app.py").write_text("x = 42\n", encoding="utf-8")
        legacy = bytes(range(32))
        self.key_file.write_bytes(legacy)
        baseline = orbit_source_audit.scan_source(project, legacy)["inventory_snapshot_sha256"]

        # Upgrade 1: migrates to DPAPI sidecar while preserving legacy copy.
        first = store.load_windows_key(self.db)
        self.assertEqual(first, legacy)
        payload = self.protected_key_file.read_bytes()

        # Simulated downgrade: older binary reads source-snapshot.key directly.
        downgraded_key = self.key_file.read_bytes()
        self.assertEqual(
            orbit_source_audit.scan_source(project, downgraded_key)["inventory_snapshot_sha256"],
            baseline,
        )

        # Re-upgrade / restart: reloads and verifies exact match without rotating key.
        restarted = store.load_windows_key(self.db)
        self.assertEqual(restarted, legacy)
        self.assertEqual(self.protected_key_file.read_bytes(), payload)
        self.assertEqual(
            orbit_source_audit.scan_source(project, restarted)["inventory_snapshot_sha256"],
            baseline,
        )

    def test_dpapi_unavailable_and_wrong_user_fail_closed_no_plaintext_fallback(self):
        import orbit_mcp
        project = self.root / "fail-closed-project"
        project.mkdir()
        (project / "app.py").write_text("secret = False\n", encoding="utf-8")

        self.db.unlink()
        conn = orbit_mcp.db_connect()
        try:
            # Case 1: DPAPI Protect unavailable during new key creation -> hold without plaintext fallback.
            with mock.patch.object(store, "_protect", side_effect=OSError("DPAPI Protect unavailable")):
                self.assertIsNone(store.load_windows_key(self.db))
                res = orbit_mcp.execute(
                    conn,
                    "orbit_project_findings",
                    {
                        "project_root": str(project),
                        "project": "fail-closed-dpapi",
                        "action": "source_reconcile",
                        "confirm_read": True,
                        "confirm_write": True,
                    },
                )
            self.assertEqual(res["status"], "HOLD_SOURCE_SNAPSHOT_KEY_UNAVAILABLE")
            self.assertFalse(res["data_written"])
            self.assertFalse(self.key_file.exists())
            self.assertFalse(self.protected_key_file.exists())

            # Case 2: Wrong-user DPAPI Unprotect failure -> hold without replacing DPAPI blob or writing plaintext.
            foreign_blob = store._protect(bytes(range(32)))
            self.protected_key_file.write_bytes(foreign_blob)
            with mock.patch.object(store, "_unprotect", side_effect=OSError("DPAPI wrong user credentials")):
                self.assertIsNone(store.load_windows_key(self.db))
                res = orbit_mcp.execute(
                    conn,
                    "orbit_project_findings",
                    {
                        "project_root": str(project),
                        "project": "fail-closed-wrong-user",
                        "action": "source_reconcile",
                        "confirm_read": True,
                        "confirm_write": True,
                    },
                )
            self.assertEqual(res["status"], "HOLD_SOURCE_SNAPSHOT_KEY_UNAVAILABLE")
            self.assertFalse(res["data_written"])
            self.assertFalse(self.key_file.exists())
            self.assertEqual(self.protected_key_file.read_bytes(), foreign_blob)
        finally:
            conn.close()

    def test_live_wal_sqlite_connection_allows_key_creation_and_reload(self):
        import orbit_mcp
        self.db.unlink()
        conn = orbit_mcp.db_connect()
        try:
            conn.execute(
                "INSERT INTO memories(project, key, kind, summary, source, importance, status, evidence, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                ("wal-test", "k1", "FACT", "live wal active", "test", 3, "ACTIVE", "", "2026-12-04T00:00:00Z", "2026-12-04T00:00:00Z"),
            )
            key1 = store.load_windows_key(self.db)
            conn.commit()
            key2 = store.load_windows_key(self.db)
            self.assertIsInstance(key1, bytes)
            self.assertEqual(len(key1), 32)
            self.assertEqual(key1, key2)
        finally:
            conn.close()
