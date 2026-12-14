from __future__ import annotations

from PySide6.QtCharts import QChart, QChartView, QPieSeries
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QFrame, QGridLayout, QLabel, QVBoxLayout, QWidget


class DashboardPage(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.layout = QVBoxLayout(self)

        header = QLabel("Ласкаво просимо у FileMind")
        header.setStyleSheet("font-size: 20pt; font-weight: 700;")
        subtitle = QLabel("Інтелектуальний локальний каталог ваших документів")
        subtitle.setStyleSheet("color: #94A3B8; font-size: 10pt;")
        self.layout.addWidget(header)
        self.layout.addWidget(subtitle)

        self.cards_grid = QGridLayout()
        self.cards: dict[str, QLabel] = {}
        metrics = [
            ("total", "Загальна кількість"),
            ("total_size", "Загальний розмір"),
            ("pdf_count", "PDF"),
            ("word_count", "Word"),
            ("txt_count", "TXT"),
            ("duplicate_groups", "Групи дублікатів"),
        ]

        for i, (key, title) in enumerate(metrics):
            card = QFrame()
            card.setObjectName("card")
            card_layout = QVBoxLayout(card)
            title_lbl = QLabel(title)
            value_lbl = QLabel("0")
            value_lbl.setStyleSheet("font-size: 18pt; font-weight: 700;")
            card_layout.addWidget(title_lbl)
            card_layout.addWidget(value_lbl)
            self.cards_grid.addWidget(card, i // 3, i % 3)
            self.cards[key] = value_lbl

        self.layout.addLayout(self.cards_grid)

        self.chart = QChart()
        self.series = QPieSeries()
        self.chart.addSeries(self.series)
        self.chart.setTitle("Розподіл документів за категоріями")
        self.chart.setTitleFont(QFont("Segoe UI", 11, QFont.Weight.DemiBold))
        self.chart.legend().setVisible(True)
        self.chart.legend().setLabelColor("#94A3B8")
        self.chart.setAnimationOptions(QChart.AnimationOption.SeriesAnimations)

        self.chart_view = QChartView(self.chart)
        self.chart_view.setObjectName("card")
        self.layout.addWidget(self.chart_view)

    def update_stats(self, stats: dict[str, int]) -> None:
        for k, lbl in self.cards.items():
            val = stats.get(k, 0)
            if k == "total_size":
                lbl.setText(self._fmt_size(val))
            else:
                lbl.setText(str(val))

    def update_distribution(self, distribution: list[tuple[str, int]]) -> None:
        self.series.clear()
        for name, count in distribution:
            if count > 0:
                self.series.append(name, count)

    @staticmethod
    def _fmt_size(size: int) -> str:
        units = ["B", "KB", "MB", "GB", "TB"]
        v = float(size)
        i = 0
        while v >= 1024 and i < len(units) - 1:
            v /= 1024
            i += 1
        return f"{v:.1f} {units[i]}"
