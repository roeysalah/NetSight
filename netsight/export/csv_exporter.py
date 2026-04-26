"""CSV export utility placeholders."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterable, Mapping


def export_to_csv(rows: Iterable[Mapping[str, object]], output_path: Path) -> None:
    """Export iterable row mappings to a CSV file."""
    rows_list = list(rows)
    if not rows_list:
        # TODO: Decide how to handle empty exports in the UI.
        return

    fieldnames = list(rows_list[0].keys())
    with output_path.open("w", newline="", encoding="utf-8") as file_obj:
        writer = csv.DictWriter(file_obj, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows_list)
