from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from database.models import DocumentRecord


class Repository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def get_setting(self, key: str, default: str = "") -> str:
        row = self.conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        return row[0] if row else default

    def set_setting(self, key: str, value: str) -> None:
        self.conn.execute(
            "INSERT INTO settings(key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )
        self.conn.commit()

    def get_categories(self) -> list[sqlite3.Row]:
        return self.conn.execute("SELECT id, name, keywords FROM categories ORDER BY name").fetchall()

    def upsert_category(self, name: str, keywords: str, category_id: int | None = None) -> None:
        if category_id:
            self.conn.execute(
                "UPDATE categories SET name = ?, keywords = ? WHERE id = ?",
                (name, keywords, category_id),
            )
        else:
            self.conn.execute(
                "INSERT INTO categories(name, keywords) VALUES (?, ?)",
                (name, keywords),
            )
        self.conn.commit()

    def delete_category(self, category_id: int) -> None:
        self.conn.execute("UPDATE documents SET category_id = NULL WHERE category_id = ?", (category_id,))
        self.conn.execute("DELETE FROM categories WHERE id = ?", (category_id,))
        self.conn.commit()

    def get_document_by_path(self, normalized_path: str) -> sqlite3.Row | None:
        return self.conn.execute(
            "SELECT * FROM documents WHERE normalized_path = ?",
            (normalized_path,),
        ).fetchone()

    def upsert_document(self, rec: DocumentRecord) -> int:
        existing = self.get_document_by_path(rec.normalized_path)
        if existing:
            category_id = existing["category_id"] if existing["is_manual_category"] else rec.category_id
            is_manual = existing["is_manual_category"]
            self.conn.execute(
                """
                UPDATE documents SET
                    file_name = ?, path = ?, extension = ?, size = ?, created_at = ?, modified_at = ?,
                    pages = ?, words = ?, description = ?, category_id = ?, sha256 = ?, status = ?,
                    content_text = ?, last_scanned_at = ?, is_missing = 0
                WHERE normalized_path = ?
                """,
                (
                    rec.file_name,
                    rec.path,
                    rec.extension,
                    rec.size,
                    rec.created_at,
                    rec.modified_at,
                    rec.pages,
                    rec.words,
                    rec.description,
                    category_id,
                    rec.sha256,
                    rec.status,
                    rec.content_text,
                    rec.last_scanned_at,
                    rec.normalized_path,
                ),
            )
            row_id = existing["id"]
            if is_manual:
                self.conn.execute(
                    "UPDATE documents SET is_manual_category = 1 WHERE id = ?",
                    (row_id,),
                )
        else:
            uid = rec.uid or str(uuid.uuid4())
            self.conn.execute(
                """
                INSERT INTO documents(
                    uid, file_name, path, normalized_path, extension, size,
                    created_at, modified_at, pages, words, description, category_id,
                    sha256, status, content_text, last_scanned_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    uid,
                    rec.file_name,
                    rec.path,
                    rec.normalized_path,
                    rec.extension,
                    rec.size,
                    rec.created_at,
                    rec.modified_at,
                    rec.pages,
                    rec.words,
                    rec.description,
                    rec.category_id,
                    rec.sha256,
                    rec.status,
                    rec.content_text,
                    rec.last_scanned_at,
                ),
            )
            row_id = self.conn.execute("SELECT last_insert_rowid()").fetchone()[0]

        self.conn.commit()
        return int(row_id)

    def update_document_category(self, doc_id: int, category_id: int | None) -> None:
        self.conn.execute(
            "UPDATE documents SET category_id = ?, is_manual_category = 1 WHERE id = ?",
            (category_id, doc_id),
        )
        self.conn.commit()

    def set_favorite(self, doc_id: int, enabled: bool) -> None:
        if enabled:
            self.conn.execute(
                "INSERT OR IGNORE INTO favorites(document_id, created_at) VALUES (?, ?)",
                (doc_id, datetime.now().isoformat()),
            )
            self.conn.execute("UPDATE documents SET is_favorite = 1 WHERE id = ?", (doc_id,))
        else:
            self.conn.execute("DELETE FROM favorites WHERE document_id = ?", (doc_id,))
            self.conn.execute("UPDATE documents SET is_favorite = 0 WHERE id = ?", (doc_id,))
        self.conn.commit()

    def update_document_tags(self, doc_id: int, tags: list[str]) -> None:
        self.conn.execute("DELETE FROM document_tags WHERE document_id = ?", (doc_id,))
        for tag in tags:
            self.conn.execute("INSERT OR IGNORE INTO tags(name) VALUES (?)", (tag,))
            tag_id = self.conn.execute("SELECT id FROM tags WHERE name = ?", (tag,)).fetchone()[0]
            self.conn.execute(
                "INSERT OR IGNORE INTO document_tags(document_id, tag_id) VALUES (?, ?)",
                (doc_id, tag_id),
            )

        tags_text = ", ".join(tags)
        self.conn.execute("UPDATE documents SET tags_text = ? WHERE id = ?", (tags_text, doc_id))
        self.conn.commit()

    def query_documents(
        self,
        search: str = "",
        extension: str | None = None,
        category_id: int | None = None,
        path_prefix: str | None = None,
        min_size: int | None = None,
        max_size: int | None = None,
        created_from: str | None = None,
        created_to: str | None = None,
        modified_from: str | None = None,
        modified_to: str | None = None,
        favorites_only: bool = False,
        missing_only: bool = False,
        duplicates_only: bool = False,
        limit: int = 200,
        offset: int = 0,
        sort_by: str = "modified_at",
        sort_order: str = "DESC",
    ) -> list[sqlite3.Row]:
        allowed_sort = {
            "file_name": "d.file_name",
            "size": "d.size",
            "created_at": "d.created_at",
            "modified_at": "d.modified_at",
        }
        sort_col = allowed_sort.get(sort_by, "d.modified_at")
        order = "ASC" if sort_order.upper() == "ASC" else "DESC"

        where = ["1=1"]
        params: list[Any] = []

        if search.strip():
            where.append(
                "d.id IN (SELECT rowid FROM documents_fts WHERE documents_fts MATCH ?)"
            )
            params.append(search.strip())

        if extension:
            where.append("d.extension = ?")
            params.append(extension)

        if category_id is not None:
            where.append("d.category_id = ?")
            params.append(category_id)

        if path_prefix:
            where.append("LOWER(d.path) LIKE ?")
            params.append(f"{path_prefix.lower()}%")

        if min_size is not None:
            where.append("d.size >= ?")
            params.append(min_size)

        if max_size is not None and max_size > 0:
            where.append("d.size <= ?")
            params.append(max_size)

        if created_from:
            where.append("d.created_at >= ?")
            params.append(created_from)

        if created_to:
            where.append("d.created_at <= ?")
            params.append(created_to)

        if modified_from:
            where.append("d.modified_at >= ?")
            params.append(modified_from)

        if modified_to:
            where.append("d.modified_at <= ?")
            params.append(modified_to)

        if favorites_only:
            where.append("d.is_favorite = 1")

        if missing_only:
            where.append("d.is_missing = 1")

        if duplicates_only:
            where.append(
                "d.sha256 IN (SELECT sha256 FROM documents WHERE sha256 IS NOT NULL GROUP BY sha256 HAVING COUNT(*) > 1)"
            )

        sql = f"""
            SELECT d.*, c.name AS category_name
            FROM documents d
            LEFT JOIN categories c ON c.id = d.category_id
            WHERE {' AND '.join(where)}
            ORDER BY {sort_col} {order}
            LIMIT ? OFFSET ?
        """
        params.extend([limit, offset])
        return self.conn.execute(sql, params).fetchall()

    def available_disks(self) -> list[str]:
        rows = self.conn.execute(
            "SELECT DISTINCT SUBSTR(path, 1, 2) AS disk FROM documents WHERE LENGTH(path) >= 2 ORDER BY disk"
        ).fetchall()
        return [r["disk"] for r in rows if r["disk"]]

    def stats(self) -> dict[str, int]:
        row = self.conn.execute(
            """
            SELECT
                COUNT(*) AS total,
                COALESCE(SUM(size), 0) AS total_size,
                SUM(CASE WHEN extension = '.pdf' THEN 1 ELSE 0 END) AS pdf_count,
                SUM(CASE WHEN extension IN ('.doc', '.docx') THEN 1 ELSE 0 END) AS word_count,
                SUM(CASE WHEN extension = '.txt' THEN 1 ELSE 0 END) AS txt_count,
                SUM(CASE WHEN is_missing = 1 THEN 1 ELSE 0 END) AS missing_count
            FROM documents
            """
        ).fetchone()
        dup_count = self.conn.execute(
            "SELECT COUNT(*) FROM (SELECT sha256 FROM documents WHERE sha256 IS NOT NULL GROUP BY sha256 HAVING COUNT(*) > 1)"
        ).fetchone()[0]

        return {
            "total": row["total"] or 0,
            "total_size": row["total_size"] or 0,
            "pdf_count": row["pdf_count"] or 0,
            "word_count": row["word_count"] or 0,
            "txt_count": row["txt_count"] or 0,
            "missing_count": row["missing_count"] or 0,
            "duplicate_groups": dup_count,
        }

    def category_distribution(self) -> list[tuple[str, int]]:
        rows = self.conn.execute(
            """
            SELECT COALESCE(c.name, 'Без категорії') AS name, COUNT(*) AS cnt
            FROM documents d
            LEFT JOIN categories c ON c.id = d.category_id
            GROUP BY COALESCE(c.name, 'Без категорії')
            ORDER BY cnt DESC
            """
        ).fetchall()
        return [(r["name"], r["cnt"]) for r in rows]

    def recent_documents(self, limit: int = 15) -> list[sqlite3.Row]:
        return self.conn.execute(
            """
            SELECT d.*, c.name AS category_name
            FROM documents d
            LEFT JOIN categories c ON c.id = d.category_id
            ORDER BY d.last_scanned_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    def timeline_distribution(self) -> list[tuple[str, int]]:
        rows = self.conn.execute(
            """
            SELECT SUBSTR(COALESCE(modified_at, created_at), 1, 7) AS period, COUNT(*) AS cnt
            FROM documents
            WHERE COALESCE(modified_at, created_at) IS NOT NULL
            GROUP BY period
            ORDER BY period DESC
            """
        ).fetchall()
        return [(r["period"], r["cnt"]) for r in rows if r["period"]]

    def export_rows(self) -> list[sqlite3.Row]:
        return self.conn.execute(
            """
            SELECT
                d.id,
                d.file_name,
                d.path,
                d.extension,
                d.size,
                d.created_at,
                d.modified_at,
                d.pages,
                d.words,
                d.description,
                c.name AS category,
                d.tags_text,
                d.sha256,
                d.status,
                d.last_scanned_at
            FROM documents d
            LEFT JOIN categories c ON c.id = d.category_id
            ORDER BY d.modified_at DESC
            """
        ).fetchall()

    def mark_missing_outside(self, scanned_roots: list[str], seen_normalized_paths: set[str]) -> None:
        docs = self.conn.execute("SELECT id, normalized_path FROM documents").fetchall()
        scanned_roots_lower = [str(Path(r)).lower() for r in scanned_roots]

        for doc in docs:
            p = doc["normalized_path"]
            belongs = any(p.startswith(root) for root in scanned_roots_lower)
            if belongs and p not in seen_normalized_paths:
                self.conn.execute("UPDATE documents SET is_missing = 1, status = 'missing' WHERE id = ?", (doc["id"],))

        self.conn.commit()

    def start_scan_history(self, roots: list[str]) -> int:
        self.conn.execute(
            "INSERT INTO scan_history(started_at, roots, status) VALUES (?, ?, ?)",
            (datetime.now().isoformat(), json.dumps(roots, ensure_ascii=False), "running"),
        )
        scan_id = self.conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        self.conn.commit()
        return int(scan_id)

    def finish_scan_history(self, scan_id: int, stats: dict[str, int], status: str) -> None:
        self.conn.execute(
            """
            UPDATE scan_history
            SET finished_at = ?, scanned_files = ?, indexed_files = ?, skipped_files = ?, failed_files = ?, status = ?
            WHERE id = ?
            """,
            (
                datetime.now().isoformat(),
                stats.get("scanned_files", 0),
                stats.get("indexed_files", 0),
                stats.get("skipped_files", 0),
                stats.get("failed_files", 0),
                status,
                scan_id,
            ),
        )
        self.conn.commit()

    def clear_index(self) -> None:
        self.conn.execute("DELETE FROM document_tags")
        self.conn.execute("DELETE FROM favorites")
        self.conn.execute("DELETE FROM documents")
        self.conn.execute("DELETE FROM tags")
        self.conn.commit()
