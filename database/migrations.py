from __future__ import annotations

import sqlite3

from config import DEFAULT_CATEGORIES


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    keywords TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    uid TEXT NOT NULL UNIQUE,
    file_name TEXT NOT NULL,
    path TEXT NOT NULL,
    normalized_path TEXT NOT NULL UNIQUE,
    extension TEXT NOT NULL,
    size INTEGER NOT NULL,
    created_at TEXT,
    modified_at TEXT,
    pages INTEGER,
    words INTEGER,
    description TEXT,
    category_id INTEGER,
    tags_text TEXT NOT NULL DEFAULT '',
    sha256 TEXT,
    status TEXT NOT NULL,
    content_text TEXT NOT NULL DEFAULT '',
    is_manual_category INTEGER NOT NULL DEFAULT 0,
    is_favorite INTEGER NOT NULL DEFAULT 0,
    is_missing INTEGER NOT NULL DEFAULT 0,
    last_scanned_at TEXT NOT NULL,
    FOREIGN KEY(category_id) REFERENCES categories(id)
);

CREATE TABLE IF NOT EXISTS tags (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS document_tags (
    document_id INTEGER NOT NULL,
    tag_id INTEGER NOT NULL,
    PRIMARY KEY (document_id, tag_id),
    FOREIGN KEY(document_id) REFERENCES documents(id) ON DELETE CASCADE,
    FOREIGN KEY(tag_id) REFERENCES tags(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS favorites (
    document_id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    FOREIGN KEY(document_id) REFERENCES documents(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS scan_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    roots TEXT NOT NULL,
    scanned_files INTEGER NOT NULL DEFAULT 0,
    indexed_files INTEGER NOT NULL DEFAULT 0,
    skipped_files INTEGER NOT NULL DEFAULT 0,
    failed_files INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE VIRTUAL TABLE IF NOT EXISTS documents_fts USING fts5(
    file_name,
    path,
    description,
    content_text,
    category,
    tags,
    content='documents',
    content_rowid='id'
);

CREATE TRIGGER IF NOT EXISTS documents_ai AFTER INSERT ON documents BEGIN
  INSERT INTO documents_fts(rowid, file_name, path, description, content_text, category, tags)
  VALUES(
    new.id,
    new.file_name,
    new.path,
    COALESCE(new.description, ''),
    COALESCE(new.content_text, ''),
    COALESCE((SELECT name FROM categories WHERE id = new.category_id), ''),
    COALESCE(new.tags_text, '')
  );
END;

CREATE TRIGGER IF NOT EXISTS documents_ad AFTER DELETE ON documents BEGIN
  INSERT INTO documents_fts(documents_fts, rowid, file_name, path, description, content_text, category, tags)
  VALUES('delete', old.id, old.file_name, old.path, old.description, old.content_text, '', old.tags_text);
END;

CREATE TRIGGER IF NOT EXISTS documents_au AFTER UPDATE ON documents BEGIN
  INSERT INTO documents_fts(documents_fts, rowid, file_name, path, description, content_text, category, tags)
  VALUES('delete', old.id, old.file_name, old.path, old.description, old.content_text, '', old.tags_text);
  INSERT INTO documents_fts(rowid, file_name, path, description, content_text, category, tags)
  VALUES(
    new.id,
    new.file_name,
    new.path,
    COALESCE(new.description, ''),
    COALESCE(new.content_text, ''),
    COALESCE((SELECT name FROM categories WHERE id = new.category_id), ''),
    COALESCE(new.tags_text, '')
  );
END;
"""


def run_migrations(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA_SQL)

    existing = {row[0] for row in conn.execute("SELECT name FROM categories").fetchall()}
    for name in DEFAULT_CATEGORIES:
        if name not in existing:
            conn.execute(
                "INSERT INTO categories(name, keywords) VALUES (?, ?)",
                (name, ""),
            )

    defaults = {
        "theme": "dark",
        "full_text_indexing": "1",
        "category_rules": "{}",
        "last_scan_roots": "[]",
        "tesseract_path": "",
    }
    for key, value in defaults.items():
        conn.execute(
            "INSERT OR IGNORE INTO settings(key, value) VALUES (?, ?)",
            (key, value),
        )

    conn.commit()
