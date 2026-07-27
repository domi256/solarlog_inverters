"""Shared, lazily-created Solar-Log client used across the request handlers."""

from __future__ import annotations

from functools import lru_cache

from app.config import settings
from app.solarlog.client import SolarLog


@lru_cache(maxsize=1)
def get_client() -> SolarLog:
    return SolarLog(
        host=settings.host,
        password=settings.password,
        account=settings.account,
    )
