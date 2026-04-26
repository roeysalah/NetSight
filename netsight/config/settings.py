"""Application settings and defaults."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

ENABLE_LIVE_CHART = True
SETTINGS_FILE = Path(__file__).resolve().parents[2] / "netsight_settings.json"


@dataclass(slots=True)
class Settings:
    """Runtime configuration for the NetSight application."""

    summary_refresh_interval_s: int = 1
    connections_refresh_interval_s: int = 5
    chart_update_interval_s: int = 2
    enable_live_chart: bool = ENABLE_LIVE_CHART
    export_directory: Path = Path("exports")


def load_settings() -> Settings:
    """Load settings from JSON config, falling back to defaults."""
    defaults = Settings()
    if not SETTINGS_FILE.exists():
        return defaults

    try:
        raw = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
    except Exception:
        return defaults

    return Settings(
        summary_refresh_interval_s=max(int(raw.get("summary_refresh_interval_s", defaults.summary_refresh_interval_s)), 1),
        connections_refresh_interval_s=max(
            int(raw.get("connections_refresh_interval_s", defaults.connections_refresh_interval_s)),
            1,
        ),
        chart_update_interval_s=max(int(raw.get("chart_update_interval_s", defaults.chart_update_interval_s)), 1),
        enable_live_chart=bool(raw.get("enable_live_chart", defaults.enable_live_chart)),
        export_directory=Path(raw.get("export_directory", str(defaults.export_directory))),
    )


def save_settings(settings: Settings) -> None:
    """Persist settings to JSON config file."""
    payload = {
        "summary_refresh_interval_s": max(int(settings.summary_refresh_interval_s), 1),
        "connections_refresh_interval_s": max(int(settings.connections_refresh_interval_s), 1),
        "chart_update_interval_s": max(int(settings.chart_update_interval_s), 1),
        "enable_live_chart": bool(settings.enable_live_chart),
        "export_directory": str(settings.export_directory),
    }
    SETTINGS_FILE.write_text(json.dumps(payload, indent=2), encoding="utf-8")
