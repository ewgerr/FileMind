from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QCheckBox, QComboBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget


class SettingsPage(QWidget):
    clear_index_requested = Signal()
    theme_changed = Signal(str)
    fulltext_changed = Signal(bool)

    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)

        title = QLabel("Налаштування")
        title.setStyleSheet("font-size: 15pt; font-weight: 700;")

        self.theme_combo = QComboBox()
        self.theme_combo.addItem("Темна", "dark")
        self.theme_combo.addItem("Світла", "light")

        theme_wrap = QHBoxLayout()
        theme_wrap.addWidget(QLabel("Тема:"))
        theme_wrap.addWidget(self.theme_combo)

        self.fulltext_checkbox = QCheckBox("Увімкнути індексацію повного тексту")
        self.fulltext_checkbox.setChecked(True)

        self.clear_button = QPushButton("Очистити локальний індекс")
        self.clear_button.setObjectName("accent")

        self.theme_combo.currentIndexChanged.connect(self._emit_theme)
        self.fulltext_checkbox.toggled.connect(self.fulltext_changed.emit)
        self.clear_button.clicked.connect(self.clear_index_requested.emit)

        layout.addWidget(title)
        layout.addLayout(theme_wrap)
        layout.addWidget(self.fulltext_checkbox)
        layout.addWidget(self.clear_button)
        layout.addStretch(1)

    def _emit_theme(self) -> None:
        self.theme_changed.emit(self.theme_combo.currentData())

    def set_theme(self, theme: str) -> None:
        idx = self.theme_combo.findData(theme)
        if idx >= 0:
            self.theme_combo.setCurrentIndex(idx)

    def set_fulltext(self, enabled: bool) -> None:
        self.fulltext_checkbox.setChecked(enabled)
