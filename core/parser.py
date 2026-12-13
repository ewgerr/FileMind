from __future__ import annotations

import uuid
from datetime import datetime
from pathlib import Path

from database.models import DocumentRecord
from parsers.doc_parser import parse_doc
from parsers.docx_parser import parse_docx
from parsers.pdf_parser import parse_pdf
from parsers.txt_parser import parse_txt
from utils.file_utils import file_sha256, normalize_path
from utils.text_utils import clean_text, make_description, word_count


class DocumentParser:
    def parse(self, path: Path) -> tuple[DocumentRecord, str]:
        extension = path.suffix.lower()
        st = path.stat()

        text = ""
        pages = None
        status = "unsupported"

        if extension == ".pdf":
            text, pages, status = parse_pdf(path)
        elif extension == ".docx":
            text, pages, status = parse_docx(path)
        elif extension == ".doc":
            text, pages, status = parse_doc(path)
        elif extension == ".txt":
            text, pages, status = parse_txt(path)

        cleaned = clean_text(text)
        words = word_count(cleaned) if cleaned else 0
        description = make_description(cleaned)

        try:
            digest = file_sha256(path)
        except Exception:
            digest = None

        rec = DocumentRecord(
            id=None,
            uid=str(uuid.uuid4()),
            file_name=path.name,
            path=str(path),
            normalized_path=normalize_path(path),
            extension=extension,
            size=st.st_size,
            created_at=datetime.fromtimestamp(st.st_ctime).isoformat(),
            modified_at=datetime.fromtimestamp(st.st_mtime).isoformat(),
            pages=pages,
            words=words,
            description=description,
            category_id=None,
            sha256=digest,
            status=status,
            last_scanned_at=datetime.now().isoformat(),
            content_text=cleaned,
        )
        return rec, status
