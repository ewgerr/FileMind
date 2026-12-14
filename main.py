from __future__ import annotations

import os
import sys

from PySide6.QtWidgets import QApplication

from config import APP_NAME, DB_PATH
from core.file_monitor import FileMonitor
from database.connection import DatabaseConnection
from database.migrations import run_migrations
from database.repository import Repository
from ui.main_window import MainWindow
from workers.indexing_worker import IndexingWorker


class Application:
    def __init__(self) -> None:
        os.environ.setdefault("QT_ENABLE_HIGHDPI_SCALING", "1")
        os.environ.setdefault("QT_AUTO_SCREEN_SCALE_FACTOR", "1")
        os.environ.setdefault("QT_SCALE_FACTOR_ROUNDING_POLICY", "PassThrough")

        self.app = QApplication(sys.argv)
        self.app.setApplicationName(APP_NAME)

        conn = DatabaseConnection(DB_PATH).connect()
        run_migrations(conn)
        self.repository = Repository(conn)

        self.window = MainWindow(self.repository)
        self.monitor = FileMonitor(self._on_file_changed)
        self._active_index_workers: list[IndexingWorker] = []

    def _on_file_changed(self, path):
        worker = IndexingWorker(self.repository, path, self.window)
        worker.finished_index.connect(lambda _ok, w=worker: self._cleanup_worker(w))
        self._active_index_workers.append(worker)
        worker.start()

    def _cleanup_worker(self, worker: IndexingWorker) -> None:
        if worker in self._active_index_workers:
            self._active_index_workers.remove(worker)
        self.window.refresh_all()

    def run(self) -> int:
        roots = self.window._get_scan_roots()
        self.monitor.start(roots)
        self.window.showMaximized()
        code = self.app.exec()
        self.monitor.stop()
        return code


if __name__ == "__main__":
    raise SystemExit(Application().run())
