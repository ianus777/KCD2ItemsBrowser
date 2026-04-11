"""
pak_reader.py — open KCD2 PAK files (ZIP archives) even while the game is running.

On Windows, the game holds the PAK files open.  Python's default open() uses
FILE_SHARE_READ only, which can conflict.  open_pak() uses the Windows API with
FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE — the most permissive
share mode — so we can always read the files regardless of what the game is doing.

On non-Windows platforms it falls back to plain zipfile.ZipFile(path).
"""

from __future__ import annotations

import msvcrt
import os
import zipfile
from pathlib import Path


def open_pak(path: Path | str) -> zipfile.ZipFile:
    """Return a ZipFile for the given PAK path, using shared file access on Windows."""
    if os.name != "nt":
        return zipfile.ZipFile(path)

    import ctypes
    import ctypes.wintypes

    GENERIC_READ          = 0x80000000
    FILE_SHARE_READ       = 0x00000001
    FILE_SHARE_WRITE      = 0x00000002
    FILE_SHARE_DELETE     = 0x00000004
    OPEN_EXISTING         = 3
    FILE_ATTRIBUTE_NORMAL = 0x00000080
    INVALID_HANDLE_VALUE  = ctypes.wintypes.HANDLE(-1).value

    kernel32 = ctypes.windll.kernel32
    handle = kernel32.CreateFileW(
        str(path),
        GENERIC_READ,
        FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
        None,
        OPEN_EXISTING,
        FILE_ATTRIBUTE_NORMAL,
        None,
    )

    if handle == INVALID_HANDLE_VALUE:
        err = kernel32.GetLastError()
        raise OSError(f"Cannot open PAK '{path}' (Windows error {err})")

    # Transfer ownership of the handle to a Python fd, then to a file object.
    # msvcrt.open_osfhandle takes ownership — do NOT call CloseHandle afterwards.
    fd = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
    f  = os.fdopen(fd, "rb")
    return zipfile.ZipFile(f)
