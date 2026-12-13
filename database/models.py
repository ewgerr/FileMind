from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(slots=True)
class DocumentRecord:
    id: int | None
    uid: str
    file_name: str
    path: str
    normalized_path: str
    extension: str
    size: int
    created_at: str
    modified_at: str
    pages: int | None
    words: int | None
    description: str
    category_id: int | None
    sha256: str | None
    status: str
    last_scanned_at: str
    content_text: str
    is_manual_category: int = 0
    is_missing: int = 0


@dataclass(slots=True)
class ScanStats:
    scanned_files: int = 0
    indexed_files: int = 0
    skipped_files: int = 0
    failed_files: int = 0
    started_at: datetime | None = None
    finished_at: datetime | None = None
