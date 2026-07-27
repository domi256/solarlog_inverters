"""Runtime settings that can be changed at runtime (via the settings modal) and
that must be persisted so the API keeps applying them across restarts.

Currently holds the "active hours" window: a time range during which inverters
are reported as active (`is_active: true`) even when their power is 0 W – useful
at night, when the inverters stay online but produce nothing.
"""

from __future__ import annotations

import json
import os
import threading
from dataclasses import asdict, dataclass
from datetime import datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

_DATA_DIR = Path(os.getenv("DATA_DIR", "data"))
_SETTINGS_PATH = _DATA_DIR / "settings.json"


@dataclass
class ActiveHours:
    enabled: bool = False
    start: str = "20:00"  # "HH:MM", inclusive
    end: str = "06:00"    # "HH:MM", exclusive; may wrap past midnight


def _parse_hhmm(value: str) -> time:
    """Parse "HH:MM" or raise ValueError."""
    parts = str(value).split(":")
    if len(parts) != 2:
        raise ValueError(f"Time must be in HH:MM format, got {value!r}")
    hour, minute = int(parts[0]), int(parts[1])
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        raise ValueError(f"Time out of range: {value!r}")
    return time(hour, minute)


def _now() -> datetime:
    """Current wall-clock time in the configured TZ (falls back to system local)."""
    tz = os.getenv("TZ")
    if tz:
        try:
            return datetime.now(ZoneInfo(tz))
        except Exception:  # noqa: BLE001 – unknown TZ -> system local
            pass
    return datetime.now()


def in_window(active: ActiveHours, now: datetime | None = None) -> bool:
    """Whether `now` falls inside the active-hours window."""
    if not active.enabled:
        return False
    try:
        start, end = _parse_hhmm(active.start), _parse_hhmm(active.end)
    except ValueError:
        return False
    if start == end:
        return False
    current = (now or _now()).time()
    if start < end:
        return start <= current < end
    return current >= start or current < end  # wraps past midnight


class SettingsStore:
    """Thread-safe, file-backed store for the runtime settings."""

    def __init__(self, path: Path = _SETTINGS_PATH) -> None:
        self.path = path
        self._lock = threading.Lock()
        self._value = self._load()

    def _load(self) -> ActiveHours:
        try:
            data = json.loads(self.path.read_text())
            ah = data.get("active_hours", {})
            return ActiveHours(
                enabled=bool(ah.get("enabled", False)),
                start=str(ah.get("start", "20:00")),
                end=str(ah.get("end", "06:00")),
            )
        except (FileNotFoundError, ValueError, OSError):
            return ActiveHours()

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps({"active_hours": asdict(self._value)}, indent=2))

    def get(self) -> ActiveHours:
        with self._lock:
            return ActiveHours(**asdict(self._value))

    def update(
        self,
        *,
        enabled: bool | None = None,
        start: str | None = None,
        end: str | None = None,
    ) -> ActiveHours:
        with self._lock:
            if enabled is not None:
                self._value.enabled = bool(enabled)
            if start is not None:
                _parse_hhmm(start)  # validate
                self._value.start = start
            if end is not None:
                _parse_hhmm(end)  # validate
                self._value.end = end
            self._save()
            return ActiveHours(**asdict(self._value))


settings_store = SettingsStore()
