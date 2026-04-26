"""Packet capture service for protocol distribution aggregation."""

from __future__ import annotations

import logging
from threading import Lock
from typing import Any

from scapy.all import AsyncSniffer, ICMP, TCP, UDP  # type: ignore[import-untyped]

logger = logging.getLogger(__name__)


class PacketCaptureService:
    """Captures packets in background and aggregates protocol counters."""

    PROTOCOL_CATEGORIES = ("TCP", "UDP", "ICMP", "OTHER")

    def __init__(self) -> None:
        self._lock = Lock()
        self._packet_counts = {protocol: 0 for protocol in self.PROTOCOL_CATEGORIES}
        self._byte_counts = {protocol: 0 for protocol in self.PROTOCOL_CATEGORIES}
        self._total_packets = 0
        self._sniffer: AsyncSniffer | None = None
        self._running = False
        self._warning: str | None = None

    def start(self) -> None:
        """Start background packet sniffing."""
        if self._running:
            return
        try:
            self._sniffer = AsyncSniffer(
                store=False,
                prn=self._handle_packet,
            )
            self._sniffer.start()
            self._running = True
            self._warning = None
            logger.info("Packet capture started.")
        except Exception as exc:  # noqa: BLE001
            self._warning = "Packet capture unavailable (permissions/driver issue)."
            self._running = False
            self._sniffer = None
            logger.exception("Packet capture failed to start: %s", exc)

    def stop(self) -> None:
        """Stop background packet sniffing safely."""
        if not self._running:
            return
        try:
            if self._sniffer is not None:
                self._sniffer.stop()
            logger.info("Packet capture stopped.")
        except Exception as exc:  # noqa: BLE001
            logger.exception("Failed to stop packet capture cleanly: %s", exc)
        finally:
            self._running = False
            self._sniffer = None

    def get_protocol_snapshot(self) -> dict[str, Any]:
        """Return byte-based protocol percentages and counters."""
        with self._lock:
            counts = dict(self._packet_counts)
            bytes_by_protocol = dict(self._byte_counts)
            total_bytes = sum(bytes_by_protocol.values())

        if total_bytes <= 0:
            percentages = {protocol: 0.0 for protocol in self.PROTOCOL_CATEGORIES}
        else:
            percentages = {
                protocol: (size / total_bytes) * 100.0
                for protocol, size in bytes_by_protocol.items()
            }

        return {
            "percentages": percentages,  # Based on traffic volume (bytes), not packet count.
            "packet_counts": counts,
            "byte_counts": bytes_by_protocol,
            "warning": self._warning,
        }

    def _handle_packet(self, packet: Any) -> None:
        protocol = self._categorize_packet(packet)
        packet_length = int(len(packet)) if packet is not None else 0
        with self._lock:
            self._packet_counts[protocol] += 1
            self._byte_counts[protocol] += max(packet_length, 0)
            self._total_packets += 1

    @staticmethod
    def _categorize_packet(packet: Any) -> str:
        if packet.haslayer(TCP):
            return "TCP"
        if packet.haslayer(UDP):
            return "UDP"
        if packet.haslayer(ICMP):
            return "ICMP"
        return "OTHER"
