from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtCore import QObject, QThread, Signal

from config import DB_PATH
from core.ai_assistant import LocalAIAssistant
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
        ai = LocalAIAssistant(repository)
        tesseract_path = repository.get_setting("tesseract_path", "").strip()
        if tesseract_path:
            os.environ["FILEMIND_TESSERACT_CMD"] = tesseract_path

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
            doc_id = repository.upsert_document(rec)
            existing_tags = repository.conn.execute(
                "SELECT tags_text FROM documents WHERE id = ?",
                (doc_id,),
            ).fetchone()
            has_tags = bool(existing_tags and (existing_tags["tags_text"] or "").strip())
            if not has_tags and rec.content_text:
                auto_tags = ai.extract_keywords(rec.content_text, top_n=8)
                if auto_tags:
                    repository.update_document_tags(doc_id, auto_tags)
            self.finished_index.emit(True)
            thread_conn.close()
        except Exception as exc:
            self.log.exception("Індексація зміни файлу не вдалася: %s", exc)
            self.finished_index.emit(False)
            thread_conn.close()
