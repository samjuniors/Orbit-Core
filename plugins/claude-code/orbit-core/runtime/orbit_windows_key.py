"""Current-user DPAPI storage for the Windows source-audit snapshot key.

The key remains 32 bytes in memory. On disk it is a versioned DPAPI blob.
Legacy raw 32-byte files are preserved as rollback-compatible copies. Windows
publishes a DPAPI-protected sidecar by exclusive creation relative to the pinned
local NTFS database directory; it never needs a directory rename.
"""
from __future__ import annotations

import ctypes
import os
import secrets
import time
from ctypes import wintypes
from pathlib import Path

if os.name == "nt":
    import msvcrt
else:  # pragma: no cover - Windows-only implementation
    msvcrt = None

import orbit_windows_fs as winfs

# KEY_NAME is the legacy portable key path used by earlier releases and POSIX.
# Windows keeps it intact for rollback and stores the CurrentUser DPAPI blob beside it.
KEY_NAME = "source-snapshot.key"
PROTECTED_KEY_NAME = "source-snapshot.key.dpapi"
MAGIC = b"ORBIT-SNAPSHOT-KEY\x01"
ENTROPY = b"Orbit Core source-audit snapshot key v1"
MAX_KEY_FILE_BYTES = 4096

CRYPTPROTECT_UI_FORBIDDEN = 0x1
_SE_FILE_OBJECT = 1
_OWNER_SECURITY_INFORMATION = 0x1
_DACL_SECURITY_INFORMATION = 0x4
_TOKEN_QUERY = 0x0008
_TOKEN_USER_CLASS = 1
_TOKEN_OWNER_CLASS = 4
_ACL_SIZE_INFORMATION_CLASS = 2

# Conservative write-related rights. A directory must not be modifiable by
# another principal; a key file must not be replaceable or rewritten by one.
_WRITE_MASK = (
    0x00000002 | 0x00000004 | 0x00000010 | 0x00000040 | 0x00000100
    | 0x00010000 | 0x00040000 | 0x00080000 | 0x40000000 | 0x10000000
)


class _DATA_BLOB(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_ubyte))]


class _SID_AND_ATTRIBUTES(ctypes.Structure):
    _fields_ = [("Sid", ctypes.c_void_p), ("Attributes", wintypes.DWORD)]


class _TOKEN_USER_STRUCT(ctypes.Structure):
    _fields_ = [("User", _SID_AND_ATTRIBUTES)]


class _TOKEN_OWNER_STRUCT(ctypes.Structure):
    _fields_ = [("Owner", ctypes.c_void_p)]


class _ACL_SIZE_INFORMATION(ctypes.Structure):
    _fields_ = [("AceCount", wintypes.DWORD), ("AclBytesInUse", wintypes.DWORD),
                ("AclBytesFree", wintypes.DWORD)]


class _ACE_HEADER(ctypes.Structure):
    _fields_ = [("AceType", wintypes.BYTE), ("AceFlags", wintypes.BYTE),
                ("AceSize", wintypes.WORD)]


class _ACCESS_ALLOWED_ACE(ctypes.Structure):
    _fields_ = [("Header", _ACE_HEADER), ("Mask", wintypes.DWORD),
                ("SidStart", wintypes.DWORD)]


def _apis():
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)

    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    kernel32.LocalFree.restype = ctypes.c_void_p
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.CloseHandle.restype = wintypes.BOOL
    crypt32.CryptProtectData.argtypes = [
        ctypes.POINTER(_DATA_BLOB), wintypes.LPCWSTR, ctypes.POINTER(_DATA_BLOB),
        ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(_DATA_BLOB),
    ]
    crypt32.CryptProtectData.restype = wintypes.BOOL
    crypt32.CryptUnprotectData.argtypes = [
        ctypes.POINTER(_DATA_BLOB), ctypes.c_void_p, ctypes.POINTER(_DATA_BLOB),
        ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(_DATA_BLOB),
    ]
    crypt32.CryptUnprotectData.restype = wintypes.BOOL

    advapi32.OpenProcessToken.argtypes = [wintypes.HANDLE, wintypes.DWORD,
                                          ctypes.POINTER(wintypes.HANDLE)]
    advapi32.OpenProcessToken.restype = wintypes.BOOL
    advapi32.GetTokenInformation.argtypes = [
        wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD),
    ]
    advapi32.GetTokenInformation.restype = wintypes.BOOL
    advapi32.GetSecurityInfo.argtypes = [
        wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD,
        ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p,
        ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p,
        ctypes.POINTER(ctypes.c_void_p),
    ]
    advapi32.GetSecurityInfo.restype = wintypes.DWORD
    advapi32.GetAclInformation.argtypes = [
        ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD,
    ]
    advapi32.GetAclInformation.restype = wintypes.BOOL
    advapi32.GetAce.argtypes = [ctypes.c_void_p, wintypes.DWORD,
                                ctypes.POINTER(ctypes.c_void_p)]
    advapi32.GetAce.restype = wintypes.BOOL
    advapi32.EqualSid.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    advapi32.EqualSid.restype = wintypes.BOOL
    advapi32.ConvertStringSidToSidW.argtypes = [wintypes.LPCWSTR,
                                                ctypes.POINTER(ctypes.c_void_p)]
    advapi32.ConvertStringSidToSidW.restype = wintypes.BOOL
    return kernel32, crypt32, advapi32


def _blob(data: bytes):
    buffer = ctypes.create_string_buffer(data)
    return _DATA_BLOB(len(data), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_ubyte))), buffer


def _protect(key: bytes) -> bytes:
    if len(key) != 32:
        raise ValueError("Source snapshot key must be exactly 32 bytes")
    _kernel32, crypt32, _advapi32 = _apis()
    source, source_buffer = _blob(key)
    entropy, entropy_buffer = _blob(ENTROPY)
    output = _DATA_BLOB()
    if not crypt32.CryptProtectData(ctypes.byref(source), "Orbit Core source snapshot key",
                                    ctypes.byref(entropy), None, None,
                                    CRYPTPROTECT_UI_FORBIDDEN, ctypes.byref(output)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        protected = ctypes.string_at(output.pbData, output.cbData)
        return MAGIC + protected
    finally:
        _kernel32.LocalFree(output.pbData)
        del source_buffer, entropy_buffer


def _unprotect(payload: bytes) -> bytes:
    if not payload.startswith(MAGIC) or len(payload) <= len(MAGIC):
        raise ValueError("Unsupported source snapshot key format")
    _kernel32, crypt32, _advapi32 = _apis()
    source, source_buffer = _blob(payload[len(MAGIC):])
    entropy, entropy_buffer = _blob(ENTROPY)
    output = _DATA_BLOB()
    if not crypt32.CryptUnprotectData(ctypes.byref(source), None, ctypes.byref(entropy),
                                      None, None, CRYPTPROTECT_UI_FORBIDDEN,
                                      ctypes.byref(output)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        key = ctypes.string_at(output.pbData, output.cbData)
        if len(key) != 32:
            raise ValueError("Unprotected source snapshot key has an invalid length")
        return key
    finally:
        _kernel32.LocalFree(output.pbData)
        del source_buffer, entropy_buffer


def _current_user_sid(advapi32, kernel32):
    token = wintypes.HANDLE()
    if not advapi32.OpenProcessToken(kernel32.GetCurrentProcess(), _TOKEN_QUERY,
                                     ctypes.byref(token)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        needed = wintypes.DWORD()
        advapi32.GetTokenInformation(token, _TOKEN_USER_CLASS, None, 0, ctypes.byref(needed))
        if not needed.value:
            raise ctypes.WinError(ctypes.get_last_error())
        buffer = ctypes.create_string_buffer(needed.value)
        if not advapi32.GetTokenInformation(token, _TOKEN_USER_CLASS, buffer, needed.value,
                                            ctypes.byref(needed)):
            raise ctypes.WinError(ctypes.get_last_error())
        return _TOKEN_USER_STRUCT.from_buffer(buffer).User.Sid, buffer
    finally:
        kernel32.CloseHandle(token)


def _current_token_owner_sid(advapi32, kernel32):
    """Return the token's default owner SID (TOKEN_OWNER), not TOKEN_USER."""
    token = wintypes.HANDLE()
    if not advapi32.OpenProcessToken(kernel32.GetCurrentProcess(), _TOKEN_QUERY,
                                     ctypes.byref(token)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        needed = wintypes.DWORD()
        advapi32.GetTokenInformation(token, _TOKEN_OWNER_CLASS, None, 0, ctypes.byref(needed))
        if not needed.value:
            raise ctypes.WinError(ctypes.get_last_error())
        buffer = ctypes.create_string_buffer(needed.value)
        if not advapi32.GetTokenInformation(token, _TOKEN_OWNER_CLASS, buffer, needed.value,
                                            ctypes.byref(needed)):
            raise ctypes.WinError(ctypes.get_last_error())
        return _TOKEN_OWNER_STRUCT.from_buffer(buffer).Owner, buffer
    finally:
        kernel32.CloseHandle(token)


def _is_trusted_object_owner(owner, user_sid, token_owner_sid,
                             trusted_token_owner_sids, equal_sid):
    """Allow the user, or an explicitly trusted token default owner group."""
    if equal_sid(owner, user_sid):
        return True
    if not equal_sid(owner, token_owner_sid):
        return False
    return any(equal_sid(token_owner_sid, sid) for sid in trusted_token_owner_sids)


def _security_descriptor(handle):
    kernel32, _crypt32, advapi32 = _apis()
    owner = ctypes.c_void_p()
    dacl = ctypes.c_void_p()
    descriptor = ctypes.c_void_p()
    flags = _OWNER_SECURITY_INFORMATION | _DACL_SECURITY_INFORMATION
    status = advapi32.GetSecurityInfo(
        wintypes.HANDLE(handle), _SE_FILE_OBJECT, flags,
        ctypes.byref(owner), None, ctypes.byref(dacl), None,
        ctypes.byref(descriptor),
    )
    if status:
        raise OSError(status, "Unable to read Orbit source-key security descriptor")
    if not owner.value or not dacl.value:
        kernel32.LocalFree(descriptor)
        raise OSError("Null owner or DACL on Orbit source-key storage")
    return kernel32, advapi32, owner, dacl, descriptor


def _validate_security(*, handle):
    kernel32, _crypt32, advapi32 = _apis()
    kernel32, advapi32, owner, dacl, descriptor = _security_descriptor(handle)
    trusted_allocations = []
    try:
        user_sid, user_buffer = _current_user_sid(advapi32, kernel32)
        token_owner_sid, owner_buffer = _current_token_owner_sid(advapi32, kernel32)
        trusted = [user_sid]
        trusted_token_owners = []
        for sid_text in ("S-1-5-18", "S-1-5-32-544", "S-1-3-0", "S-1-3-4"):
            sid = ctypes.c_void_p()
            if not advapi32.ConvertStringSidToSidW(sid_text, ctypes.byref(sid)):
                raise ctypes.WinError(ctypes.get_last_error())
            trusted.append(sid)
            trusted_allocations.append(sid)
            if sid_text in ("S-1-5-18", "S-1-5-32-544"):
                trusted_token_owners.append(sid)
        if not _is_trusted_object_owner(
            owner, user_sid, token_owner_sid, trusted_token_owners, advapi32.EqualSid
        ):
            raise OSError("Orbit source-key storage has an untrusted owner SID")

        info = _ACL_SIZE_INFORMATION()
        if not advapi32.GetAclInformation(dacl, ctypes.byref(info),
                                          ctypes.sizeof(info), _ACL_SIZE_INFORMATION_CLASS):
            raise ctypes.WinError(ctypes.get_last_error())
        for index in range(info.AceCount):
            ace_ptr = ctypes.c_void_p()
            if not advapi32.GetAce(dacl, index, ctypes.byref(ace_ptr)):
                raise ctypes.WinError(ctypes.get_last_error())
            header = _ACE_HEADER.from_address(ace_ptr.value)
            if header.AceType in (4, 5, 9, 11):  # compound/object/callback allow ACE: fail closed
                raise OSError("Unsupported allow ACE in Orbit source-key DACL")
            if header.AceType != 0:  # deny/audit/mandatory-label ACEs do not grant access
                continue
            ace = _ACCESS_ALLOWED_ACE.from_address(ace_ptr.value)
            sid_ptr = ctypes.c_void_p(ace_ptr.value + ctypes.sizeof(_ACE_HEADER)
                                      + ctypes.sizeof(wintypes.DWORD))
            if any(advapi32.EqualSid(sid_ptr, allowed) for allowed in trusted):
                continue
            if ace.Mask & _WRITE_MASK:
                raise OSError("Orbit source-key DACL grants another principal unsafe access")
        del user_buffer, owner_buffer
    finally:
        for sid in trusted_allocations:
            kernel32.LocalFree(sid)
        kernel32.LocalFree(descriptor)


def _read_file(parent_handle, name: str) -> bytes:
    """Read a key file relative to the already-pinned database directory."""
    fd, _identity = winfs.open_source_file_fd(
        parent_handle, name, deny_write_sharing=True, read_control=True
    )
    try:
        handle = msvcrt.get_osfhandle(fd)
        info = os.fstat(fd)
        if info.st_size <= 0 or info.st_size > MAX_KEY_FILE_BYTES or info.st_nlink != 1:
            raise OSError("Malformed or multiply-linked source snapshot key file")
        _validate_security(handle=handle)
        with os.fdopen(fd, "rb", closefd=False) as stream:
            payload = stream.read(MAX_KEY_FILE_BYTES + 1)
        if len(payload) != info.st_size:
            raise OSError("Source snapshot key changed while being read")
        return payload
    finally:
        os.close(fd)


def _is_sharing_violation(exc: OSError) -> bool:
    return getattr(exc, "winerror", None) == 32 or getattr(exc, "errno", None) == 32


def _load_current(parent_handle, name: str) -> tuple[bytes, bool]:
    try:
        payload = _read_file(parent_handle, name)
    except FileNotFoundError:
        raise
    if len(payload) == 32:
        return payload, True
    return _unprotect(payload), False


def _read_protected_key(parent_handle, name: str) -> bytes:
    key, legacy = _load_current(parent_handle, name)
    if legacy:
        raise ValueError("DPAPI sidecar contains an unprotected legacy key")
    return key


def _read_protected_key_retry(
    parent_handle, name: str, *, attempts: int = 100
) -> bytes:
    """Wait briefly for a concurrent exclusive creator to finish its file."""
    for attempt in range(attempts):
        try:
            return _read_protected_key(parent_handle, name)
        except OSError as exc:
            if not _is_sharing_violation(exc) or attempt + 1 == attempts:
                raise
            time.sleep(0.01)
    raise OSError("Protected source snapshot key remained busy")


def _create_protected_key(parent_handle, payload: bytes) -> None:
    """Create the final DPAPI sidecar relative to the already-pinned parent."""
    handle = winfs._source_relative_handle(
        parent_handle, PROTECTED_KEY_NAME, directory=False, create=True
    )
    try:
        fd = msvcrt.open_osfhandle(handle, os.O_WRONLY | os.O_BINARY)
    except BaseException:
        winfs._CloseHandle(handle)
        raise
    try:
        with os.fdopen(fd, "wb", closefd=False) as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(fd)
    except BaseException:
        # The newly-created handle includes DELETE; remove a partial sidecar
        # before closing it. If disposition fails, the next launch fails closed.
        try:
            delete = ctypes.c_ubyte(1)
            winfs._SetFileInformationByHandle(
                msvcrt.get_osfhandle(fd), 4, ctypes.byref(delete), ctypes.sizeof(delete)
            )
        except Exception:
            pass
        raise
    finally:
        os.close(fd)


def load_windows_key(db) -> bytes | None:
    """Load or create a CurrentUser DPAPI key while preserving any legacy key."""
    if os.name != "nt":
        return None
    db = Path(db)
    if not db.is_absolute() or not db.name or db.name in (KEY_NAME, PROTECTED_KEY_NAME):
        return None
    parent = db.parent
    try:
        # Pin every component and require local NTFS before any key-file access.
        # The leaf directory denies write/delete sharing so an existing writer
        # blocks admission and its identity cannot be replaced while pinned.
        # Create the DPAPI sidecar relative to this handle; do not rename through
        # the path, which would require reopening the protected directory for write.
        pins, parent_handle = winfs.pin_source_root(
            parent, expected_path=str(parent.resolve(strict=True)), deny_write_sharing=True
        )
        with pins:
            _validate_security(handle=parent_handle.handle)
            db_fd, _db_identity = winfs.open_source_file_fd(
                parent_handle, db.name, read_control=True
            )
            try:
                _validate_security(handle=msvcrt.get_osfhandle(db_fd))
            finally:
                os.close(db_fd)

            try:
                key = _read_protected_key_retry(parent_handle, PROTECTED_KEY_NAME)
            except FileNotFoundError:
                try:
                    legacy_key, _legacy = _load_current(parent_handle, KEY_NAME)
                except FileNotFoundError:
                    legacy_key = None
                key_to_publish = legacy_key if legacy_key is not None else secrets.token_bytes(32)
                payload = _protect(key_to_publish)
                try:
                    _create_protected_key(parent_handle, payload)
                except FileExistsError:
                    # A concurrent creator won. Wait until its exclusive write handle
                    # closes, then validate the complete DPAPI blob before using it.
                    winner = _read_protected_key_retry(parent_handle, PROTECTED_KEY_NAME)
                    if legacy_key is not None and winner != legacy_key:
                        raise OSError("Concurrent DPAPI key differs from the preserved legacy key")
                    return winner
                published = _read_protected_key_retry(parent_handle, PROTECTED_KEY_NAME)
                if published != key_to_publish:
                    raise OSError("Published DPAPI key did not match the selected source key")
                return published

            # If a legacy key is still present, it must represent the same source
            # identity. Keep it intact as a rollback-compatible copy.
            try:
                legacy_key, _legacy = _load_current(parent_handle, KEY_NAME)
            except FileNotFoundError:
                return key
            if legacy_key != key:
                raise ValueError("DPAPI sidecar differs from the preserved legacy source key")
            return key
    except (OSError, ValueError, ctypes.ArgumentError):
        return None
