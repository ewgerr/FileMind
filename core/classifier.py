from __future__ import annotations

import json
from typing import Iterable

from database.repository import Repository
from utils.text_utils import normalize_keywords


DEFAULT_KEYWORDS: dict[str, list[str]] = {
    "Навчання": ["курс", "лекція", "семінар", "університет", "школ", "освіта", "навч"],
    "Робота": ["job", "work", "компан", "проєкт", "meeting", "task", "робот"],
    "Фінанси": ["рахунок", "invoice", "оплата", "банк", "подат", "грн", "бюджет"],
    "Договори": ["договір", "contract", "угода", "оренда", "підпис"],
    "Особисті документи": ["паспорт", "ідентифікац", "свідоцтво", "довідка", "заява"],
    "Наукові роботи": ["research", "дослідж", "стаття", "thesis", "методолог"],
    "Технічна документація": ["api", "spec", "інструкц", "manual", "архітектур"],
    "Звіти": ["звіт", "report", "аналіз", "показники", "статистика"],
    "Заяви": ["заява", "клопотання", "прошу", "request"],
}


class Classifier:
    def __init__(self, repository: Repository):
        self.repository = repository

    def _load_rules(self) -> dict[str, list[str]]:
        raw = self.repository.get_setting("category_rules", "{}")
        try:
            custom = json.loads(raw)
            if not isinstance(custom, dict):
                custom = {}
        except Exception:
            custom = {}

        rules = {k: list(v) for k, v in DEFAULT_KEYWORDS.items()}

        for row in self.repository.get_categories():
            name = row["name"]
            kws = normalize_keywords([row["keywords"]])
            if kws:
                rules[name] = kws

        for category, words in custom.items():
            if isinstance(words, list):
                rules[category] = [str(x).lower() for x in words]

        return rules

    def categorize(self, file_name: str, file_path: str, content: str) -> str:
        text = f"{file_name}\n{file_path}\n{content}".lower()
        rules = self._load_rules()

        best_category = "Інше"
        best_score = 0

        for category, keywords in rules.items():
            score = sum(1 for kw in keywords if kw and kw in text)
            if score > best_score:
                best_score = score
                best_category = category

        return best_category

    def update_custom_keywords(self, category: str, keywords: Iterable[str]) -> None:
        raw = self.repository.get_setting("category_rules", "{}")
        try:
            data = json.loads(raw)
            if not isinstance(data, dict):
                data = {}
        except Exception:
            data = {}

        data[category] = list(normalize_keywords(keywords))
        self.repository.set_setting("category_rules", json.dumps(data, ensure_ascii=False))
