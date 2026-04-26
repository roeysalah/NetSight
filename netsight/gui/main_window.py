"""Main application window for NetSight."""

from __future__ import annotations

import logging
from pathlib import Path

from PySide6.QtCore import QObject, QThread, QTimer, Signal, Slot
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QFileDialog,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QMainWindow,
    QMessageBox,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from netsight.app.app_controller import AppController
from netsight.config.settings import Settings, load_settings, save_settings
from netsight.export.csv_exporter import export_to_csv
from netsight.export.json_exporter import export_to_json
from netsight.gui.widgets.connection_table import ConnectionTable
from netsight.gui.widgets.alerts_panel import AlertsPanel
from netsight.gui.widgets.protocol_distribution import ProtocolDistributionWidget
from netsight.gui.settings_dialog import SettingsDialog
from netsight.gui.widgets.stat_card import StatCard
from netsight.gui.widgets.traffic_chart import TrafficChartWidget

logger = logging.getLogger(__name__)


class _MonitoringWorker(QObject):
    """Dedicated worker that polls monitoring data in a QThread."""

    data_ready = Signal(dict)
    failed = Signal(str)
    stopped = Signal()

    def __init__(self, controller: AppController) -> None:
        super().__init__()
        self._controller = controller
        self._timer: QTimer | None = None
        self._connections_refresh_counter = 0
        self._connections_refresh_interval_seconds = 5
        self._last_connection_rows: list[tuple[str, str, str, str]] = []
        self._last_active_connections = 0

    @Slot()
    def start(self) -> None:
        self._controller.start()
        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._collect)
        self._timer.start()
        self._collect()

    @Slot()
    def stop(self) -> None:
        if self._timer is not None and self._timer.isActive():
            self._timer.stop()
        self._controller.stop()
        self.stopped.emit()

    @Slot()
    def _collect(self) -> None:
        try:
            payload = self._controller.get_dashboard_data()
            self._connections_refresh_counter += 1
            should_refresh_connections = (
                not self._last_connection_rows
                or self._connections_refresh_counter >= self._connections_refresh_interval_seconds
            )
            if should_refresh_connections:
                connection_payload = self._controller.get_connections_data()
                next_rows = connection_payload["connection_rows"]
                rows_changed = next_rows != self._last_connection_rows
                self._last_connection_rows = next_rows
                self._last_active_connections = connection_payload["active_connections"]
                self._connections_refresh_counter = 0
                payload["connection_rows_changed"] = rows_changed
            else:
                payload["connection_rows_changed"] = False

            payload["connection_rows"] = self._last_connection_rows
            payload["active_connections"] = self._last_active_connections
            self.data_ready.emit(payload)
        except Exception as exc:  # noqa: BLE001
            self.failed.emit(str(exc))

    @Slot(int, int)
    def update_intervals(self, summary_interval_s: int, connections_interval_s: int) -> None:
        """Apply runtime polling intervals from settings dialog."""
        self._connections_refresh_interval_seconds = max(connections_interval_s, 1)
        self._connections_refresh_counter = 0
        if self._timer is not None:
            self._timer.setInterval(max(summary_interval_s, 1) * 1000)


class MainWindow(QMainWindow):
    """Top-level dashboard window."""

    stop_worker = Signal()
    update_worker_intervals = Signal(int, int)

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("NetSight - Network Monitoring Dashboard")
        self.resize(1200, 760)

        self.controller = AppController()
        self.settings = load_settings()
        self._enable_live_chart = self.settings.enable_live_chart
        self._monitor_thread = QThread(self)
        self._monitor_worker = _MonitoringWorker(self.controller)
        self._monitor_worker.moveToThread(self._monitor_thread)
        self._monitor_thread.started.connect(self._monitor_worker.start)
        self._monitor_worker.data_ready.connect(self._apply_dashboard_data)
        self._monitor_worker.failed.connect(self._handle_refresh_failure)
        self._monitor_worker.stopped.connect(self._monitor_thread.quit)
        self.stop_worker.connect(self._monitor_worker.stop)
        self.update_worker_intervals.connect(self._monitor_worker.update_intervals)
        self._pending_connection_rows: list[tuple[str, str, str, str]] | None = None
        self._last_connection_rows: list[tuple[str, str, str, str]] = []
        self._last_dashboard_payload: dict = {}
        self._latest_chart_sample: tuple[float, float] | None = None
        self._table_update_timer = QTimer(self)
        self._table_update_timer.setSingleShot(True)
        self._table_update_timer.setInterval(150)
        self._table_update_timer.timeout.connect(self._apply_pending_table_update)
        self._chart_update_timer = QTimer(self)
        self._chart_update_timer.setInterval(self.settings.chart_update_interval_s * 1000)
        self._chart_update_timer.timeout.connect(self._apply_pending_chart_sample)

        self._create_menu_bar()
        self._build_ui()
        if self._enable_live_chart:
            self._chart_update_timer.start()
        self._monitor_thread.start()
        self.update_worker_intervals.emit(
            self.settings.summary_refresh_interval_s,
            self.settings.connections_refresh_interval_s,
        )

    def _create_menu_bar(self) -> None:
        menu_bar = self.menuBar()

        file_menu = menu_bar.addMenu("File")
        export_menu = menu_bar.addMenu("Export")
        settings_menu = menu_bar.addMenu("Settings")
        help_menu = menu_bar.addMenu("Help")

        file_menu.addAction(QAction("New Session", self))
        exit_action = QAction("Exit", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        export_csv_action = QAction("Export to CSV", self)
        export_csv_action.triggered.connect(self._export_csv)
        export_menu.addAction(export_csv_action)

        export_json_action = QAction("Export to JSON", self)
        export_json_action.triggered.connect(self._export_json)
        export_menu.addAction(export_json_action)
        open_settings_action = QAction("Open Settings Dialog", self)
        open_settings_action.triggered.connect(self._open_settings_dialog)
        settings_menu.addAction(open_settings_action)
        help_menu.addAction(QAction("About NetSight", self))

    def _build_ui(self) -> None:
        central = QWidget(self)
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(16, 16, 16, 16)
        root_layout.setSpacing(12)

        root_layout.addLayout(self._build_summary_cards_row())
        root_layout.addLayout(self._build_central_layout())

        self.setCentralWidget(central)

    def _build_summary_cards_row(self) -> QHBoxLayout:
        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(10)

        self.total_sent_card = StatCard("Upload Rate", "0 B/s")
        self.total_received_card = StatCard("Download Rate", "0 B/s")
        self.active_connections_card = StatCard("Active Connections", "0")
        self.packets_captured_card = StatCard("Packets Captured", "0")

        for card in (
            self.total_sent_card,
            self.total_received_card,
            self.active_connections_card,
            self.packets_captured_card,
        ):
            card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            cards_layout.addWidget(card)
        return cards_layout

    def _build_central_layout(self) -> QGridLayout:
        central_grid = QGridLayout()
        central_grid.setSpacing(12)

        self.connection_table = ConnectionTable()
        connections_panel = self._create_panel("Active Connections", self.connection_table)
        self.traffic_chart = TrafficChartWidget()
        self.traffic_chart.set_paused(not self._enable_live_chart)
        traffic_panel = self._create_panel(
            "Traffic Chart",
            self.traffic_chart,
        )
        self.protocol_distribution = ProtocolDistributionWidget()
        protocol_panel = self._create_panel(
            "Protocol Distribution",
            self.protocol_distribution,
        )
        alerts_panel = self._create_panel("Alerts", AlertsPanel())

        central_grid.addWidget(connections_panel, 0, 0, 2, 2)
        central_grid.addWidget(traffic_panel, 0, 2)
        central_grid.addWidget(protocol_panel, 1, 2)
        central_grid.addWidget(alerts_panel, 0, 3, 2, 1)

        central_grid.setColumnStretch(0, 3)
        central_grid.setColumnStretch(1, 3)
        central_grid.setColumnStretch(2, 3)
        central_grid.setColumnStretch(3, 2)
        central_grid.setRowStretch(0, 1)
        central_grid.setRowStretch(1, 1)
        return central_grid

    def _create_panel(self, title: str, widget: QWidget) -> QGroupBox:
        group_box = QGroupBox(title, self)
        layout = QVBoxLayout(group_box)
        layout.setContentsMargins(10, 14, 10, 10)
        layout.addWidget(widget)
        return group_box

    def _apply_dashboard_data(self, payload: dict) -> None:
        self._last_dashboard_payload = payload
        self.total_sent_card.set_value(payload["upload_rate_label"])
        self.total_received_card.set_value(payload["download_rate_label"])
        self.active_connections_card.set_value(str(payload["active_connections"]))
        self.packets_captured_card.set_value(str(payload["packets_captured"]))
        self.protocol_distribution.set_distribution(
            payload["protocol_distribution"],
            payload.get("protocol_warning"),
            payload.get("top_protocol_label"),
        )
        if self._enable_live_chart:
            self._latest_chart_sample = (payload["upload_rate_bps"], payload["download_rate_bps"])
        if payload.get("connection_rows_changed", False):
            self._pending_connection_rows = payload["connection_rows"]
            if not self._table_update_timer.isActive():
                self._table_update_timer.start()

    def _apply_pending_table_update(self) -> None:
        if self._pending_connection_rows is None:
            return
        self.connection_table.set_connections(self._pending_connection_rows)
        self._last_connection_rows = list(self._pending_connection_rows)
        self._pending_connection_rows = None

    def _apply_pending_chart_sample(self) -> None:
        if not self._enable_live_chart or self._latest_chart_sample is None:
            return
        upload_rate_bps, download_rate_bps = self._latest_chart_sample
        self.traffic_chart.add_sample(upload_rate_bps, download_rate_bps)

    def _handle_refresh_failure(self, error_message: str) -> None:
        logger.error("Dashboard refresh failed: %s", error_message)

    def _open_settings_dialog(self) -> None:
        dialog = SettingsDialog(self.settings, self)
        if dialog.exec() != dialog.DialogCode.Accepted:
            return

        new_settings = dialog.build_settings(self.settings)
        self.settings = new_settings
        save_settings(self.settings)
        self._apply_runtime_settings()
        QMessageBox.information(self, "Settings", "Settings saved and applied.")

    def _apply_runtime_settings(self) -> None:
        self._enable_live_chart = self.settings.enable_live_chart
        self.traffic_chart.set_paused(not self._enable_live_chart)

        self.update_worker_intervals.emit(
            self.settings.summary_refresh_interval_s,
            self.settings.connections_refresh_interval_s,
        )

        self._chart_update_timer.stop()
        self._chart_update_timer.setInterval(self.settings.chart_update_interval_s * 1000)
        if self._enable_live_chart:
            self._chart_update_timer.start()

    def _export_csv(self) -> None:
        if not self._last_dashboard_payload:
            QMessageBox.warning(self, "Export CSV", "No dashboard data available to export yet.")
            return
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Dashboard to CSV",
            "netsight_export.csv",
            "CSV Files (*.csv)",
        )
        if not file_path:
            return
        try:
            rows = self.controller.build_export_rows(self._last_dashboard_payload, self._last_connection_rows)
            export_to_csv(rows, Path(file_path))
            QMessageBox.information(self, "Export CSV", "Dashboard data exported successfully.")
        except Exception as exc:  # noqa: BLE001
            logger.exception("CSV export failed: %s", exc)
            QMessageBox.critical(self, "Export CSV", f"Failed to export CSV:\n{exc}")

    def _export_json(self) -> None:
        if not self._last_dashboard_payload:
            QMessageBox.warning(self, "Export JSON", "No dashboard data available to export yet.")
            return
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Dashboard to JSON",
            "netsight_export.json",
            "JSON Files (*.json)",
        )
        if not file_path:
            return
        try:
            payload = self.controller.build_export_payload(
                self._last_dashboard_payload,
                self._last_connection_rows,
            )
            export_to_json([payload], Path(file_path))
            QMessageBox.information(self, "Export JSON", "Dashboard data exported successfully.")
        except Exception as exc:  # noqa: BLE001
            logger.exception("JSON export failed: %s", exc)
            QMessageBox.critical(self, "Export JSON", f"Failed to export JSON:\n{exc}")

    def closeEvent(self, event) -> None:  # type: ignore[override]
        self.stop_worker.emit()
        self._chart_update_timer.stop()
        self._monitor_thread.quit()
        self._monitor_thread.wait(2000)
        super().closeEvent(event)
