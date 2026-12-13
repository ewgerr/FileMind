from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QAbstractItemView, QHeaderView, QMenu, QTableWidget, QTableWidgetItem


class DocumentTable(QTableWidget):
    open_requested = Signal(dict)
    preview_requested = Signal(dict)
    reveal_requested = Signal(dict)
    copy_requested = Signal(dict)
    favorite_requested = Signal(dict)
    info_requested = Signal(dict)
    category_requested = Signal(dict)
    tags_requested = Signal(dict)

    HEADERS = [
        "Назва",
        "Тип",
        "Опис",
        "Категорія",
        "Розмір",
        "Створено",
        "Змінено",
        "Шлях",
    ]

    def __init__(self) -> None:
        super().__init__(0, len(self.HEADERS))
        self.setHorizontalHeaderLabels(self.HEADERS)
        self.verticalHeader().setVisible(False)
        self.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.setAlternatingRowColors(True)
        self.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self._show_context_menu)
        self.cellClicked.connect(self._single_clicked)
        self.cellDoubleClicked.connect(self._double_clicked)
        self._rows_data: list[dict] = []

    def set_documents(self, docs: list[dict]) -> None:
        self._rows_data = docs
        self.setRowCount(len(docs))
        for r, d in enumerate(docs):
            self.setItem(r, 0, QTableWidgetItem(d.get("file_name", "")))
            self.setItem(r, 1, QTableWidgetItem(d.get("extension", "")))
            self.setItem(r, 2, QTableWidgetItem(d.get("description", "")))
            self.setItem(r, 3, QTableWidgetItem(d.get("category_name") or "Без категорії"))
            self.setItem(r, 4, QTableWidgetItem(str(d.get("size", 0))))
            self.setItem(r, 5, QTableWidgetItem(self._fmt_date(d.get("created_at"))))
            self.setItem(r, 6, QTableWidgetItem(self._fmt_date(d.get("modified_at"))))
            self.setItem(r, 7, QTableWidgetItem(d.get("path", "")))

    def _double_clicked(self, row: int, _col: int) -> None:
        if 0 <= row < len(self._rows_data):
            self.open_requested.emit(self._rows_data[row])

    def _single_clicked(self, row: int, _col: int) -> None:
        if 0 <= row < len(self._rows_data):
            self.preview_requested.emit(self._rows_data[row])

    def _show_context_menu(self, pos) -> None:
        row = self.rowAt(pos.y())
        if row < 0 or row >= len(self._rows_data):
            return
        data = self._rows_data[row]

        menu = QMenu(self)
        act_open = menu.addAction("Відкрити")
        act_show = menu.addAction("Показати у Провіднику")
        act_copy = menu.addAction("Копіювати шлях")
        act_fav = menu.addAction("Додати в обране")
        act_info = menu.addAction("Переглянути інформацію")
        act_cat = menu.addAction("Змінити категорію")
        act_tags = menu.addAction("Редагувати теги")

        chosen = menu.exec(self.viewport().mapToGlobal(pos))
        if chosen == act_open:
            self.open_requested.emit(data)
        elif chosen == act_show:
            self.reveal_requested.emit(data)
        elif chosen == act_copy:
            self.copy_requested.emit(data)
        elif chosen == act_fav:
            self.favorite_requested.emit(data)
        elif chosen == act_info:
            self.info_requested.emit(data)
        elif chosen == act_cat:
            self.category_requested.emit(data)
        elif chosen == act_tags:
            self.tags_requested.emit(data)

    @staticmethod
    def _fmt_date(iso: str | None) -> str:
        if not iso:
            return "-"
        try:
            return datetime.fromisoformat(iso).strftime("%Y-%m-%d %H:%M")
        except Exception:
            return iso
