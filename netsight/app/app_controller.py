"""Application orchestration layer for NetSight."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any

from netsight.monitoring.network_collector import NetworkCollector
from netsight.monitoring.packet_capture import PacketCaptureService


class AppController:
    """Coordinates data collection and presentation updates."""

    MAX_TABLE_ROWS = 200

    def __init__(self) -> None:
        self.collector = NetworkCollector()
        self.packet_capture = PacketCaptureService()
        self._previous_sample: tuple[datetime, int, int] | None = None

    def start(self) -> None:
        """Start background monitoring processes."""
        self.packet_capture.start()

    def stop(self) -> None:
        """Stop active monitoring processes."""
        self.packet_capture.stop()

    def collect_once(self) -> dict:
        """Collect one sample and aggregate it for display."""
        sample = self.collector.collect()
        return {
            "timestamp": sample.timestamp,
            "upload_rate_bps": float(sample.bytes_sent),
            "download_rate_bps": float(sample.bytes_recv),
            "active_connections": sample.active_connections,
        }

    def get_dashboard_data(self) -> dict:
        """Return UI-ready dashboard data from monitoring services."""
        stats = self.collector.get_network_stats()
        protocol_snapshot = self.packet_capture.get_protocol_snapshot()
        upload_rate_bps, download_rate_bps = self._compute_rates(
            stats.timestamp,
            stats.total_bytes_sent,
            stats.total_bytes_received,
        )
        return {
            "total_bytes_sent": stats.total_bytes_sent,
            "total_bytes_received": stats.total_bytes_received,
            "upload_rate_bps": upload_rate_bps,
            "download_rate_bps": download_rate_bps,
            "upload_rate_label": self._format_rate(upload_rate_bps),
            "download_rate_label": self._format_rate(download_rate_bps),
            "protocol_distribution": protocol_snapshot["percentages"],
            "top_protocol_label": self._format_top_protocol_label(protocol_snapshot["percentages"]),
            "protocol_warning": protocol_snapshot["warning"],
            "packets_captured": 0,
        }

    def get_connections_data(self) -> dict:
        """Return active connection count and table rows."""
        connections = self.collector.get_active_connections()
        return {
            "active_connections": len(connections),
            "connection_rows": self._build_connection_rows(connections),
        }

    def build_export_payload(
        self,
        dashboard_data: Mapping[str, Any],
        connection_rows: Sequence[tuple[str, str, str, str]],
    ) -> dict[str, Any]:
        """Build structured export payload for JSON export."""
        protocol_distribution = dashboard_data.get("protocol_distribution", {})
        connections = [
            {
                "process": row[0],
                "local_address": row[1],
                "remote_address": row[2],
                "status": row[3],
            }
            for row in connection_rows
        ]
        return {
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "network_stats": {
                "upload_rate_bps": dashboard_data.get("upload_rate_bps", 0.0),
                "download_rate_bps": dashboard_data.get("download_rate_bps", 0.0),
                "upload_rate_label": dashboard_data.get("upload_rate_label", "0 B/s"),
                "download_rate_label": dashboard_data.get("download_rate_label", "0 B/s"),
                "active_connections": dashboard_data.get("active_connections", 0),
            },
            "protocol_distribution": protocol_distribution,
            "top_protocol": dashboard_data.get("top_protocol_label", "Top Protocol: N/A (0%)"),
            "active_connections": connections,
        }

    def build_export_rows(
        self,
        dashboard_data: Mapping[str, Any],
        connection_rows: Sequence[tuple[str, str, str, str]],
    ) -> list[dict[str, Any]]:
        """Build flattened rows for CSV export."""
        payload = self.build_export_payload(dashboard_data, connection_rows)
        rows: list[dict[str, Any]] = [
            {
                "section": "network_stats",
                "key": "upload_rate",
                "value": payload["network_stats"]["upload_rate_label"],
            },
            {
                "section": "network_stats",
                "key": "download_rate",
                "value": payload["network_stats"]["download_rate_label"],
            },
            {
                "section": "network_stats",
                "key": "active_connections",
                "value": payload["network_stats"]["active_connections"],
            },
        ]

        for protocol, value in payload["protocol_distribution"].items():
            rows.append(
                {
                    "section": "protocol_distribution",
                    "key": protocol,
                    "value": f"{value:.2f}%",
                }
            )

        for connection in payload["active_connections"]:
            rows.append(
                {
                    "section": "active_connections",
                    "key": connection["process"],
                    "value": f"{connection['local_address']} -> {connection['remote_address']} ({connection['status']})",
                }
            )
        return rows

    @staticmethod
    def _format_bytes(num_bytes: int) -> str:
        """Format bytes in a compact human-readable form."""
        units = ("B", "KB", "MB", "GB", "TB")
        value = float(max(num_bytes, 0))
        for unit in units:
            if value < 1024.0 or unit == units[-1]:
                return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} B"
            value /= 1024.0
        return "0 B"

    def _compute_rates(
        self,
        timestamp: datetime,
        total_bytes_sent: int,
        total_bytes_received: int,
    ) -> tuple[float, float]:
        """Compute upload/download rates from consecutive cumulative samples."""
        if self._previous_sample is None:
            self._previous_sample = (timestamp, total_bytes_sent, total_bytes_received)
            return 0.0, 0.0

        prev_timestamp, prev_sent, prev_received = self._previous_sample
        elapsed_seconds = max((timestamp - prev_timestamp).total_seconds(), 0.001)

        sent_delta = max(total_bytes_sent - prev_sent, 0)
        received_delta = max(total_bytes_received - prev_received, 0)
        self._previous_sample = (timestamp, total_bytes_sent, total_bytes_received)
        return sent_delta / elapsed_seconds, received_delta / elapsed_seconds

    def _format_rate(self, bytes_per_second: float) -> str:
        """Format network rate text with '/s' suffix."""
        return f"{self._format_bytes(int(max(bytes_per_second, 0.0)))}/s"

    def _build_connection_rows(self, connections: Sequence) -> list[tuple[str, str, str, str]]:
        """Build table rows from connection models with safe placeholders."""
        rows: list[tuple[str, str, str, str]] = []
        for connection in connections[: self.MAX_TABLE_ROWS]:
            process = self._format_pid(connection.pid)
            local = self._format_address(connection.local_address)
            remote = self._format_address(connection.remote_address)
            status = connection.status or "UNKNOWN"
            rows.append((process, local, remote, status))
        return rows

    @staticmethod
    def _format_pid(pid: int | None) -> str:
        """Format PID text for table display."""
        return f"PID {pid}" if pid is not None else "N/A"

    @staticmethod
    def _format_address(address: str | None) -> str:
        """Normalize missing network address values."""
        if not address or address.strip() == "":
            return "-"
        return address

    @staticmethod
    def _format_top_protocol_label(distribution: dict[str, float]) -> str:
        """Build display text for highest byte-share protocol."""
        if not distribution:
            return "Top Protocol: N/A (0%)"
        protocol, percentage = max(distribution.items(), key=lambda item: item[1])
        return f"Top Protocol: {protocol} ({int(round(max(percentage, 0.0)))}%)"
