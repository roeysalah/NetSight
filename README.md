# NetSight - Network Monitoring Dashboard

NetSight is a Python desktop dashboard for real-time network visibility.  
It focuses on practical monitoring workflows: live traffic rates, active connections, protocol distribution, and exportable snapshots.

The project is intentionally structured to be easy to explain in interviews and easy to extend in incremental MVP iterations.

## Project Overview

NetSight provides a responsive desktop UI built with PySide6 and a modular backend that collects and aggregates network data in background workers.

Current scope is MVP-level:
- Live upload/download rates
- Active connections table
- Protocol distribution (byte-based)
- Top protocol indicator
- CSV / JSON export
- Runtime settings dialog

## Key Features

- Real-time summary cards (upload/download rates, active connections, packets captured placeholder)
- Active connections table with periodic refresh and UI throttling
- Protocol distribution panel (`TCP`, `UDP`, `ICMP`, `OTHER`) based on captured traffic volume
- Top protocol indicator (e.g., `Top Protocol: TCP (87%)`)
- Live traffic chart (lightweight update strategy)
- Export current dashboard snapshot to CSV and JSON
- Runtime configurable refresh intervals and chart toggle (persisted to JSON settings file)

## Tech Stack

- Python 3.12+
- PySide6 (Qt Widgets + Qt Charts)
- psutil (system/network counters + active connections)
- Scapy (basic packet capture aggregation)
- JSON / CSV export
- Python logging

## Architecture Overview

High-level separation of concerns:
- **UI layer** (`netsight/gui/`): windows, widgets, dialog interactions
- **Application layer** (`netsight/app/`): orchestration via `AppController`
- **Monitoring layer** (`netsight/monitoring/`): `psutil` and Scapy capture services
- **Config layer** (`netsight/config/`): load/save runtime settings
- **Export layer** (`netsight/export/`): file serialization logic

The UI does not perform heavy collection directly. Monitoring work is collected in background threads, and the UI renders ready-to-display payloads.

## Project Structure

```text
NetSight/
├─ main.py
├─ README.md
├─ requirements.txt
├─ netsight/
│  ├─ app/
│  │  └─ app_controller.py
│  ├─ config/
│  │  └─ settings.py
│  ├─ core/
│  │  └─ models.py
│  ├─ export/
│  │  ├─ csv_exporter.py
│  │  └─ json_exporter.py
│  ├─ gui/
│  │  ├─ main_window.py
│  │  ├─ settings_dialog.py
│  │  └─ widgets/
│  │     ├─ connection_table.py
│  │     ├─ protocol_distribution.py
│  │     ├─ stat_card.py
│  │     └─ traffic_chart.py
│  ├─ logging_config/
│  │  └─ logger.py
│  └─ monitoring/
│     ├─ network_collector.py
│     └─ packet_capture.py
└─ test_network_stats.py
```

## How To Run

1. Create and activate a Python virtual environment.
2. Install dependencies:
   - `pip install -r requirements.txt`
3. Start the app:
   - `python main.py`

## Windows Permissions / Npcap Note

Scapy packet capture on Windows may require:
- Npcap installed (recommended with WinPcap compatibility mode disabled unless needed)
- Running terminal as Administrator in some environments

If packet capture cannot start, NetSight should continue running and display a warning in the protocol panel.

## Screenshots

> Add screenshots before publishing portfolio:

- `docs/screenshots/dashboard-overview.png`
- `docs/screenshots/protocol-panel.png`
- `docs/screenshots/settings-dialog.png`
- `docs/screenshots/export-workflow.png`

## Performance Optimizations

- Background monitoring worker to keep UI thread responsive
- Separate refresh cadences:
  - summary cards: fast interval
  - connections table: slower interval
  - chart: independently throttled
- Table refresh only when connection data changes
- Lightweight protocol panel (progress bars, no heavy chart rendering)
- Chart sample window capped and updates reduced to minimize repaint cost

## Future Improvements

- Alert rules and thresholds (e.g., unusual traffic spikes)
- Historical persistence for time-range analysis
- Interface-level filtering and search for connections
- Safer/more granular packet capture controls
- Packaging (PyInstaller) and signed Windows build

## Interview Talking Points

- Clear layering between UI, orchestration, monitoring, config, and export modules
- Trade-offs made for responsiveness under load (threading, throttled updates, decoupled cadences)
- Why protocol distribution moved to byte-based percentages (more representative than packet count)
- How runtime settings are applied dynamically without restart
- How the MVP is intentionally scoped but designed for extension
