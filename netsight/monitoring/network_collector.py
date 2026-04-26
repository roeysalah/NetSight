"""Network monitoring service based on psutil."""

from __future__ import annotations

from datetime import datetime
import logging

import psutil

from netsight.core.models import ConnectionInfo, NetworkSample, NetworkStats

logger = logging.getLogger(__name__)


class NetworkCollector:
    """Collects network-related values for monitoring.

    This service is intentionally UI-agnostic. The UI layer can call these
    methods from a worker thread or timer-managed background task.
    """

    def get_network_stats(self) -> NetworkStats:
        """Return total sent/received byte counters."""
        try:
            counters = psutil.net_io_counters()
            return NetworkStats(
                timestamp=datetime.now(),
                total_bytes_sent=int(counters.bytes_sent),
                total_bytes_received=int(counters.bytes_recv),
            )
        except (psutil.Error, OSError) as exc:
            logger.exception("Failed to collect network byte counters: %s", exc)
            return NetworkStats(
                timestamp=datetime.now(),
                total_bytes_sent=0,
                total_bytes_received=0,
            )

    def get_active_connections(self) -> list[ConnectionInfo]:
        """Return active internet connections with simplified fields."""
        try:
            connections = psutil.net_connections(kind="inet")
        except (psutil.Error, OSError) as exc:
            logger.exception("Failed to collect active connections: %s", exc)
            return []

        items: list[ConnectionInfo] = []
        for conn in connections:
            try:
                local = f"{conn.laddr.ip}:{conn.laddr.port}" if conn.laddr else "-"
                remote = f"{conn.raddr.ip}:{conn.raddr.port}" if conn.raddr else "-"
                items.append(
                    ConnectionInfo(
                        local_address=local,
                        remote_address=remote,
                        status=conn.status or "UNKNOWN",
                        pid=conn.pid,
                    )
                )
            except Exception as exc:  # noqa: BLE001
                # Skip malformed rows instead of failing the full snapshot.
                logger.warning("Skipping malformed connection row: %s", exc)
        return items

    def collect(self) -> NetworkSample:
        """Return a combined sample for compatibility with aggregator code."""
        stats = self.get_network_stats()
        active_connections = self.get_active_connections()
        return NetworkSample(
            timestamp=stats.timestamp,
            bytes_sent=stats.total_bytes_sent,
            bytes_recv=stats.total_bytes_received,
            active_connections=len(active_connections),
        )
