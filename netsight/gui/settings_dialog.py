"""Settings dialog for runtime dashboard configuration."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QSpinBox,
    QVBoxLayout,
)

from netsight.config.settings import Settings


class SettingsDialog(QDialog):
    """Modal dialog for editing NetSight runtime settings."""

    def __init__(self, current_settings: Settings, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("NetSight Settings")
        self.setModal(True)
        self._build_ui(current_settings)

    def _build_ui(self, current_settings: Settings) -> None:
        self.summary_refresh_spin = QSpinBox(self)
        self.summary_refresh_spin.setRange(1, 60)
        self.summary_refresh_spin.setValue(current_settings.summary_refresh_interval_s)

        self.connections_refresh_spin = QSpinBox(self)
        self.connections_refresh_spin.setRange(1, 120)
        self.connections_refresh_spin.setValue(current_settings.connections_refresh_interval_s)

        self.chart_refresh_spin = QSpinBox(self)
        self.chart_refresh_spin.setRange(1, 60)
        self.chart_refresh_spin.setValue(current_settings.chart_update_interval_s)

        self.enable_live_chart_check = QCheckBox("Enable live chart updates", self)
        self.enable_live_chart_check.setChecked(current_settings.enable_live_chart)

        form = QFormLayout()
        form.addRow("Summary refresh interval (seconds):", self.summary_refresh_spin)
        form.addRow("Connections refresh interval (seconds):", self.connections_refresh_spin)
        form.addRow("Chart update interval (seconds):", self.chart_refresh_spin)
        form.addRow("", self.enable_live_chart_check)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            self,
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def build_settings(self, current_settings: Settings) -> Settings:
        """Return validated settings from current dialog values."""
        return Settings(
            summary_refresh_interval_s=max(self.summary_refresh_spin.value(), 1),
            connections_refresh_interval_s=max(self.connections_refresh_spin.value(), 1),
            chart_update_interval_s=max(self.chart_refresh_spin.value(), 1),
            enable_live_chart=self.enable_live_chart_check.isChecked(),
            export_directory=current_settings.export_directory,
        )
