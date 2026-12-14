from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QTextEdit, QVBoxLayout, QWidget


class ChatPage(QWidget):
    ask_requested = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)

        title = QLabel("Локальний AI-чат")
        title.setStyleSheet("font-size: 15pt; font-weight: 700;")

        subtitle = QLabel("Запитуйте про знайдені документи. Дані обробляються локально.")
        subtitle.setStyleSheet("color: #94A3B8;")

        self.input = QTextEdit()
        self.input.setPlaceholderText("Наприклад: Покажи документи по фінансах за 2026 рік")
        self.input.setFixedHeight(110)

        self.ask_btn = QPushButton("Запитати")
        self.ask_btn.setObjectName("accent")
        self.ask_btn.clicked.connect(self._ask)

        self.output = QTextEdit()
        self.output.setReadOnly(True)
        self.output.setPlaceholderText("Відповідь з’явиться тут")

        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(self.ask_btn)

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addWidget(self.input)
        layout.addLayout(row)
        layout.addWidget(self.output)

    def _ask(self) -> None:
        self.ask_requested.emit(self.input.toPlainText().strip())

    def set_answer(self, text: str) -> None:
        self.output.setPlainText(text)
