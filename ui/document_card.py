from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget


def _fmt_size(size: int) -> str:
    units = ["B", "KB", "MB", "GB", "TB"]
    value = float(size)
    idx = 0
    while value >= 1024 and idx < len(units) - 1:
        value /= 1024
        idx += 1
    return f"{value:.1f} {units[idx]}"


class DocumentCard(QFrame):
    open_requested = Signal(dict)
    preview_requested = Signal(dict)
    reveal_requested = Signal(dict)
    copy_requested = Signal(dict)
    favorite_requested = Signal(dict)
    info_requested = Signal(dict)
    category_requested = Signal(dict)
    tags_requested = Signal(dict)

    def __init__(self, data: dict):
        super().__init__()
        self.setObjectName("card")
        self.data = data

        root = QVBoxLayout(self)

        title = QLabel(f"{data.get('file_name', '')} ({data.get('extension', '')})")
        title.setStyleSheet("font-weight: 600; font-size: 11pt;")

        desc = QLabel(data.get("description", ""))
        desc.setWordWrap(True)

        category = QLabel(f"Категорія: {data.get('category_name') or 'Без категорії'}")
        meta = QLabel(
            f"Розмір: {_fmt_size(data.get('size', 0))} | Зміна: {self._fmt_date(data.get('modified_at'))}"
        )
        path_label = QLabel(data.get("path", ""))
        path_label.setStyleSheet("color: #94A3B8;")

        buttons = QWidget()
        btn_layout = QHBoxLayout(buttons)
        btn_layout.setContentsMargins(0, 0, 0, 0)

        btn_open = QPushButton("Відкрити")
        btn_show = QPushButton("У Провіднику")
        btn_copy = QPushButton("Копіювати шлях")
        btn_fav = QPushButton("В обране")
        btn_info = QPushButton("Інфо")
        btn_cat = QPushButton("Категорія")
        btn_tags = QPushButton("Теги")

        btn_open.clicked.connect(lambda: self.open_requested.emit(self.data))
        btn_show.clicked.connect(lambda: self.reveal_requested.emit(self.data))
        btn_copy.clicked.connect(lambda: self.copy_requested.emit(self.data))
        btn_fav.clicked.connect(lambda: self.favorite_requested.emit(self.data))
        btn_info.clicked.connect(lambda: self.info_requested.emit(self.data))
        btn_cat.clicked.connect(lambda: self.category_requested.emit(self.data))
        btn_tags.clicked.connect(lambda: self.tags_requested.emit(self.data))

        for btn in [btn_open, btn_show, btn_copy, btn_fav, btn_info, btn_cat, btn_tags]:
            btn_layout.addWidget(btn)

        root.addWidget(title)
        root.addWidget(desc)
        root.addWidget(category)
        root.addWidget(meta)
        root.addWidget(path_label)
        root.addWidget(buttons)

    @staticmethod
    def _fmt_date(iso: str | None) -> str:
        if not iso:
            return "-"
        try:
            return datetime.fromisoformat(iso).strftime("%Y-%m-%d %H:%M")
        except Exception:
            return iso

    def mousePressEvent(self, event) -> None:
        self.preview_requested.emit(self.data)
        super().mousePressEvent(event)
