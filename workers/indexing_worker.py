from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QObject, QThread, Signal

from config import DB_PATH
from core.classifier import Classifier
from core.parser import DocumentParser
from database.connection import DatabaseConnection
from database.repository import Repository
from utils.logger import get_logger


class IndexingWorker(QThread):
    finished_index = Signal(bool)

    def __init__(self, repository: Repository, path: Path, parent: QObject | None = None):
        super().__init__(parent)
        self.repository = repository
        self.path = path
        self.parser = DocumentParser()
        self.classifier = Classifier(repository)
        self.log = get_logger("indexing-worker")

    def run(self) -> None:
        thread_conn = DatabaseConnection(DB_PATH).connect()
        repository = Repository(thread_conn)
        classifier = Classifier(repository)

        try:
            if not self.path.exists():
                self.finished_index.emit(False)
                thread_conn.close()
                return

            rec, parse_status = self.parser.parse(self.path)
            fulltext_enabled = repository.get_setting("full_text_indexing", "1") == "1"
            if not fulltext_enabled:
                rec.content_text = ""
            cat_name = classifier.categorize(rec.file_name, rec.path, rec.content_text)
            cat_row = repository.conn.execute(
                "SELECT id FROM categories WHERE name = ?",
                (cat_name,),
            ).fetchone()
            rec.category_id = cat_row[0] if cat_row else None
            rec.status = parse_status
            repository.upsert_document(rec)
            self.finished_index.emit(True)
            thread_conn.close()
        except Exception as exc:
            self.log.exception("Індексація зміни файлу не вдалася: %s", exc)
            self.finished_index.emit(False)
            thread_conn.close()
