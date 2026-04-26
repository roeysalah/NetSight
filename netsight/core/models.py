"""Core data models used across NetSight modules."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(slots=True)
class NetworkSample:
    """Raw monitoring sample placeholder."""

    timestamp: datetime
    bytes_sent: int
    bytes_recv: int
    active_connections: int


@dataclass(slots=True)
class DashboardSnapshot:
    """Processed snapshot prepared for GUI display."""

    timestamp: datetime
    upload_rate_bps: float
    download_rate_bps: float
    active_connections: int


@dataclass(slots=True)
class NetworkStats:
    """Network totals returned by monitoring service."""

    timestamp: datetime
    total_bytes_sent: int
    total_bytes_received: int


@dataclass(slots=True)
class ConnectionInfo:
    """Simplified network connection details for UI/backend use."""

    local_address: str
    remote_address: str
    status: str
    pid: int | None
