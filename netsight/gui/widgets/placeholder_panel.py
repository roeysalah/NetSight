"""Reusable placeholder panel for chart-like sections."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout


class PlaceholderPanel(QFrame):
    """Visual placeholder for future dashboard charts."""

    def __init__(self, title: str, description: str) -> None:
        super().__init__()
        self.setObjectName("placeholderPanel")

        title_label = QLabel(title, self)
        title_label.setObjectName("placeholderTitle")

        description_label = QLabel(description, self)
        description_label.setWordWrap(True)
        description_label.setObjectName("placeholderDescription")
        description_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)
        layout.addWidget(title_label)
        layout.addStretch(1)
        layout.addWidget(description_label)
        layout.addStretch(1)

        self.setStyleSheet(
            """
            QFrame#placeholderPanel {
                background-color: #111827;
                border: 1px solid #374151;
                border-radius: 8px;
            }
            QLabel#placeholderTitle {
                color: #e5e7eb;
                font-size: 13px;
                font-weight: 600;
            }
            QLabel#placeholderDescription {
                color: #9ca3af;
                font-size: 12px;
            }
            """
        )
