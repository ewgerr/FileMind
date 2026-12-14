from __future__ import annotations

from datetime import datetime

from PySide6.QtWidgets import QLabel, QTextEdit, QVBoxLayout, QWidget


class PreviewPanel(QWidget):
    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)

        self.title = QLabel("Попередній перегляд")
        self.meta = QLabel("Оберіть документ у списку")
        self.meta.setStyleSheet("color: #94A3B8;")
        self.text = QTextEdit()
        self.text.setReadOnly(True)

        layout.addWidget(self.title)
        layout.addWidget(self.meta)
        layout.addWidget(self.text)

        self.clear_preview()

    def set_document(self, data: dict) -> None:
        self.title.setText(data.get("file_name", "Попередній перегляд"))
        modified = self._fmt_date(data.get("modified_at"))
        size = data.get("size", 0)
        extension = data.get("extension", "")
        self.meta.setText(f"Тип: {extension} | Розмір: {size} B | Змінено: {modified}")
        content = data.get("content_text", "")
        if not content:
            content = "Текст недоступний для перегляду."
        self.text.setPlainText(content[:10000])

    def clear_preview(self) -> None:
        self.title.setText("Попередній перегляд")
        self.meta.setText("Оберіть документ у таблиці або картках")
        self.text.setPlainText("Попередній перегляд з'явиться тут після одного кліку на документ.")

    @staticmethod
    def _fmt_date(iso: str | None) -> str:
        if not iso:
            return "-"
        try:
            return datetime.fromisoformat(iso).strftime("%Y-%m-%d %H:%M")
        except Exception:
            return iso
