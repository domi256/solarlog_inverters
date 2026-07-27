"""Typed representations of Solar-Log devices and API responses."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass
class Device:
    """A single device known to the Solar-Log (inverter, meter, ...)."""

    index: int
    name: str
    type: str
    category: str  # "inverter" | "meter" | "other"
    power_w: int | None
    is_online: bool  # reachable per the logger (status is not OFFLINE)
    is_active: bool  # producing now (power_w > 0), or forced on during active hours
    status: str | None


def apply_active_window(devices: list[Device], force_active: bool) -> list[Device]:
    """During the configured active-hours window, report every inverter as active
    even at 0 W (mutates and returns the list)."""
    if force_active:
        for d in devices:
            if d.category == "inverter":
                d.is_active = True
    return devices


def inverter_snapshot(host: str, devices: list[Device]) -> dict:
    """Build the /api/v1/inverters payload from a device list."""
    inverters = [d for d in devices if d.category == "inverter"]
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "host": host,
        "total_power_w": sum(d.power_w or 0 for d in inverters),
        "inverter_count": len(inverters),
        "inverters": inverters,
    }


def device_snapshot(host: str, devices: list[Device]) -> dict:
    """Build the /api/v1/devices payload (all devices incl. meters)."""
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "host": host,
        "device_count": len(devices),
        "devices": devices,
    }
