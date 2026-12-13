from __future__ import annotations

import re
from typing import Iterable

from config import MAX_DESCRIPTION_WORDS, MIN_DESCRIPTION_WORDS

MULTI_SPACE_RE = re.compile(r"\s+")
SPECIAL_RE = re.compile(r"[^\w\s\-.,;:!?()№%/\\]", flags=re.UNICODE)
PAGE_NUMBER_RE = re.compile(r"^(стор\.|page)?\s*\d+\s*(/\s*\d+)?$", flags=re.IGNORECASE)


def clean_text(text: str) -> str:
    lines: list[str] = []
    seen_headers: dict[str, int] = {}

    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if PAGE_NUMBER_RE.match(line):
            continue

        compact = MULTI_SPACE_RE.sub(" ", line)
        cleaned = SPECIAL_RE.sub("", compact).strip()
        if not cleaned:
            continue

        key = cleaned.lower()
        seen_headers[key] = seen_headers.get(key, 0) + 1

        # Пропускаємо службові повторювані рядки
        if seen_headers[key] > 4 and len(cleaned.split()) <= 8:
            continue

        lines.append(cleaned)

    return "\n".join(lines)


def word_count(text: str) -> int:
    return len([w for w in re.split(r"\s+", text.strip()) if w])


def make_description(text: str, min_words: int = MIN_DESCRIPTION_WORDS, max_words: int = MAX_DESCRIPTION_WORDS) -> str:
    flattened = MULTI_SPACE_RE.sub(" ", text.replace("\n", " ")).strip()
    words = [w for w in flattened.split(" ") if w]
    if not words:
        return ""

    limit = max_words if len(words) >= min_words else min(len(words), max_words)
    selected = words[:limit]
    description = " ".join(selected)
    if len(words) > limit:
        description += "…"
    return description


def normalize_keywords(items: Iterable[str]) -> list[str]:
    result: list[str] = []
    for item in items:
        for part in re.split(r"[,;]", item):
            token = part.strip().lower()
            if token and token not in result:
                result.append(token)
    return result
