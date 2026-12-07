"""Windows filesystem primitives that pin directory identities during project I/O.

The legacy pathname APIs serve structural inventory and candidate writes.
Callers hold ancestor directories without delete sharing, which prevents
ordinary renames but does not lock reparse attributes. Leaf opens check the
resulting path and reject reparse points and multiply linked files.

The source-audit APIs use a separate, handle-relative read path.
"""
from __future__ import annotations

import ctypes
import os
import re
from pathlib import Path

if os.name == "nt":
    import msvcrt
else:  # pragma: no cover - Windows-only implementation
    msvcrt = None

WINDOWS_SAFE = os.name == "nt"


class UnsafePathError(OSError):
    """A path resolves to a reparse point, directory/file type mismatch or hard link."""


if WINDOWS_SAFE:
    from ctypes import wintypes

    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value

    _GENERIC_READ = 0x80000000
    _GENERIC_WRITE = 0x40000000
    _DELETE = 0x00010000
    _FILE_DISPOSITION_INFO_CLASS = 4  # FILE_INFO_BY_HANDLE_CLASS.FileDispositionInfo
    _FILE_LIST_DIRECTORY = 0x0001
    _FILE_ADD_SUBDIRECTORY = 0x0004
    _FILE_TRAVERSE = 0x0020
    _FILE_READ_ATTRIBUTES = 0x0080
    _FILE_SHARE_READ = 0x00000001
    _FILE_SHARE_WRITE = 0x00000002
    _FILE_SHARE_DELETE = 0x00000004
    _READ_CONTROL = 0x00020000
    _OPEN_EXISTING = 3
    _CREATE_NEW = 1
    _FILE_FLAG_OPEN_REPARSE_POINT = 0x00200000
    _FILE_FLAG_BACKUP_SEMANTICS = 0x02000000
    _FILE_FLAG_SEQUENTIAL_SCAN = 0x08000000
    _FILE_ATTRIBUTE_DIRECTORY = 0x00000010
    _FILE_ATTRIBUTE_REPARSE_POINT = 0x00000400
    _ERROR_FILE_NOT_FOUND = 2
    _ERROR_PATH_NOT_FOUND = 3
    _ERROR_FILE_EXISTS = 80
    _ERROR_ALREADY_EXISTS = 183

    class _FILETIME(ctypes.Structure):
        _fields_ = [("dwLowDateTime", wintypes.DWORD),
                    ("dwHighDateTime", wintypes.DWORD)]

    class _BY_HANDLE_FILE_INFORMATION(ctypes.Structure):
        _fields_ = [
            ("dwFileAttributes", wintypes.DWORD),
            ("ftCreationTime", _FILETIME),
            ("ftLastAccessTime", _FILETIME),
            ("ftLastWriteTime", _FILETIME),
            ("dwVolumeSerialNumber", wintypes.DWORD),
            ("nFileSizeHigh", wintypes.DWORD),
            ("nFileSizeLow", wintypes.DWORD),
            ("nNumberOfLinks", wintypes.DWORD),
            ("nFileIndexHigh", wintypes.DWORD),
            ("nFileIndexLow", wintypes.DWORD),
        ]

    class _FILE_ID_INFO(ctypes.Structure):
        _fields_ = [("VolumeSerialNumber", ctypes.c_ulonglong),
                    ("FileId", ctypes.c_ubyte * 16)]


    _FILE_ID_INFO_CLASS = 18  # FILE_INFO_BY_HANDLE_CLASS.FileIdInfo
    _GetFileInformationByHandleEx = _kernel32.GetFileInformationByHandleEx
    _GetFileInformationByHandleEx.argtypes = [
        wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD
    ]
    _GetFileInformationByHandleEx.restype = wintypes.BOOL
    _SetFileInformationByHandle = _kernel32.SetFileInformationByHandle
    _SetFileInformationByHandle.argtypes = [
        wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD
    ]
    _SetFileInformationByHandle.restype = wintypes.BOOL

    _CreateFileW = _kernel32.CreateFileW
    _CreateFileW.argtypes = [
        wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
        wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE,
    ]
    _CreateFileW.restype = wintypes.HANDLE
    _CloseHandle = _kernel32.CloseHandle
    _CloseHandle.argtypes = [wintypes.HANDLE]
    _CloseHandle.restype = wintypes.BOOL
    _GetFileInformationByHandle = _kernel32.GetFileInformationByHandle
    _GetFileInformationByHandle.argtypes = [
        wintypes.HANDLE, ctypes.POINTER(_BY_HANDLE_FILE_INFORMATION)
    ]
    _GetFileInformationByHandle.restype = wintypes.BOOL
    _GetFinalPathNameByHandleW = _kernel32.GetFinalPathNameByHandleW
    _GetFinalPathNameByHandleW.argtypes = [
        wintypes.HANDLE, wintypes.LPWSTR, wintypes.DWORD, wintypes.DWORD
    ]
    _GetFinalPathNameByHandleW.restype = wintypes.DWORD
    _CreateDirectoryW = _kernel32.CreateDirectoryW
    _CreateDirectoryW.argtypes = [wintypes.LPCWSTR, wintypes.LPVOID]
    _CreateDirectoryW.restype = wintypes.BOOL

    _GetDriveTypeW = _kernel32.GetDriveTypeW
    _GetDriveTypeW.argtypes = [wintypes.LPCWSTR]
    _GetDriveTypeW.restype = wintypes.UINT
    _GetVolumeInformationByHandleW = _kernel32.GetVolumeInformationByHandleW
    _GetVolumeInformationByHandleW.argtypes = [
        wintypes.HANDLE, wintypes.LPWSTR, wintypes.DWORD, wintypes.LPDWORD,
        wintypes.LPDWORD, wintypes.LPDWORD, wintypes.LPWSTR, wintypes.DWORD,
    ]
    _GetVolumeInformationByHandleW.restype = wintypes.BOOL


def _win_path(path: Path | str) -> str:
    value = os.path.abspath(os.fspath(path))
    if value.startswith("\\\\?\\"):
        return value
    if value.startswith("\\\\"):
        return "\\\\?\\UNC\\" + value[2:]
    return "\\\\?\\" + value


def _last_error(path: str) -> OSError:
    code = ctypes.get_last_error()
    if code in {_ERROR_FILE_NOT_FOUND, _ERROR_PATH_NOT_FOUND}:
        return FileNotFoundError(code, ctypes.FormatError(code), path)
    if code == _ERROR_FILE_EXISTS:
        return FileExistsError(code, ctypes.FormatError(code), path)
    if code == _ERROR_ALREADY_EXISTS:
        return FileExistsError(code, ctypes.FormatError(code), path)
    return OSError(code, ctypes.FormatError(code), path)


def _open_handle(path: Path | str, access: int, flags: int, *, create_new=False, share_delete=False, share_write=True):
    if not WINDOWS_SAFE:
        raise OSError("Windows handle APIs are unavailable on this platform")
    value = _win_path(path)
    handle = _CreateFileW(
        value, access, _FILE_SHARE_READ | (_FILE_SHARE_WRITE if share_write else 0) | (_FILE_SHARE_DELETE if share_delete else 0), None,
        _CREATE_NEW if create_new else _OPEN_EXISTING,
        flags | _FILE_FLAG_OPEN_REPARSE_POINT, None,
    )
    raw = ctypes.cast(handle, ctypes.c_void_p).value
    if raw == _INVALID_HANDLE_VALUE or raw is None:
        raise _last_error(value)
    info = _BY_HANDLE_FILE_INFORMATION()
    if not _GetFileInformationByHandle(handle, ctypes.byref(info)):
        error = _last_error(value)
        _CloseHandle(handle)
        raise error
    return handle, info


def _file_id(handle, path) -> tuple[int, bytes]:
    """Full 128-bit volume/file identity (FileIdInfo).

    The 64-bit index from GetFileInformationByHandle is not unique on ReFS and
    may be partial on network filesystems, so it is never used as identity.
    A filesystem that cannot report FileIdInfo fails closed.
    """
    info = _FILE_ID_INFO()
    if not _GetFileInformationByHandleEx(
            handle, _FILE_ID_INFO_CLASS, ctypes.byref(info), ctypes.sizeof(info)):
        raise UnsafePathError(
            "Filesystem cannot report a 128-bit file identity; refusing", str(path))
    file_id = bytes(info.FileId)
    if info.VolumeSerialNumber == 0 or file_id == bytes(16):
        raise UnsafePathError("Filesystem reported an empty file identity; refusing", str(path))
    return info.VolumeSerialNumber, file_id


def _final_path(handle) -> str:
    buffer = ctypes.create_unicode_buffer(32768)
    length = _GetFinalPathNameByHandleW(handle, buffer, len(buffer), 0)
    if not length or length >= len(buffer):
        raise OSError(ctypes.get_last_error(), "Unable to resolve pinned directory identity")
    value = buffer.value
    if value.startswith("\\\\?\\UNC\\"):
        value = "\\\\" + value[8:]
    elif value.startswith("\\\\?\\"):
        value = value[4:]
    return os.path.normcase(os.path.normpath(value))


class PinSet:
    """Keep a root and descendant directory handles alive for one scan/write."""

    def __init__(self):
        self.handles: list[PinnedDirectory] = []
        self.root_path: Path | None = None

    def pin(self, path: Path | str) -> "PinnedDirectory":
        handle = pin_directory(path)
        self.handles.append(handle)
        return handle

    def close(self):
        for handle in reversed(self.handles):
            handle.close()
        self.handles.clear()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def __del__(self):  # best-effort cleanup if a caller exits unexpectedly
        self.close()


class PinnedDirectory:
    """Open directory handle with delete sharing denied until closed."""

    def __init__(self, path: Path, handle, info):
        self.path = Path(path)
        self.handle = handle
        self.info = info
        self.closed = False

    def close(self):
        if not self.closed:
            _CloseHandle(self.handle)
            self.closed = True

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


def pin_directory(
    path: Path | str, *, expected_final_path: Path | str | None = None,
    add_subdirectory: bool = False,
) -> PinnedDirectory:
    """Open a directory itself (never its reparse target) and deny delete sharing."""
    path = Path(path)
    handle, info = _open_handle(
        path, _FILE_LIST_DIRECTORY | _FILE_READ_ATTRIBUTES | _READ_CONTROL
        | (_FILE_ADD_SUBDIRECTORY if add_subdirectory else 0),
        _FILE_FLAG_BACKUP_SEMANTICS,
    )
    attrs = info.dwFileAttributes
    if attrs & _FILE_ATTRIBUTE_REPARSE_POINT:
        _CloseHandle(handle)
        raise UnsafePathError("Refusing to traverse a Windows reparse point", str(path))
    if not attrs & _FILE_ATTRIBUTE_DIRECTORY:
        _CloseHandle(handle)
        raise NotADirectoryError(str(path))
    pinned = PinnedDirectory(path, handle, info)
    if expected_final_path is not None:
        expected = os.path.normcase(os.path.normpath(os.path.abspath(os.fspath(expected_final_path))))
        actual = _final_path(handle)
        if actual != expected:
            pinned.close()
            raise UnsafePathError("Pinned root identity differs from the selected project path", str(path))
    return pinned


def pin_directory_chain(path: Path | str, *, add_subdirectories: bool = False) -> PinSet:
    """Pin every directory from the volume/share root through the project root.

    Pinning only the project directory leaves its ancestor path components
    replaceable. Holding the complete resolved ancestor chain prevents a
    junction swap in a parent directory from redirecting later path opens.
    """
    original = Path(path)
    pins = PinSet()
    selected = None
    try:
        # Open the selected directory before resolving its ancestors. This
        # captures the actual object selected by the first kernel open.
        selected = pin_directory(original, add_subdirectory=add_subdirectories)
        pins.handles.append(selected)
        actual = _final_path(selected.handle)
        resolved = original.resolve(strict=True)
        expected = os.path.normcase(os.path.normpath(os.path.abspath(os.fspath(resolved))))
        if actual != expected:
            raise UnsafePathError("Selected project path changed while resolving its ancestors", str(original))
        current = Path(resolved.anchor)
        pins.pin(current)
        for part in resolved.parts[1:]:
            current = current / part
            pins.pin(current)
        # Re-open the final canonical path only after every ancestor is pinned.
        # Its volume/file ID must be identical to the original selected handle.
        canonical_root = pins.handles[-1]
        selected_id = _file_id(selected.handle, original)
        canonical_id = _file_id(canonical_root.handle, resolved)
        if selected_id != canonical_id:
            raise UnsafePathError("Project root identity changed while pinning ancestors", str(original))
        # The originally selected handle has FILE_ADD_SUBDIRECTORY only when
        # requested; all ancestor pins retain their least-privilege read access.
        selected.path = resolved
        pins.root_path = resolved
        return pins
    except Exception:
        pins.close()
        if selected is not None and selected not in pins.handles:
            selected.close()
        raise


def _source_relative_handle(
    parent, name, *, directory, create=False, deny_write_sharing=False,
    read_control=False, add_subdirectory=False,
):
    from orbit_specialists import _visual_win_check_handle, _visual_win_open_relative

    if parent.closed:
        raise UnsafePathError("Source directory handle is closed")
    _visual_win_check_handle(parent.handle, directory=True)
    return _visual_win_open_relative(
        parent.handle, name, directory=directory, strict=True, create=create,
        deny_write_sharing=deny_write_sharing, read_control=read_control,
        add_subdirectory=add_subdirectory,
    )


def pin_source_child(
    pins, parent, name, *, create=False, deny_write_sharing=False,
    add_subdirectory=False,
):
    """Pin one named child directory without resolving any ancestor pathname."""
    handle = _source_relative_handle(
        parent, name, directory=True, create=create,
        deny_write_sharing=deny_write_sharing,
        add_subdirectory=add_subdirectory,
    )
    try:
        pinned = PinnedDirectory(parent.path / name, handle, None)
        pins.handles.append(pinned)
        return pinned
    except BaseException:
        _CloseHandle(handle)
        raise


def pin_source_root(root, *, expected_path, deny_write_sharing=False):
    """Pin the unresolved root path component by component from a real NTFS drive root."""
    root = Path(root)
    anchor = root.anchor
    parts = root.parts[1:]
    if (not re.fullmatch(r"[A-Za-z]:\\", anchor) or not parts
            or _GetDriveTypeW(anchor) != 3):  # DRIVE_FIXED
        raise UnsafePathError("Source audit requires a specific directory on a local fixed drive")

    pins = PinSet()
    try:
        handle, info = _open_handle(anchor, _FILE_LIST_DIRECTORY | _FILE_TRAVERSE
                                    | _FILE_READ_ATTRIBUTES | _READ_CONTROL, _FILE_FLAG_BACKUP_SEMANTICS)
        parent = PinnedDirectory(Path(anchor), handle, info)
        pins.handles.append(parent)
        fs_name = ctypes.create_unicode_buffer(32)
        if (info.dwFileAttributes & _FILE_ATTRIBUTE_REPARSE_POINT
                or not info.dwFileAttributes & _FILE_ATTRIBUTE_DIRECTORY
                or _final_path(handle) != os.path.normcase(anchor)
                or not _GetVolumeInformationByHandleW(handle, None, 0, None, None, None,
                                                        fs_name, len(fs_name))
                or fs_name.value != "NTFS"):
            raise UnsafePathError("Source audit requires a verified local NTFS volume root")
        volume, _ = _file_id(handle, anchor)
        for index, part in enumerate(parts):
            # Ancestors are held without delete sharing so their identities cannot be
            # renamed/replaced. Only the final database directory needs write-sharing
            # exclusion because it contains the source key; applying it to volume,
            # profile and temp ancestors can conflict with unrelated system handles.
            if deny_write_sharing and index == len(parts) - 1:
                parent = pin_source_child(pins, parent, part, deny_write_sharing=True)
            else:
                parent = pin_source_child(pins, parent, part)
        if (_file_id(parent.handle, root)[0] != volume
                or _final_path(parent.handle) != os.path.normcase(os.path.normpath(expected_path))):
            raise UnsafePathError("Opened source root does not match the validated project root")
        return pins, parent
    except BaseException:
        pins.close()
        raise


def source_directory_entries(parent):
    """Yield names and attributes via a live directory handle, not by path."""
    from orbit_specialists import _visual_win_check_handle, _visual_win_list

    if parent.closed:
        raise UnsafePathError("Source directory handle is closed")
    _visual_win_check_handle(parent.handle, directory=True)
    yield from _visual_win_list(parent.handle)


def open_source_file_fd(
    parent, name, *, deny_write_sharing=False, read_control=False,
):
    """Open a single-link regular source file relative to its pinned parent."""
    handle = _source_relative_handle(
        parent, name, directory=False, deny_write_sharing=deny_write_sharing,
        read_control=read_control,
    )
    try:
        info = _BY_HANDLE_FILE_INFORMATION()
        if (not _GetFileInformationByHandle(handle, ctypes.byref(info))
                or info.dwFileAttributes & (_FILE_ATTRIBUTE_DIRECTORY | _FILE_ATTRIBUTE_REPARSE_POINT)
                or info.nNumberOfLinks != 1):
            raise UnsafePathError("Refusing to read an unverifiable or multiply-linked source file")
        identity = _file_id(handle, name)
        fd = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
    except BaseException:
        _CloseHandle(handle)
        raise
    return fd, identity


class CandidateFileWriteError(OSError):
    def __init__(self, rolled_back):
        super().__init__("Candidate write failed after exclusive creation")
        self.rolled_back = rolled_back


def source_relative_exists(root, requested, parts):
    """Test a fixed project-relative name through verified, held directory handles."""
    pins, parent = pin_source_root(requested, expected_path=root)
    with pins:
        try:
            for part in parts[:-1]:
                parent = pin_source_child(pins, parent, part)
            handle = _source_relative_handle(parent, parts[-1], directory=None)
        except FileNotFoundError:
            return False
        _CloseHandle(handle)
        return True


def read_project_relative_text(root, relative_parts, *, windows_requested_root=None, max_bytes=24000):
    """Read a bounded UTF-8 file relative to pinned Windows handles; return None if absent."""
    requested = Path(root if windows_requested_root is None else windows_requested_root)
    if ".." in requested.parts or ".." in Path(root).parts:
        raise ValueError("Symlink or reparse checkpoint path forbidden")
    try:
        expected = Path(root).resolve(strict=True) if windows_requested_root is None else root
        pins, parent = pin_source_root(requested, expected_path=expected)
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise ValueError("Symlink or reparse checkpoint path forbidden") from exc
    with pins:
        try:
            for part in relative_parts[:-1]:
                parent = pin_source_child(pins, parent, part)
            fd, _ = open_source_file_fd(parent, relative_parts[-1])
        except FileNotFoundError:
            return None
        except OSError as exc:
            raise ValueError("Symlink or reparse checkpoint path forbidden") from exc
        with os.fdopen(fd, "rb") as stream:
            if os.fstat(stream.fileno()).st_size > max_bytes:
                raise ValueError("Existing checkpoint is not a bounded regular file")
            raw = stream.read(max_bytes + 1)
        if len(raw) > max_bytes:
            raise ValueError("Existing checkpoint is not a bounded regular file")
        return raw.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")


def pin_or_create_child(pins, parent, name):
    try:
        return pin_source_child(pins, parent, name), False
    except FileNotFoundError:
        try:
            return pin_source_child(pins, parent, name, create=True), True
        except FileExistsError:
            return pin_source_child(pins, parent, name), False


def write_new_relative_file(parent, name, content):
    """Exclusively create and write a file; roll back using the created handle only."""
    from orbit_specialists import _visual_win_check_handle

    raw = content.encode("utf-8")
    handle = _source_relative_handle(parent, name, directory=False, create=True)
    fd = None
    try:
        _visual_win_check_handle(handle, directory=False)
        info = _BY_HANDLE_FILE_INFORMATION()
        if (not _GetFileInformationByHandle(handle, ctypes.byref(info))
                or info.nNumberOfLinks != 1):
            raise UnsafePathError("New candidate is not a verified single-link file")
        fd = msvcrt.open_osfhandle(handle, os.O_WRONLY | os.O_BINARY)
        remain = memoryview(raw)
        while remain:
            written = os.write(fd, remain)
            if written <= 0:
                raise OSError("Candidate write did not advance")
            remain = remain[written:]
        os.fsync(fd)
    except BaseException as exc:
        delete = ctypes.c_ubyte(1)
        rolled_back = bool(_SetFileInformationByHandle(handle, _FILE_DISPOSITION_INFO_CLASS,
                                                       ctypes.byref(delete), ctypes.sizeof(delete)))
        if not isinstance(exc, Exception):
            raise
        raise CandidateFileWriteError(rolled_back) from exc
    finally:
        if fd is None:
            _CloseHandle(handle)
        else:
            os.close(fd)


def source_file_metadata(parent, name):
    """Return size and last-write timestamp from a validated relative handle."""
    fd, _ = open_source_file_fd(parent, name)
    try:
        info = os.fstat(fd)
        return info.st_size, info.st_mtime_ns
    finally:
        os.close(fd)


def open_regular_file_fd(path: Path | str, *, create_new=False, write=False, share_delete=False, share_write=True):
    """Open a single-link regular file without following reparse points.

    Readers may opt into delete sharing when they only need a stable opened
    handle, allowing an atomic same-directory replacement to proceed concurrently.
    Writers and ordinary callers retain the default no-delete-share behavior.
    """
    path = Path(path)
    access = (_GENERIC_WRITE | _FILE_READ_ATTRIBUTES) if write else (_GENERIC_READ | _FILE_READ_ATTRIBUTES)
    if create_new:
        access |= _DELETE  # lets us remove a file created through a swapped parent
    flags = _FILE_FLAG_SEQUENTIAL_SCAN
    handle, info = _open_handle(path, access, flags, create_new=create_new, share_delete=share_delete, share_write=share_write)
    # A pinned parent can still be converted into a junction while empty. Check
    # where the opened handle really is, not where the path pointed beforehand.
    expected = os.path.normcase(os.path.normpath(os.path.abspath(os.fspath(path))))
    try:
        actual = _final_path(handle)
    except OSError:
        actual = None
    if actual != expected:
        if create_new:
            delete = ctypes.c_ubyte(1)
            _SetFileInformationByHandle(handle, _FILE_DISPOSITION_INFO_CLASS,
                                        ctypes.byref(delete), ctypes.sizeof(delete))
        _CloseHandle(handle)
        raise UnsafePathError("Opened file is outside its pinned parent directories", str(path))
    attrs = info.dwFileAttributes
    if attrs & _FILE_ATTRIBUTE_REPARSE_POINT:
        _CloseHandle(handle)
        raise UnsafePathError("Refusing to open a Windows reparse point", str(path))
    if attrs & _FILE_ATTRIBUTE_DIRECTORY:
        _CloseHandle(handle)
        raise IsADirectoryError(str(path))
    if info.nNumberOfLinks != 1:
        _CloseHandle(handle)
        raise UnsafePathError("Refusing to read or write a multiply-linked file", str(path))
    flags = os.O_BINARY | (os.O_WRONLY if write else os.O_RDONLY)
    try:
        return msvcrt.open_osfhandle(
            ctypes.cast(handle, ctypes.c_void_p).value, flags
        )
    except Exception:
        _CloseHandle(handle)
        raise


def create_directory(path: Path | str) -> bool:
    """Create exactly one directory; never follows a final reparse point."""
    value = _win_path(path)
    if _CreateDirectoryW(value, None):
        return True
    code = ctypes.get_last_error()
    if code == _ERROR_ALREADY_EXISTS:
        return False
    raise _last_error(value)


def _remove_escaped_directory(path: Path) -> None:
    """Best-effort removal of an empty folder created through a swapped parent."""
    try:
        handle, _info = _open_handle(path, _FILE_READ_ATTRIBUTES, _FILE_FLAG_BACKUP_SEMANTICS)
        try:
            actual = _final_path(handle)
        finally:
            _CloseHandle(handle)
        os.rmdir(actual)  # removes only an empty directory
    except OSError:
        pass


def ensure_directories(root: Path | str, relative_parts: tuple[str, ...] | list[str]) -> tuple[PinSet, Path]:
    """Create/pin a directory chain beneath a pinned project root.

    Returned pins must remain alive until all descendant operations finish.
    """
    root = Path(root)
    pins = PinSet()
    try:
        # Each held parent receives FILE_ADD_SUBDIRECTORY so children can be
        # created with NtCreateFile relative to that handle. This avoids a
        # pathname CreateDirectoryW call after pinning, which could traverse a
        # reparse point installed on the parent in the meantime.
        pins = pin_directory_chain(root, add_subdirectories=True)
        # The first handle is the originally selected project directory and,
        # when requested above, carries FILE_ADD_SUBDIRECTORY. Ancestor handles
        # remain least-privilege and are retained solely to block replacement.
        parent = pins.handles[0]
        for index, part in enumerate(relative_parts):
            if (not isinstance(part, str) or not part or part in {".", ".."}
                    or any(ch in part for ch in "\\/:\x00")):
                raise ValueError("Invalid directory component")
            add_subdirectory = index < len(relative_parts) - 1
            try:
                child = pin_source_child(
                    pins, parent, part, create=True,
                    add_subdirectory=add_subdirectory,
                )
            except FileExistsError:
                child = pin_source_child(
                    pins, parent, part,
                    add_subdirectory=add_subdirectory,
                )
            parent = child
        return pins, parent.path
    except Exception:
        pins.close()
        raise


def safe_exists(root: Path | str, relative: Path | str, *, expected: str = "file") -> bool:
    """Inspect a repository-relative path while pinning each ancestor directory."""
    rel = Path(relative)
    # A rooted path such as "\\foo" has an anchor but is not is_absolute() on Windows.
    if rel.is_absolute() or rel.anchor or rel.drive or not rel.parts or any(part in {"", ".", ".."} for part in rel.parts):
        raise ValueError("Expected a normalized project-relative path")
    if any("\\" in part or ":" in part or "\x00" in part for part in rel.parts):
        raise ValueError("Invalid project-relative path")
    handles: list[PinnedDirectory] = []
    try:
        root_pins = pin_directory_chain(root)
        handles.extend(root_pins.handles)
        root_pins.handles = []  # ownership transferred to this scope
        current = root_pins.root_path
        for part in rel.parts[:-1]:
            current = current / part
            try:
                handles.append(pin_directory(current))
            except FileNotFoundError:
                return False
            except NotADirectoryError:
                return False
        if expected not in {"file", "directory", "any"}:
            raise ValueError("Expected file, directory or any")
        target = current / rel.parts[-1]
        try:
            handle, info = _open_handle(
                target, _FILE_READ_ATTRIBUTES, _FILE_FLAG_BACKUP_SEMANTICS
            )
        except FileNotFoundError:
            return False
        attrs = info.dwFileAttributes
        try:
            if attrs & _FILE_ATTRIBUTE_REPARSE_POINT:
                raise UnsafePathError("Refusing to inspect a Windows reparse point", str(target))
            is_directory = bool(attrs & _FILE_ATTRIBUTE_DIRECTORY)
            if not is_directory and info.nNumberOfLinks != 1:
                raise UnsafePathError("Refusing to inspect a multiply-linked file", str(target))
            return expected == "any" or (expected == "directory" and is_directory) or (expected == "file" and not is_directory)
        finally:
            _CloseHandle(handle)
    finally:
        for handle in reversed(handles):
            handle.close()


def write_new_file(path: Path | str, content: str) -> None:
    """Create a new UTF-8 file exclusively beneath already-pinned parent directories."""
    fd = open_regular_file_fd(path, create_new=True, write=True)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
    except Exception:
        # fdopen owns fd after construction; the context closes it.
        raise
