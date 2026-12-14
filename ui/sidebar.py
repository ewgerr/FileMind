from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QListWidget, QListWidgetItem, QVBoxLayout, QWidget


class Sidebar(QWidget):
    page_changed = Signal(str)

    ITEMS = [
        "Головна",
        "Усі документи",
        "PDF",
        "Word",
        "Текстові документи",
        "Обране",
        "Нещодавні",
        "Дублікати",
        "Часова шкала",
        "Категорії",
        "AI-чат",
        "Налаштування",
    ]

    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        self.list_widget = QListWidget()
        self.list_widget.setSpacing(4)

        for name in self.ITEMS:
            self.list_widget.addItem(QListWidgetItem(name))

        self.list_widget.currentItemChanged.connect(self._on_item_changed)
        self.list_widget.setCurrentRow(0)
        layout.addWidget(self.list_widget)

    def _on_item_changed(self, current: QListWidgetItem | None, _previous: QListWidgetItem | None) -> None:
        if current:
            self.page_changed.emit(current.text())
