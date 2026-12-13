from __future__ import annotations

import ctypes
import hashlib
import os
import stat
import subprocess
from pathlib import Path


FILE_ATTRIBUTE_HIDDEN = 0x2
FILE_ATTRIBUTE_SYSTEM = 0x4


def normalize_path(path: Path) -> str:
    return str(path.resolve()).lower()


def file_sha256(path: Path, chunk_size: int = 1024 * 1024) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            hasher.update(chunk)
    return hasher.hexdigest()


def is_hidden_or_system(path: Path) -> bool:
    try:
        attrs = ctypes.windll.kernel32.GetFileAttributesW(str(path))
        if attrs == -1:
            return False
        return bool(attrs & FILE_ATTRIBUTE_HIDDEN or attrs & FILE_ATTRIBUTE_SYSTEM)
    except Exception:
        return False


def is_temp_office_file(path: Path) -> bool:
    name = path.name
    return name.startswith("~$") or name.endswith(".tmp")


def open_in_explorer(path: Path) -> None:
    subprocess.Popen(["explorer.exe", "/select,", str(path)], shell=False)


def safe_stat(path: Path) -> os.stat_result | None:
    try:
        return path.stat()
    except (PermissionError, FileNotFoundError, OSError):
        return None


def is_symlink_or_reparse(path: Path) -> bool:
    try:
        if path.is_symlink():
            return True
        st = path.lstat()
        return bool(st.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)
    except Exception:
        return False
