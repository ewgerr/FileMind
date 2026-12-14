from __future__ import annotations

import re
from collections import Counter
from typing import Iterable

from database.repository import Repository


STOPWORDS = {
    "і", "й", "та", "або", "на", "у", "в", "до", "від", "за", "із", "з", "по", "про", "для",
    "the", "a", "an", "of", "to", "in", "on", "at", "for", "and", "or", "with", "by",
    "це", "цей", "ця", "ці", "that", "this", "is", "are", "be", "як", "що", "чи",
}

TOKEN_RE = re.compile(r"[\w\-]{3,}", re.UNICODE)


class LocalAIAssistant:
    def __init__(self, repository: Repository):
        self.repository = repository

    def smart_fts_query(self, query: str) -> str:
        tokens = [t.lower() for t in TOKEN_RE.findall(query) if t.lower() not in STOPWORDS]
        if not tokens:
            return query.strip()
        return " OR ".join(tokens[:8])

    def extract_keywords(self, text: str, top_n: int = 8) -> list[str]:
        tokens = [t.lower() for t in TOKEN_RE.findall(text) if t.lower() not in STOPWORDS]
        freq = Counter(tokens)
        return [w for w, _ in freq.most_common(top_n)]

    def find_similar_documents(self, doc_id: int, limit: int = 5) -> list[dict]:
        base = self.repository.conn.execute(
            "SELECT id, file_name, extension, content_text, description FROM documents WHERE id = ?",
            (doc_id,),
        ).fetchone()
        if not base:
            return []

        base_text = f"{base['file_name']} {base['content_text']} {base['description']}"
        base_tokens = set(self.extract_keywords(base_text, top_n=24))
        if not base_tokens:
            return []

        candidates = self.repository.conn.execute(
            """
            SELECT id, file_name, path, extension, modified_at, description, content_text
            FROM documents
            WHERE id <> ? AND extension = ? AND is_missing = 0
            ORDER BY modified_at DESC
            LIMIT 800
            """,
            (doc_id, base["extension"]),
        ).fetchall()

        scored: list[tuple[float, dict]] = []
        for row in candidates:
            text = f"{row['file_name']} {row['content_text']} {row['description']}"
            cand_tokens = set(self.extract_keywords(text, top_n=24))
            if not cand_tokens:
                continue
            inter = len(base_tokens & cand_tokens)
            union = len(base_tokens | cand_tokens)
            score = inter / union if union else 0.0
            if score >= 0.2:
                scored.append((score, dict(row)))

        scored.sort(key=lambda x: x[0], reverse=True)
        result: list[dict] = []
        for score, data in scored[:limit]:
            data["similarity"] = round(score, 3)
            result.append(data)
        return result

    def answer_question(self, question: str) -> str:
        q = question.strip()
        if not q:
            return "Введіть запитання, будь ласка."

        smart = self.smart_fts_query(q)
        rows = self.repository.query_documents(search=smart, limit=8, offset=0)
        docs = [dict(r) for r in rows]

        if not docs:
            return "За цим запитом документів не знайдено."

        cat_counter = Counter((d.get("category_name") or "Без категорії") for d in docs)
        top_cats = ", ".join([f"{name} ({cnt})" for name, cnt in cat_counter.most_common(3)])

        lines = [
            f"Знайдено {len(docs)} релевантних документів.",
            f"Найчастіші категорії: {top_cats}.",
            "Найбільш релевантні файли:",
        ]
        for d in docs[:5]:
            desc = (d.get("description") or "").strip()
            if len(desc) > 160:
                desc = desc[:160] + "…"
            lines.append(f"- {d.get('file_name')} | {d.get('path')} | {desc}")

        return "\n".join(lines)
