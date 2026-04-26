"""Lightweight protocol distribution visualization widget."""

from __future__ import annotations

from collections.abc import Mapping

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QGridLayout, QLabel, QProgressBar, QWidget


class ProtocolDistributionWidget(QWidget):
    """Shows protocol split by traffic volume using compact bars."""

    PROTOCOL_ORDER = ("TCP", "UDP", "ICMP", "OTHER")

    def __init__(self) -> None:
        super().__init__()
        self._bars: dict[str, QProgressBar] = {}
        self._labels: dict[str, QLabel] = {}
        self._top_protocol_label = QLabel("Top Protocol: N/A (0%)", self)
        self._status_label = QLabel("", self)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QGridLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setHorizontalSpacing(10)
        layout.setVerticalSpacing(8)
        self._top_protocol_label.setTextFormat(Qt.TextFormat.RichText)
        self._top_protocol_label.setStyleSheet("color: #f9fafb; font-size: 14px; font-weight: 600;")
        layout.addWidget(self._top_protocol_label, 0, 0, 1, 3)

        for row, protocol in enumerate(self.PROTOCOL_ORDER, start=1):
            name_label = QLabel(protocol, self)
            name_label.setMinimumWidth(52)
            bar = QProgressBar(self)
            bar.setRange(0, 100)
            bar.setValue(0)
            bar.setTextVisible(False)
            bar.setFixedHeight(12)
            pct_label = QLabel("0%", self)
            pct_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            pct_label.setMinimumWidth(40)

            layout.addWidget(name_label, row, 0)
            layout.addWidget(bar, row, 1)
            layout.addWidget(pct_label, row, 2)
            self._bars[protocol] = bar
            self._labels[protocol] = pct_label

        self._status_label.setWordWrap(True)
        self._status_label.setStyleSheet("color: #f59e0b;")
        layout.addWidget(self._status_label, len(self.PROTOCOL_ORDER) + 1, 0, 1, 3)

        self.setStyleSheet(
            """
            QProgressBar {
                border: 1px solid #374151;
                border-radius: 6px;
                background-color: #111827;
            }
            QProgressBar::chunk {
                border-radius: 5px;
                background-color: #22c55e;
            }
            """
        )

    def set_distribution(
        self,
        distribution: Mapping[str, float],
        warning: str | None = None,
        top_protocol_label: str | None = None,
    ) -> None:
        """Render byte-based protocol distribution percentages."""
        raw_values = {key.upper(): max(float(value), 0.0) for key, value in distribution.items()}
        total = sum(raw_values.get(protocol, 0.0) for protocol in self.PROTOCOL_ORDER)
        if total <= 0.0:
            total = 1.0

        for protocol in self.PROTOCOL_ORDER:
            value = raw_values.get(protocol, 0.0)
            percent = int(round((value / total) * 100))
            self._bars[protocol].setValue(percent)
            self._labels[protocol].setText(f"{percent}%")

        self._top_protocol_label.setText(self._format_top_protocol_text(top_protocol_label))
        self._status_label.setText(warning or "")

    @staticmethod
    def _format_top_protocol_text(label_text: str | None) -> str:
        """Highlight protocol/value section for better readability."""
        if not label_text:
            return "<span style='color:#f9fafb;'>Top Protocol: <b>N/A (0%)</b></span>"
        prefix = "Top Protocol:"
        if not label_text.startswith(prefix):
            return f"<span style='color:#f9fafb;'>{label_text}</span>"
        value = label_text[len(prefix) :].strip()
        return (
            "<span style='color:#f9fafb;'>Top Protocol: </span>"
            f"<span style='color:#22c55e; font-weight:700;'>{value}</span>"
        )
