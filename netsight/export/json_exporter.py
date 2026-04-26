"""JSON export utility placeholders."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable, Mapping


def export_to_json(rows: Iterable[Mapping[str, object]], output_path: Path) -> None:
    """Export iterable row mappings to a JSON file."""
    rows_list = list(rows)
    with output_path.open("w", encoding="utf-8") as file_obj:
        json.dump(rows_list, file_obj, indent=2, default=str)

    # TODO: Add schema/version metadata for future compatibility.
