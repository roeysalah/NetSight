"""Alerts panel widget for dashboard UI."""

from __future__ import annotations

from PySide6.QtWidgets import QListWidget, QListWidgetItem, QVBoxLayout, QWidget


class AlertsPanel(QWidget):
    """Displays recent alert items (mock data for MVP skeleton)."""

    def __init__(self) -> None:
        super().__init__()
        self.alerts_list = QListWidget(self)
        self._load_mock_alerts()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.alerts_list)

    def _load_mock_alerts(self) -> None:
        alerts = (
            "[INFO] Dashboard initialized",
            "[WARN] High outbound traffic spike detected",
            "[INFO] Export module ready",
            "[WARN] 2 suspicious connections flagged",
        )
        for alert_text in alerts:
            self.alerts_list.addItem(QListWidgetItem(alert_text))

    # TODO: Replace with real alert stream from monitoring backend.
