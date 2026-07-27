"""Versioned JSON API."""

from __future__ import annotations

from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.dependencies import get_client
from app.runtime_settings import in_window, settings_store
from app.solarlog.client import SolarLog
from app.solarlog.models import apply_active_window, device_snapshot, inverter_snapshot

router = APIRouter(prefix="/api/v1", tags=["inverters"])


def _current_devices(client: SolarLog):
    devices = client.devices()
    return apply_active_window(devices, in_window(settings_store.get()))


@router.get("/inverters")
def inverters(client: SolarLog = Depends(get_client)) -> dict:
    """Current output and status for every inverter."""
    return inverter_snapshot(client.host, _current_devices(client))


@router.get("/devices")
def devices(client: SolarLog = Depends(get_client)) -> dict:
    """Every configured device, including meters."""
    return device_snapshot(client.host, _current_devices(client))


class ActiveHoursIn(BaseModel):
    enabled: bool | None = None
    start: str | None = None
    end: str | None = None


@router.get("/settings", tags=["settings"])
def get_settings() -> dict:
    """Runtime settings (active-hours window)."""
    return {"active_hours": asdict(settings_store.get())}


@router.put("/settings", tags=["settings"])
def update_settings(body: ActiveHoursIn) -> dict:
    """Update the active-hours window."""
    try:
        updated = settings_store.update(
            enabled=body.enabled, start=body.start, end=body.end
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"active_hours": asdict(updated)}
