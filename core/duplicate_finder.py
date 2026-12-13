from __future__ import annotations

from collections import defaultdict

from database.repository import Repository


class DuplicateFinder:
    def __init__(self, repository: Repository):
        self.repository = repository

    def find_groups(self) -> list[dict]:
        rows = self.repository.conn.execute(
            """
            SELECT id, file_name, path, size, sha256
            FROM documents
            WHERE sha256 IS NOT NULL AND is_missing = 0
            ORDER BY size DESC
            """
        ).fetchall()

        by_size: dict[int, list] = defaultdict(list)
        for row in rows:
            by_size[row["size"]].append(row)

        groups: list[dict] = []
        for size, same_size in by_size.items():
            if len(same_size) < 2:
                continue

            by_hash: dict[str, list] = defaultdict(list)
            for row in same_size:
                by_hash[row["sha256"]].append(row)

            for digest, items in by_hash.items():
                if digest and len(items) > 1:
                    groups.append(
                        {
                            "sha256": digest,
                            "size": size,
                            "count": len(items),
                            "wasted_bytes": size * (len(items) - 1),
                            "files": [dict(item) for item in items],
                        }
                    )

        groups.sort(key=lambda g: g["wasted_bytes"], reverse=True)
        return groups
