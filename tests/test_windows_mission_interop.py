"""Win32 same-account upgrade interoperability for the mission lock."""
from contextlib import contextmanager
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'scripts'), str(ROOT / 'source' / 'runtime')]
import orbit_autopilot_mission as mission


# Frozen copy of the pre-upgrade Win32 protocol; intentionally does not use
# any helper or constant from the implementation under test.
LEGACY = '''
import ctypes
from ctypes import wintypes
from contextlib import contextmanager
@contextmanager
def legacy(name):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW.argtypes = (wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR)
    kernel.CreateMutexW.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    handle = kernel.CreateMutexW(None, False, name)
    if not handle:
        yield "UNSAFE"
        return
    try:
        yield "HELD" if ctypes.get_last_error() == 183 else "ACQUIRED"
    finally:
        kernel.CloseHandle(handle)
'''
NATIVE = '''
import sys
import orbit_autopilot_mission as mission
with mission._mission_lock(sys.argv[1], "sample", "upgrade-test") as state:
    print(state)
'''


@unittest.skipUnless(os.name == 'nt', 'native Windows kernel mutex')
class WindowsMissionInteropTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='orbit-mission-upgrade-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        digest = hashlib.sha256('\0'.join((str(self.root), 'sample', 'upgrade-test')).encode()).hexdigest()
        self.legacy_name = 'Global\\orbit-mission-' + digest

    def child(self, script, argument):
        paths = repr([str(ROOT / 'scripts'), str(ROOT / 'source' / 'runtime')])
        result = subprocess.run([sys.executable, '-I', '-c', 'import sys; sys.path[:0] = ' + paths + '\n' + script,
                                 str(argument)], capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.strip()

    def test_legacy_holder_blocks_upgraded_child_and_release_reopens(self):
        namespace = {}
        exec(LEGACY, namespace)
        with namespace['legacy'](self.legacy_name) as state:
            self.assertEqual(state, 'ACQUIRED')
            self.assertEqual(self.child(NATIVE, self.root), 'HELD')
        self.assertEqual(self.child(NATIVE, self.root), 'ACQUIRED')

    def test_upgraded_holder_blocks_legacy_child_and_release_reopens(self):
        script = LEGACY + '\nimport sys\nwith legacy(sys.argv[1]) as state:\n    print(state)\n'
        with mission._mission_lock(self.root, 'sample', 'upgrade-test') as state:
            self.assertEqual(state, 'ACQUIRED')
            self.assertEqual(self.child(script, self.legacy_name), 'HELD')
        self.assertEqual(self.child(script, self.legacy_name), 'ACQUIRED')
