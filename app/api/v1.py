"""Versioned JSON API."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.dependencies import get_client
from app.solarlog.client import SolarLog
from app.solarlog.models import device_snapshot, inverter_snapshot

router = APIRouter(prefix="/api/v1", tags=["inverters"])


@router.get("/inverters")
def inverters(client: SolarLog = Depends(get_client)) -> dict:
    """Current output and status for every inverter."""
    return inverter_snapshot(client.host, client.devices())


@router.get("/devices")
def devices(client: SolarLog = Depends(get_client)) -> dict:
    """Every configured device, including meters."""
    return device_snapshot(client.host, client.devices())
