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

    def test_precreated_wrong_object_type_fails_closed(self):
        import ctypes
        from ctypes import wintypes
        kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel32.CreateEventW.argtypes = (wintypes.LPVOID, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR)
        kernel32.CreateEventW.restype = wintypes.HANDLE
        kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
        event = kernel32.CreateEventW(None, False, False, self.legacy_name)
        self.assertTrue(event)
        try:
            with mission._mission_lock(self.root, 'sample', 'upgrade-test') as state:
                self.assertEqual(state, mission.LOCK_UNSAFE)
        finally:
            kernel32.CloseHandle(event)

    def test_precreated_restrictive_dacl_mutex_fails_closed(self):
        import ctypes
        from ctypes import wintypes

        class SECURITY_ATTRIBUTES(ctypes.Structure):
            _fields_ = [
                ('nLength', wintypes.DWORD),
                ('lpSecurityDescriptor', ctypes.c_void_p),
                ('bInheritHandle', wintypes.BOOL),
            ]

        kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
        advapi32 = ctypes.WinDLL('advapi32', use_last_error=True)
        advapi32.ConvertStringSecurityDescriptorToSecurityDescriptorW.argtypes = (
            wintypes.LPCWSTR, wintypes.DWORD, ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p,
        )
        advapi32.ConvertStringSecurityDescriptorToSecurityDescriptorW.restype = wintypes.BOOL
        kernel32.CreateMutexW.argtypes = (ctypes.POINTER(SECURITY_ATTRIBUTES), wintypes.BOOL, wintypes.LPCWSTR)
        kernel32.CreateMutexW.restype = wintypes.HANDLE
        kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
        kernel32.LocalFree.argtypes = (ctypes.c_void_p,)

        sd = ctypes.c_void_p()
        # Explicit deny on SYNCHRONIZE for Everyone; the least-privilege open must fail closed.
        ok = advapi32.ConvertStringSecurityDescriptorToSecurityDescriptorW(
            'D:(D;;GA;;;WD)(A;;0x00020001;;;WD)', 1, ctypes.byref(sd), None,
        )
        self.assertTrue(ok)
        sa = SECURITY_ATTRIBUTES(ctypes.sizeof(SECURITY_ATTRIBUTES), sd, False)
        held = kernel32.CreateMutexW(ctypes.byref(sa), False, self.legacy_name)
        kernel32.LocalFree(sd)
        self.assertTrue(held)
        try:
            with mission._mission_lock(self.root, 'sample', 'upgrade-test') as state:
                self.assertEqual(state, mission.LOCK_UNSAFE)
        finally:
            kernel32.CloseHandle(held)

    def test_precreated_permissive_dacl_mutex_blocks_concurrent_acquisition(self):
        import ctypes
        from ctypes import wintypes

        class SECURITY_ATTRIBUTES(ctypes.Structure):
            _fields_ = [
                ('nLength', wintypes.DWORD),
                ('lpSecurityDescriptor', ctypes.c_void_p),
                ('bInheritHandle', wintypes.BOOL),
            ]

        kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
        advapi32 = ctypes.WinDLL('advapi32', use_last_error=True)
        advapi32.ConvertStringSecurityDescriptorToSecurityDescriptorW.argtypes = (
            wintypes.LPCWSTR, wintypes.DWORD, ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p,
        )
        advapi32.ConvertStringSecurityDescriptorToSecurityDescriptorW.restype = wintypes.BOOL
        kernel32.CreateMutexW.argtypes = (ctypes.POINTER(SECURITY_ATTRIBUTES), wintypes.BOOL, wintypes.LPCWSTR)
        kernel32.CreateMutexW.restype = wintypes.HANDLE
        kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
        kernel32.LocalFree.argtypes = (ctypes.c_void_p,)

        sd = ctypes.c_void_p()
        # Permissive Everyone:GA mimics pre-created object squatting: Orbit must refuse concurrent start.
        ok = advapi32.ConvertStringSecurityDescriptorToSecurityDescriptorW(
            'D:(A;;GA;;;WD)', 1, ctypes.byref(sd), None,
        )
        self.assertTrue(ok)
        sa = SECURITY_ATTRIBUTES(ctypes.sizeof(SECURITY_ATTRIBUTES), sd, False)
        squatted = kernel32.CreateMutexW(ctypes.byref(sa), False, self.legacy_name)
        kernel32.LocalFree(sd)
        self.assertTrue(squatted)
        try:
            with mission._mission_lock(self.root, 'sample', 'upgrade-test') as state:
                self.assertEqual(state, mission.LOCK_HELD)
        finally:
            kernel32.CloseHandle(squatted)

    def test_crashed_holder_releases_mutex_for_recovery(self):
        holder = subprocess.Popen(
            [
                sys.executable, '-c',
                (
                    'import sys, time; '
                    'sys.path[:0] = [sys.argv[2], sys.argv[3]]; '
                    'import orbit_autopilot_mission as m; '
                    'cm = m._mission_lock(sys.argv[1], "sample", "upgrade-test"); '
                    'state = cm.__enter__(); '
                    'print(state, flush=True); '
                    'time.sleep(30)'
                ),
                str(self.root), str(ROOT / 'scripts'), str(ROOT / 'source' / 'runtime'),
            ],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        try:
            ready = holder.stdout.readline().strip()
            self.assertEqual(ready, mission.LOCK_ACQUIRED)
            with mission._mission_lock(self.root, 'sample', 'upgrade-test') as state:
                self.assertEqual(state, mission.LOCK_HELD)
            holder.kill()
            holder.wait(timeout=10)
            with mission._mission_lock(self.root, 'sample', 'upgrade-test') as state:
                self.assertEqual(state, mission.LOCK_ACQUIRED)
        finally:
            if holder.poll() is None:
                holder.kill()
                holder.wait(timeout=10)
            holder.stdout.close()
            holder.stderr.close()

    def test_mutex_handle_is_created_non_inheritable(self):
        import ctypes
        from unittest.mock import patch
        from ctypes import wintypes

        original_win_dll = ctypes.WinDLL
        captured = {}

        def capture_mutex_handle(*args, **kwargs):
            kernel = original_win_dll(*args, **kwargs)
            create_mutex = kernel.CreateMutexExW
            get_handle_information = kernel.GetHandleInformation
            get_handle_information.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
            get_handle_information.restype = wintypes.BOOL

            def create_and_inspect(*create_args):
                handle = create_mutex(*create_args)
                captured["desired_access"] = create_args[3]
                self.assertTrue(handle, "CreateMutexExW must return a valid handle")
                flags = wintypes.DWORD()
                self.assertTrue(get_handle_information(handle, ctypes.byref(flags)))
                captured["inherit_flag"] = bool(flags.value & 0x00000001)
                return handle

            # Preserve the ctypes function attributes assigned by production code.
            create_and_inspect.argtypes = create_mutex.argtypes
            create_and_inspect.restype = create_mutex.restype
            kernel.CreateMutexExW = create_and_inspect
            return kernel

        with patch.object(ctypes, "WinDLL", side_effect=capture_mutex_handle):
            with mission._mission_lock(self.root, 'sample', 'upgrade-test') as state:
                self.assertEqual(state, mission.LOCK_ACQUIRED)
                self.assertIn("inherit_flag", captured)
                self.assertEqual(captured["desired_access"], mission.MUTEX_SYNCHRONIZE)
                self.assertFalse(
                    captured["inherit_flag"],
                    "the actual production mutex handle must not have HANDLE_FLAG_INHERIT",
                )
