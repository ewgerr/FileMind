from __future__ import annotations

from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPushButton, QProgressBar, QVBoxLayout


class ScanDialog(QDialog):
    pause_clicked = Signal()
    resume_clicked = Signal()
    stop_clicked = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Сканування")
        self.resize(640, 220)

        layout = QVBoxLayout(self)

        self.status_label = QLabel("Підготовка...")
        self.current_dir_label = QLabel("Поточна директорія: -")
        self.found_label = QLabel("Знайдено документів: 0")
        self.time_label = QLabel("Час: 0.0 с")

        self.progress = QProgressBar()
        self.progress.setRange(0, 0)  # невизначений прогрес

        btns = QHBoxLayout()
        self.pause_btn = QPushButton("Пауза")
        self.resume_btn = QPushButton("Продовжити")
        self.stop_btn = QPushButton("Зупинити")
        self.close_btn = QPushButton("Закрити")
        self.resume_btn.setEnabled(False)
        self.close_btn.setEnabled(False)

        self.pause_btn.clicked.connect(self._pause)
        self.resume_btn.clicked.connect(self._resume)
        self.stop_btn.clicked.connect(self.stop_clicked.emit)
        self.close_btn.clicked.connect(self.accept)

        btns.addWidget(self.pause_btn)
        btns.addWidget(self.resume_btn)
        btns.addWidget(self.stop_btn)
        btns.addWidget(self.close_btn)

        layout.addWidget(self.status_label)
        layout.addWidget(self.current_dir_label)
        layout.addWidget(self.found_label)
        layout.addWidget(self.time_label)
        layout.addWidget(self.progress)
        layout.addLayout(btns)

    def _pause(self) -> None:
        self.pause_btn.setEnabled(False)
        self.resume_btn.setEnabled(True)
        self.pause_clicked.emit()

    def _resume(self) -> None:
        self.pause_btn.setEnabled(True)
        self.resume_btn.setEnabled(False)
        self.resume_clicked.emit()

    def update_progress(self, current_dir: str, found: int, elapsed: float) -> None:
        self.current_dir_label.setText(f"Поточна директорія: {current_dir}")
        self.found_label.setText(f"Знайдено документів: {found}")
        self.time_label.setText(f"Час: {elapsed:.1f} с")

    def update_status(self, text: str) -> None:
        self.status_label.setText(text)

    def finish_and_close(self, summary: str) -> None:
        self.update_status(summary)
        self.progress.setRange(0, 1)
        self.progress.setValue(1)
        self.pause_btn.setEnabled(False)
        self.resume_btn.setEnabled(False)
        self.stop_btn.setEnabled(False)
        self.close_btn.setEnabled(True)
        QTimer.singleShot(900, self.accept)
