from pathlib import Path

from core.duplicate_finder import DuplicateFinder
from database.connection import DatabaseConnection
from database.migrations import run_migrations
from database.models import DocumentRecord
from database.repository import Repository


def test_duplicate_groups(tmp_path: Path):
    db_path = tmp_path / "d.db"
    conn = DatabaseConnection(db_path).connect()
    run_migrations(conn)
    repo = Repository(conn)

    for i in range(2):
        repo.upsert_document(
            DocumentRecord(
                id=None,
                uid=f"u{i}",
                file_name=f"f{i}.txt",
                path=f"C:/f{i}.txt",
                normalized_path=f"c:/f{i}.txt",
                extension=".txt",
                size=10,
                created_at="2026-01-01T10:00:00",
                modified_at="2026-01-01T10:00:00",
                pages=None,
                words=1,
                description="",
                category_id=None,
                sha256="same",
                status="ok",
                last_scanned_at="2026-01-01T10:00:00",
                content_text="",
            )
        )

    groups = DuplicateFinder(repo).find_groups()
    assert len(groups) == 1
    assert groups[0]["count"] == 2
