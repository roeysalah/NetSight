"""Aggregation helpers for transforming raw monitoring data."""

from __future__ import annotations

from netsight.core.models import NetworkSample


class StatsAggregator:
    """Converts collector output into display-ready values."""

    def aggregate(self, sample: NetworkSample) -> dict:
        """Return simple display mapping for the current sample."""
        # TODO: Track previous samples to compute real upload/download rates.
        return {
            "timestamp": sample.timestamp,
            "upload_rate_bps": float(sample.bytes_sent),
            "download_rate_bps": float(sample.bytes_recv),
            "active_connections": sample.active_connections,
        }
