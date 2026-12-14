from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QMutex, QObject, QThread, Signal

from config import DB_PATH
from core.ai_assistant import LocalAIAssistant
from core.classifier import Classifier
from core.parser import DocumentParser
from core.scanner import FileScanner, ScannerControl
from database.connection import DatabaseConnection
from database.repository import Repository
from utils.logger import get_logger


class ScanWorker(QThread):
    progress = Signal(str, int, float)
    status = Signal(str)
    finished_scan = Signal(dict)
    document_indexed = Signal(dict)

    def __init__(self, repository: Repository, roots: list[Path], parent: QObject | None = None):
        super().__init__(parent)
        self.repository = repository
        self.roots = roots
        self.scanner = FileScanner()
        self.control = ScannerControl()
        self.parser = DocumentParser()
        self.classifier = Classifier(repository)
        self.log = get_logger("scan-worker")
        self._mutex = QMutex()

    def run(self) -> None:
        thread_conn = DatabaseConnection(DB_PATH).connect()
        repository = Repository(thread_conn)
        classifier = Classifier(repository)
        ai = LocalAIAssistant(repository)
        tesseract_path = repository.get_setting("tesseract_path", "").strip()
        if tesseract_path:
            os.environ["FILEMIND_TESSERACT_CMD"] = tesseract_path

        stats = {
            "scanned_files": 0,
            "indexed_files": 0,
            "skipped_files": 0,
            "failed_files": 0,
        }
        seen: set[str] = set()

        scan_id = repository.start_scan_history([str(r) for r in self.roots])
        self.status.emit("Сканування розпочато")

        try:
            for item in self.scanner.scan(self.roots, self.control, self._on_progress):
                if self.control.stopped:
                    break

                stats["scanned_files"] += 1
                path = item.path

                try:
                    normalized = str(path.resolve()).lower()
                except Exception:
                    stats["skipped_files"] += 1
                    continue

                seen.add(normalized)
                existing = repository.get_document_by_path(normalized)

                try:
                    st = path.stat()
                except Exception:
                    stats["skipped_files"] += 1
                    continue

                if existing and existing["modified_at"]:
                    try:
                        if datetime.fromisoformat(existing["modified_at"]).timestamp() >= st.st_mtime:
                            stats["skipped_files"] += 1
                            continue
                    except Exception:
                        pass

                try:
                    rec, parse_status = self.parser.parse(path)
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
                    stats["indexed_files"] += 1
                    self.document_indexed.emit(
                        {
                            "id": doc_id,
                            "file_name": rec.file_name,
                            "path": rec.path,
                            "extension": rec.extension,
                        }
                    )
                except Exception as exc:
                    stats["failed_files"] += 1
                    self.log.exception("Помилка індексації %s: %s", path, exc)

            repository.mark_missing_outside([str(r) for r in self.roots], seen)
            status = "stopped" if self.control.stopped else "success"
            repository.finish_scan_history(scan_id, stats, status)
            self.status.emit("Сканування завершено" if status == "success" else "Сканування зупинено")
            self.finished_scan.emit(stats)
            thread_conn.close()
        except Exception as exc:
            self.log.exception("Критична помилка сканування: %s", exc)
            repository.finish_scan_history(scan_id, stats, "failed")
            self.status.emit("Сканування завершено з помилками")
            self.finished_scan.emit(stats)
            thread_conn.close()

    def _on_progress(self, current_dir: str, found_count: int, elapsed: float) -> None:
        self.progress.emit(current_dir, found_count, elapsed)

    def pause_scan(self) -> None:
        self.control.pause()
        self.status.emit("Сканування призупинено")

    def resume_scan(self) -> None:
        self.control.resume()
        self.status.emit("Сканування продовжено")

    def stop_scan(self) -> None:
        self.control.stop()
        self.status.emit("Зупинка сканування...")
