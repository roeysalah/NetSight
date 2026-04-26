"""Reusable stat card widget."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout


class StatCard(QFrame):
    """Simple title/value card used in the dashboard."""

    def __init__(self, title: str, value: str) -> None:
        super().__init__()
        self.setObjectName("statCard")

        self.title_label = QLabel(title, self)
        self.title_label.setObjectName("statCardTitle")
        self.value_label = QLabel(value, self)
        self.value_label.setObjectName("statCardValue")
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(6)
        layout.addWidget(self.title_label)
        layout.addWidget(self.value_label)

        self.setStyleSheet(
            """
            QFrame#statCard {
                background-color: #1f2937;
                border: 1px solid #374151;
                border-radius: 8px;
            }
            QLabel#statCardTitle {
                color: #9ca3af;
                font-size: 11px;
                font-weight: 600;
                text-transform: uppercase;
            }
            QLabel#statCardValue {
                color: #f9fafb;
                font-size: 18px;
                font-weight: 700;
            }
            """
        )

    def set_value(self, value: str) -> None:
        """Update the displayed stat value."""
        self.value_label.setText(value)
