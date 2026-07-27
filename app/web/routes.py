"""Dashboard page and health checks."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse, JSONResponse

from app.dependencies import get_client
from app.solarlog.client import SolarLog

router = APIRouter()

_INDEX_HTML = Path(__file__).resolve().parent.parent / "static" / "index.html"


@router.get("/", include_in_schema=False)
def dashboard() -> FileResponse:
    return FileResponse(_INDEX_HTML)


@router.get("/health", tags=["system"])
def health():
    """Liveness: the app process is up. Used by the Docker healthcheck; does not
    touch the Solar-Log, so a brief logger outage never marks the container
    unhealthy."""
    return {"status": "ok"}


@router.get("/health/solarlog", tags=["system"])
def health_solarlog(client: SolarLog = Depends(get_client)):
    """Readiness: whether the Solar-Log is reachable right now."""
    try:
        return {"ok": True, "host": client.host, "plant_power_w": client.plant_power_w()}
    except Exception as exc:  # noqa: BLE001 – health must never raise
        return JSONResponse(
            status_code=503,
            content={"ok": False, "host": client.host, "detail": str(exc)},
        )
