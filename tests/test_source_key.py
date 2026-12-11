import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest import mock

RUNTIME = Path(__file__).resolve().parents[1] / 'source' / 'runtime'
sys.path.insert(0, str(RUNTIME))
import orbit_mcp
import orbit_source_key as store


class UnsupportedPlatformSourceKeyTests(unittest.TestCase):
    def test_unverified_darwin_publication_fails_closed_without_creating_files(self):
        with tempfile.TemporaryDirectory() as temp:
            parent = Path(temp) / "private"
            parent.mkdir(mode=0o700)
            db = parent / "memory.sqlite3"
            with mock.patch.object(store.sys, "platform", "darwin"):
                self.assertIsNone(store.load_posix_key(db))
            self.assertEqual(list(parent.iterdir()), [])


@unittest.skipUnless(sys.platform.startswith('linux'), 'native Linux renameat2 coverage')
class PosixSourceKeyTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.db = self.root / 'private' / 'memory.sqlite3'
        self.db.parent.mkdir(mode=0o700)
        self.key = self.db.parent / store.KEY_NAME

    def test_two_publishers_observe_same_complete_key_and_exercise_hook(self):
        rendezvous = threading.Barrier(2, timeout=10)
        publish = store._publish_key

        def race(parent, temporary):
            candidate = self.key.parent / temporary
            self.assertEqual(candidate.stat().st_nlink, 1)
            self.assertEqual(candidate.stat().st_size, 32)
            self.assertFalse(self.key.exists())
            rendezvous.wait()
            return publish(parent, temporary)

        with mock.patch.object(store, '_publish_key', side_effect=race) as hook:
            with ThreadPoolExecutor(max_workers=2) as pool:
                first, second = pool.map(store.load_posix_key, [self.db, self.db])
            self.assertEqual(hook.call_count, 2)
        self.assertIsInstance(first, bytes)
        self.assertEqual(len(first), 32)
        self.assertEqual(first, second)
        self.assertEqual(first, self.key.read_bytes())
        self.assertEqual(self.key.stat().st_nlink, 1)
        self.assertEqual(list(self.key.parent.iterdir()), [self.key])

    def test_publication_failure_leaves_no_final_or_temporary_file(self):
        with mock.patch.object(store, '_publish_key', side_effect=OSError('unavailable')) as hook:
            self.assertIsNone(store.load_posix_key(self.db))
            hook.assert_called_once()
        self.assertEqual(list(self.key.parent.iterdir()), [])

    def test_keeps_legacy_key_bytes_and_refuses_an_untrusted_key(self):
        legacy = bytes(range(32))
        self.key.write_bytes(legacy)
        self.key.chmod(0o600)
        self.assertEqual(store.load_posix_key(self.db), legacy)
        other_name = self.key.with_name('test-link')
        other_name.hardlink_to(self.key)
        self.assertIsNone(store.load_posix_key(self.db))
        other_name.unlink()
        self.key.chmod(0o644)
        self.assertIsNone(store.load_posix_key(self.db))
        self.key.chmod(0o600)
        self.key.write_bytes(b'short')
        self.assertIsNone(store.load_posix_key(self.db))
        self.assertEqual(self.key.read_bytes(), b'short')

    def test_original_configured_parent_and_leaf_are_not_followed(self):
        alias = self.root / 'alias'
        alias.symlink_to(self.db.parent, target_is_directory=True)
        for selection in (alias / self.db.name, self.db):
            with self.subTest(selection=selection):
                if selection == self.db:
                    target = self.root / 'unrelated.sqlite3'
                    target.write_bytes(b'disposable')
                    self.db.symlink_to(target)
                with mock.patch.dict(os.environ, {'ORBIT_LOCAL_DB': str(selection)}):
                    self.assertIsNone(orbit_mcp.source_snapshot_key())
                self.assertFalse(self.key.exists())
        self.assertEqual(target.read_bytes(), b'disposable')

    def test_untrusted_ancestor_refused_without_mkdir(self):
        self.db.parent.chmod(0o777)
        self.assertIsNone(store.load_posix_key(self.db.parent / 'new' / self.db.name))
        self.assertEqual(list(self.db.parent.iterdir()), [])
