from __future__ import annotations

from PySide6.QtWidgets import QLabel, QTextEdit, QVBoxLayout, QWidget


class PreviewPanel(QWidget):
    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)

        self.title = QLabel("Попередній перегляд")
        self.text = QTextEdit()
        self.text.setReadOnly(True)

        layout.addWidget(self.title)
        layout.addWidget(self.text)

    def set_document(self, data: dict) -> None:
        self.title.setText(data.get("file_name", "Попередній перегляд"))
        content = data.get("content_text", "")
        if not content:
            content = "Текст недоступний для перегляду."
        self.text.setPlainText(content[:10000])
