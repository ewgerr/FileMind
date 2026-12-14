from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class SettingsPage(QWidget):
    clear_index_requested = Signal()
    theme_changed = Signal(str)
    fulltext_changed = Signal(bool)
    tesseract_path_changed = Signal(str)
    tesseract_check_requested = Signal()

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

        t_row = QHBoxLayout()
        self.tesseract_input = QLineEdit()
        self.tesseract_input.setPlaceholderText("Шлях до tesseract.exe (необов'язково)")
        self.tesseract_browse_btn = QPushButton("Огляд")
        self.tesseract_test_btn = QPushButton("Перевірити OCR")
        self.tesseract_status = QLabel("OCR: не перевірено")
        self.tesseract_status.setStyleSheet("color: #94A3B8;")

        self.tesseract_browse_btn.clicked.connect(self._browse_tesseract)
        self.tesseract_test_btn.clicked.connect(self.tesseract_check_requested.emit)
        self.tesseract_input.editingFinished.connect(self._emit_tesseract_path)

        t_row.addWidget(self.tesseract_input)
        t_row.addWidget(self.tesseract_browse_btn)
        t_row.addWidget(self.tesseract_test_btn)

        self.clear_button = QPushButton("Очистити локальний індекс")
        self.clear_button.setObjectName("accent")

        self.theme_combo.currentIndexChanged.connect(self._emit_theme)
        self.fulltext_checkbox.toggled.connect(self.fulltext_changed.emit)
        self.clear_button.clicked.connect(self.clear_index_requested.emit)

        layout.addWidget(title)
        layout.addLayout(theme_wrap)
        layout.addWidget(self.fulltext_checkbox)
        layout.addLayout(t_row)
        layout.addWidget(self.tesseract_status)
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

    def set_tesseract_path(self, path: str) -> None:
        self.tesseract_input.setText(path)

    def set_tesseract_status(self, text: str, ok: bool | None = None) -> None:
        color = "#94A3B8"
        if ok is True:
            color = "#10B981"
        elif ok is False:
            color = "#EF4444"
        self.tesseract_status.setStyleSheet(f"color: {color};")
        self.tesseract_status.setText(text)

    def _emit_tesseract_path(self) -> None:
        self.tesseract_path_changed.emit(self.tesseract_input.text().strip())

    def _browse_tesseract(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Оберіть tesseract.exe",
            "",
            "Tesseract (tesseract.exe)",
        )
        if path:
            self.tesseract_input.setText(path)
            self._emit_tesseract_path()
