from pathlib import Path

from database.connection import DatabaseConnection
from database.migrations import run_migrations
from database.models import DocumentRecord
from database.repository import Repository


def test_upsert_document_unique_path(tmp_path: Path):
    db_path = tmp_path / "t.db"
    conn = DatabaseConnection(db_path).connect()
    run_migrations(conn)
    repo = Repository(conn)

    rec = DocumentRecord(
        id=None,
        uid="u1",
        file_name="a.txt",
        path="C:/a.txt",
        normalized_path="c:/a.txt",
        extension=".txt",
        size=1,
        created_at="2026-01-01T10:00:00",
        modified_at="2026-01-01T10:00:00",
        pages=None,
        words=1,
        description="desc",
        category_id=None,
        sha256="h1",
        status="ok",
        last_scanned_at="2026-01-01T10:00:00",
        content_text="hello",
    )

    a = repo.upsert_document(rec)
    b = repo.upsert_document(rec)
    assert a == b
    rows = repo.query_documents()
    assert len(rows) == 1
