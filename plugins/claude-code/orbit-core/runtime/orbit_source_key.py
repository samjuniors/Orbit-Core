"""Linux source-audit key storage next to the selected database.

Trust root and the current UID, not arbitrary group/other writers. Never
replace an existing key or resolve a link to locate it. Other POSIX platforms
fail closed until native no-replace publication tests are available. The
Windows key format and migration are tracked separately.
"""
from __future__ import annotations

import ctypes
import os
import secrets
import stat
import sys
from contextlib import ExitStack
from pathlib import Path

from orbit_posix_fs import SAFE

KEY_NAME = "source-snapshot.key"


def _validate_directory(fd, uid, *, private):
    info = os.fstat(fd)
    if not stat.S_ISDIR(info.st_mode):
        raise OSError("Not a key directory")
    if private:
        allowed = info.st_uid == uid and not info.st_mode & 0o077
    else:
        allowed = info.st_uid in {0, uid} and (
            not info.st_mode & 0o022 or (info.st_uid == 0 and info.st_mode & stat.S_ISVTX)
        )
    if not allowed:
        raise OSError("Untrusted source key directory")


def _open_database_parent(stack, db, uid):
    if db.anchor != "/" or ".." in db.parts or len(db.parts) < 3 or db.name == KEY_NAME:
        raise OSError("Not an absolute source key location")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    parent = os.open("/", flags)
    stack.callback(os.close, parent)
    _validate_directory(parent, uid, private=False)
    parts = db.parts[1:-1]
    for index, part in enumerate(parts):
        try:
            child = os.open(part, flags, dir_fd=parent)
        except FileNotFoundError:
            try:
                os.mkdir(part, 0o700, dir_fd=parent)
            except FileExistsError:
                pass
            child = os.open(part, flags, dir_fd=parent)
            stack.callback(os.close, child)
            _validate_directory(child, uid, private=index == len(parts) - 1)
            os.fsync(parent)
        else:
            stack.callback(os.close, child)
            _validate_directory(child, uid, private=index == len(parts) - 1)
        parent = child
    # Do not silently use a different key store than the DB selected by a link.
    try:
        leaf = os.stat(db.name, dir_fd=parent, follow_symlinks=False)
    except FileNotFoundError:
        pass
    else:
        if not stat.S_ISREG(leaf.st_mode) or leaf.st_uid != uid or leaf.st_nlink != 1:
            raise OSError("Untrusted source audit database leaf")
    return parent


def _read_key(parent, uid):
    flags = os.O_RDONLY | os.O_NOFOLLOW | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_NOCTTY", 0)
    fd = os.open(KEY_NAME, flags, dir_fd=parent)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != uid or info.st_nlink != 1
                or info.st_size != 32 or info.st_mode & 0o077):
            raise OSError("Untrusted or malformed source snapshot key")
        key = stream.read(33)
        if len(key) != 32:
            raise OSError("Incomplete source snapshot key")
        return key


def _supports_atomic_key_publication():
    # Linux renameat2(RENAME_NOREPLACE) is covered by native race tests.
    # Darwin/other POSIX implementations remain disabled until native CI exists.
    return sys.platform.startswith("linux")


def _publish_key(parent, temporary):
    # The final path goes from absent to complete in one no-replace rename.
    # Never emulate this via link/unlink or a check followed by replacing rename.
    if not _supports_atomic_key_publication():
        raise OSError("Atomic no-replace publication is not verified on this platform")
    libc = ctypes.CDLL(None, use_errno=True)
    rename = getattr(libc, "renameat2", None)
    if rename is None:
        raise OSError("Atomic no-replace publication unavailable")
    rename.argtypes = (ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint)
    rename.restype = ctypes.c_int
    if rename(parent, os.fsencode(temporary), parent, os.fsencode(KEY_NAME), 1) != 0:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error))


def load_posix_key(db):
    if not _supports_atomic_key_publication() or not SAFE or os.unlink not in os.supports_dir_fd:
        return None
    uid = os.geteuid()
    try:
        with ExitStack() as stack:
            parent = _open_database_parent(stack, Path(db), uid)
            try:
                key = _read_key(parent, uid)
            except FileNotFoundError:
                temporary = ".source-snapshot-" + secrets.token_hex(16) + ".tmp"
                flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
                fd = os.open(temporary, flags, 0o600, dir_fd=parent)
                published = False
                try:
                    with os.fdopen(fd, "wb") as stream:
                        stream.write(secrets.token_bytes(32))
                        stream.flush()
                        os.fsync(stream.fileno())
                    try:
                        _publish_key(parent, temporary)
                    except FileExistsError:
                        pass  # another writer won; only use its validated key
                    else:
                        published = True
                finally:
                    if not published:
                        os.unlink(temporary, dir_fd=parent)
                key = _read_key(parent, uid)
            # Also sync when a racing reader observes the new name before its
            # publisher fsyncs the directory. Never return a known unsynced key.
            os.fsync(parent)
            return key
    except (OSError, ValueError):
        return None
