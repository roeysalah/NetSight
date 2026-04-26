"""Live traffic chart widget for upload/download rate visualization."""

from __future__ import annotations

from collections import deque

from PySide6.QtCharts import QChart, QChartView, QLineSeries, QValueAxis
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QPainter, QPen
from PySide6.QtWidgets import QVBoxLayout, QWidget


class TrafficChartWidget(QWidget):
    """Renders upload/download rates with a rolling 30-sample history."""

    MAX_SAMPLES = 30
    MIN_VISIBLE_Y_MAX = 1.0
    CHANGE_EPSILON_BPS = 1024.0

    def __init__(self) -> None:
        super().__init__()
        self._upload_history: deque[float] = deque(maxlen=self.MAX_SAMPLES)
        self._download_history: deque[float] = deque(maxlen=self.MAX_SAMPLES)
        self._axis_y_max = self.MIN_VISIBLE_Y_MAX
        self._last_plotted_upload = 0.0
        self._last_plotted_download = 0.0
        self._has_plotted_sample = False

        self._upload_series = QLineSeries()
        self._upload_series.setName("Upload Rate")
        self._upload_series.setPen(QPen(Qt.GlobalColor.cyan, 2))
        self._upload_series.setUseOpenGL(True)

        self._download_series = QLineSeries()
        self._download_series.setName("Download Rate")
        self._download_series.setPen(QPen(Qt.GlobalColor.green, 2))
        self._download_series.setUseOpenGL(True)

        self._chart = QChart()
        self._chart.setTitle("Live Traffic (Last 30 samples)")
        self._chart.legend().setVisible(True)
        self._chart.addSeries(self._upload_series)
        self._chart.addSeries(self._download_series)

        self._axis_x = QValueAxis()
        self._axis_x.setLabelFormat("%d")
        self._axis_x.setTitleText("Sample")
        self._axis_x.setRange(0, self.MAX_SAMPLES - 1)

        self._axis_y = QValueAxis()
        self._axis_y.setLabelFormat("%.0f")
        self._axis_y.setTitleText("Bytes / second")
        self._axis_y.setRange(0.0, self._axis_y_max)

        self._chart.addAxis(self._axis_x, Qt.AlignmentFlag.AlignBottom)
        self._chart.addAxis(self._axis_y, Qt.AlignmentFlag.AlignLeft)
        self._upload_series.attachAxis(self._axis_x)
        self._upload_series.attachAxis(self._axis_y)
        self._download_series.attachAxis(self._axis_x)
        self._download_series.attachAxis(self._axis_y)

        chart_view = QChartView(self._chart, self)
        chart_view.setRenderHint(QPainter.RenderHint.Antialiasing, False)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(chart_view)

    def set_paused(self, is_paused: bool) -> None:
        """Show paused state while keeping the chart widget visible."""
        if is_paused:
            self._chart.setTitle("Live Traffic (Paused for stability mode)")
        else:
            self._chart.setTitle("Live Traffic (Last 60s)")

    def add_sample(self, upload_rate_bps: float, download_rate_bps: float) -> None:
        """Append one sample and redraw the chart with autoscaled Y-axis."""
        upload = max(upload_rate_bps, 0.0)
        download = max(download_rate_bps, 0.0)
        if self._should_skip_sample(upload, download):
            return

        self._upload_history.append(upload)
        self._download_history.append(download)
        self._last_plotted_upload = upload
        self._last_plotted_download = download
        self._has_plotted_sample = True
        self._refresh_series()

    def _refresh_series(self) -> None:
        upload_points = [QPointF(float(index), value) for index, value in enumerate(self._upload_history)]
        download_points = [QPointF(float(index), value) for index, value in enumerate(self._download_history)]
        self._upload_series.replace(upload_points)
        self._download_series.replace(download_points)

        peak = max(
            max(self._upload_history, default=0.0),
            max(self._download_history, default=0.0),
            self.MIN_VISIBLE_Y_MAX,
        )
        # Grow axis only when values exceed current visible range.
        if peak > self._axis_y_max:
            self._axis_y_max = max(peak * 1.2, self.MIN_VISIBLE_Y_MAX)
            self._axis_y.setRange(0.0, self._axis_y_max)

    def _should_skip_sample(self, upload: float, download: float) -> bool:
        """Skip near-identical points to reduce unnecessary chart work."""
        if not self._has_plotted_sample:
            return False
        upload_delta = abs(upload - self._last_plotted_upload)
        download_delta = abs(download - self._last_plotted_download)
        return (
            upload_delta < self.CHANGE_EPSILON_BPS
            and download_delta < self.CHANGE_EPSILON_BPS
        )
