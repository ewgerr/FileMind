from __future__ import annotations

from PySide6.QtCharts import QBarCategoryAxis, QBarSeries, QBarSet, QChart, QChartView, QValueAxis
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget


class TimelinePage(QWidget):
    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)

        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["Період", "Кількість документів"])

        self.chart = QChart()
        self.chart.setTitle("Часова шкала документів")
        self.chart_view = QChartView(self.chart)

        layout.addWidget(self.chart_view)
        layout.addWidget(self.table)

    def update_timeline(self, rows: list[tuple[str, int]]) -> None:
        self.table.setRowCount(len(rows))
        for i, (period, cnt) in enumerate(rows):
            self.table.setItem(i, 0, QTableWidgetItem(period))
            self.table.setItem(i, 1, QTableWidgetItem(str(cnt)))

        self.chart.removeAllSeries()
        axis_x = QBarCategoryAxis()
        axis_y = QValueAxis()
        axis_y.setMin(0)

        series = QBarSeries()
        bar_set = QBarSet("Документи")

        categories: list[str] = []
        for period, cnt in rows[:24]:
            categories.append(period)
            bar_set.append(cnt)

        series.append(bar_set)
        self.chart.addSeries(series)
        axis_x.append(categories)
        self.chart.addAxis(axis_x, Qt.AlignmentFlag.AlignBottom)
        self.chart.addAxis(axis_y, Qt.AlignmentFlag.AlignLeft)
        series.attachAxis(axis_x)
        series.attachAxis(axis_y)
