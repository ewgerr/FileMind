from __future__ import annotations

from database.repository import Repository


class SearchEngine:
    def __init__(self, repository: Repository):
        self.repository = repository

    def search(self, query: str, **filters):
        return self.repository.query_documents(search=query, **filters)
