from __future__ import annotations

import os
import string
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable, Iterator

from config import SKIP_DIR_NAMES, SUPPORTED_EXTENSIONS
from utils.file_utils import is_hidden_or_system, is_symlink_or_reparse, is_temp_office_file, normalize_path


@dataclass(slots=True)
class ScanItem:
    path: Path
    root: Path


class ScannerControl:
    def __init__(self) -> None:
        self.paused = False
        self.stopped = False

    def pause(self) -> None:
        self.paused = True

    def resume(self) -> None:
        self.paused = False

    def stop(self) -> None:
        self.stopped = True


class FileScanner:
    def __init__(self) -> None:
        self._visited_dirs: set[str] = set()

    @staticmethod
    def get_local_drives() -> list[Path]:
        drives: list[Path] = []
        for letter in string.ascii_uppercase:
            p = Path(f"{letter}:/")
            if p.exists():
                drives.append(p)
        return drives

    @staticmethod
    def quick_locations() -> dict[str, Path]:
        home = Path.home()
        return {
            "Робочий стіл": home / "Desktop",
            "Документи": home / "Documents",
            "Завантаження": home / "Downloads",
        }

    def should_skip_dir(self, path: Path) -> bool:
        name = path.name.lower().strip()
        if name in SKIP_DIR_NAMES:
            return True
        if is_symlink_or_reparse(path):
            return True
        if is_hidden_or_system(path):
            return True

        norm = normalize_path(path)
        if norm in self._visited_dirs:
            return True
        self._visited_dirs.add(norm)
        return False

    def should_include_file(self, path: Path) -> bool:
        if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            return False
        if is_hidden_or_system(path):
            return False
        if is_temp_office_file(path):
            return False
        return True

    def scan(
        self,
        roots: Iterable[Path],
        control: ScannerControl,
        progress_callback: Callable[[str, int, float], None] | None = None,
    ) -> Iterator[ScanItem]:
        start = time.perf_counter()
        count = 0

        for root in roots:
            if not root.exists():
                continue
            for dirpath, dirnames, filenames in os.walk(root, topdown=True, followlinks=False):
                if control.stopped:
                    return

                while control.paused and not control.stopped:
                    time.sleep(0.15)

                current_dir = Path(dirpath)
                if self.should_skip_dir(current_dir):
                    dirnames[:] = []
                    continue

                filtered_dirs: list[str] = []
                for d in dirnames:
                    d_path = current_dir / d
                    try:
                        if not self.should_skip_dir(d_path):
                            filtered_dirs.append(d)
                    except Exception:
                        continue
                dirnames[:] = filtered_dirs

                for name in filenames:
                    if control.stopped:
                        return

                    file_path = current_dir / name
                    try:
                        if not self.should_include_file(file_path):
                            continue
                    except Exception:
                        continue

                    count += 1
                    elapsed = time.perf_counter() - start
                    if progress_callback:
                        progress_callback(str(current_dir), count, elapsed)
                    yield ScanItem(path=file_path, root=root)
