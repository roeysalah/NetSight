"""Simple console test for NetSight network collector."""

from __future__ import annotations

from netsight.logging_config.logger import configure_logging
from netsight.monitoring.network_collector import NetworkCollector


def main() -> None:
    """Print one snapshot of network stats and connections."""
    configure_logging()
    collector = NetworkCollector()

    stats = collector.get_network_stats()
    connections = collector.get_active_connections()

    print("=== NetSight Network Stats ===")
    print(f"Timestamp: {stats.timestamp}")
    print(f"Total Bytes Sent: {stats.total_bytes_sent}")
    print(f"Total Bytes Received: {stats.total_bytes_received}")
    print(f"Active Connections: {len(connections)}")

    print("\nTop 5 Connections:")
    for connection in connections[:5]:
        print(
            f"- {connection.local_address} -> {connection.remote_address} "
            f"[{connection.status}] (pid={connection.pid})"
        )


if __name__ == "__main__":
    main()
