from __future__ import annotations

from pathlib import Path
from typing import Callable

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from config import SUPPORTED_EXTENSIONS


class _Handler(FileSystemEventHandler):
    def __init__(self, callback: Callable[[Path], None]):
        super().__init__()
        self.callback = callback

    def on_created(self, event):
        if not event.is_directory:
            p = Path(event.src_path)
            if p.suffix.lower() in SUPPORTED_EXTENSIONS:
                self.callback(p)

    def on_modified(self, event):
        if not event.is_directory:
            p = Path(event.src_path)
            if p.suffix.lower() in SUPPORTED_EXTENSIONS:
                self.callback(p)


class FileMonitor:
    def __init__(self, callback: Callable[[Path], None]):
        self.callback = callback
        self.observer = Observer()

    def start(self, roots: list[Path]) -> None:
        handler = _Handler(self.callback)
        for root in roots:
            if root.exists():
                self.observer.schedule(handler, str(root), recursive=True)
        self.observer.start()

    def stop(self) -> None:
        if self.observer.is_alive():
            self.observer.stop()
            self.observer.join(timeout=3)
