"""Connection table widget placeholder."""

from __future__ import annotations

from typing import Sequence

from PySide6.QtWidgets import QHeaderView, QTableWidget, QTableWidgetItem


class ConnectionTable(QTableWidget):
    """Table for displaying active network connections."""

    def __init__(self) -> None:
        super().__init__(0, 4)
        self.setHorizontalHeaderLabels(["Process", "Local Address", "Remote Address", "Status"])
        self.setAlternatingRowColors(True)
        self.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.verticalHeader().setVisible(False)
        self.horizontalHeader().setStretchLastSection(True)
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.setRowCount(0)

    def set_connections(self, rows: Sequence[tuple[str, str, str, str]]) -> None:
        """Populate table with current active connection rows."""
        sorting_enabled = self.isSortingEnabled()
        previous_signal_state = self.blockSignals(True)
        self.setUpdatesEnabled(False)
        self.setSortingEnabled(False)
        try:
            self.setRowCount(len(rows))
            for row_index, row_data in enumerate(rows):
                for col_index, cell in enumerate(row_data):
                    self.setItem(row_index, col_index, QTableWidgetItem(cell))
        finally:
            self.setSortingEnabled(sorting_enabled)
            self.setUpdatesEnabled(True)
            self.blockSignals(previous_signal_state)

    # TODO: Add sorting/filtering controls for larger connection sets.
