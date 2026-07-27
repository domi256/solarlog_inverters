"""
Client for the open JSON interface of a Solar-Log data logger.

Reverse-engineered from the web UI and verified live against the device.

--- Login -------------------------------------------------------------------
The web UI hashes the password client-side with bcrypt. Note the (firmware-side
swapped) mapping of account name to salt slot:

    Account name   Login level   Salt parameter (group 550)
    user           1             550:104
    admin          2             550:107   <- shown as "Installateur" in the web UI
    installer      3             550:110   (PM / plant operator)

Flow:
    1. Fetch salt + hash flag:  POST /getjp  {"550":{"<salt>":null,"112":null}}
    2. secret = bcrypt(password, salt)          (when 550:112 == 1)
    3. POST /login  body "u=<account>&p=<secret>"   header X-SL-CSRF-PROTECTION:1
       Success when the response starts with "SUCCESS"; the server then sets the
       "SolarLog" cookie.

--- Data --------------------------------------------------------------------
    Device master : 141:<idx>:100 = type, :119 = name, :146 = class (4=inverter, 1=meter)
    Power         : 782:<idx>     = current AC power in watts (direct value)
    Status        : 608:<idx>     = operating state ("MPP", "RUNNING", "OFFLINE", ...)
    Plant total   : 801:170:101   = current total power (open, no login required)

The Solar-Log session expires on inactivity; every authenticated query is routed
through `_getjp_auth`, which re-logs in and retries once on "ACCESS DENIED".
"""

from __future__ import annotations

import json
import threading
from typing import Any

import bcrypt
import requests

from .models import Device

# Account name -> salt parameter in group 550 (firmware mapping, see above)
_SALT_PARAM = {"user": "104", "admin": "107", "installer": "110"}
_CSRF = {"X-SL-CSRF-PROTECTION": "1"}

_CLASS_INVERTER = 4
_CLASS_METER = 1
_MAX_DEVICES = 100  # upper bound for device enumeration


class SolarLogError(RuntimeError):
    pass


class SolarLogAuthError(SolarLogError):
    pass


class SolarLog:
    def __init__(
        self,
        host: str,
        password: str,
        account: str = "admin",
        timeout: float = 10.0,
    ) -> None:
        if account not in _SALT_PARAM:
            raise ValueError(f"account must be one of {list(_SALT_PARAM)}")
        self.host = host
        self.base_url = host if host.startswith("http") else f"http://{host}"
        self.base_url = self.base_url.rstrip("/")
        self.password = password
        self.account = account
        self.timeout = timeout
        self._session = requests.Session()
        self._lock = threading.Lock()

    # ---- Low-level -------------------------------------------------------

    def _getjp(self, payload: dict[str, Any]) -> tuple[dict[str, Any], str]:
        r = self._session.post(
            f"{self.base_url}/getjp",
            data=json.dumps(payload),
            headers=_CSRF,
            timeout=self.timeout,
        )
        r.raise_for_status()
        r.encoding = "utf-8"
        text = r.text
        try:
            return r.json(), text
        except ValueError as exc:
            raise SolarLogError(f"Invalid JSON response: {text[:200]!r}") from exc

    def _getjp_auth(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Like _getjp, but ensures a login and transparently re-authenticates
        once when the session has expired (response contains 'ACCESS DENIED')."""
        self._ensure_login()
        data, text = self._getjp(payload)
        if "ACCESS DENIED" in text:
            self.login()
            data, text = self._getjp(payload)
            if "ACCESS DENIED" in text:
                raise SolarLogAuthError("Access denied even after re-login.")
        return data

    @staticmethod
    def _denied(value: Any) -> bool:
        return isinstance(value, str) and value.strip().upper().startswith(
            ("ACCESS DENIED", "QUERY IMPOSSIBLE")
        )

    @staticmethod
    def _to_int(value: Any) -> int | None:
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    # ---- Auth ------------------------------------------------------------

    def login(self) -> None:
        salt_param = _SALT_PARAM[self.account]
        meta = self._getjp({"550": {salt_param: None, "112": None}})[0].get("550", {})
        salt = meta.get(salt_param)
        hashed = meta.get("112") == 1
        if not salt or self._denied(salt):
            raise SolarLogAuthError(
                f"No salt for account '{self.account}' – is a password set?"
            )
        secret = (
            bcrypt.hashpw(self.password.encode(), salt.encode()).decode()
            if hashed
            else self.password
        )
        r = self._session.post(
            f"{self.base_url}/login",
            data=f"u={self.account}&p={secret}",
            headers={**_CSRF, "Content-Type": "application/x-www-form-urlencoded"},
            timeout=self.timeout,
        )
        r.raise_for_status()
        if not r.text.startswith("SUCCESS"):
            raise SolarLogAuthError(
                f"Login as '{self.account}' failed: {r.text.strip()!r}"
            )

    def _ensure_login(self) -> None:
        if not self._session.cookies.get("SolarLog"):
            self.login()

    # ---- Public queries --------------------------------------------------

    def plant_power_w(self) -> int | None:
        """Current total plant power in watts (available without login)."""
        data, _ = self._getjp({"801": {"170": {"101": None}}})
        return self._to_int(data.get("801", {}).get("170", {}).get("101"))

    def _device_meta(self) -> dict[int, dict[str, Any]]:
        """Master data of all configured devices (name, type, class)."""
        payload = {
            "141": {str(i): {"100": None, "119": None, "146": None} for i in range(_MAX_DEVICES)}
        }
        raw = self._getjp_auth(payload).get("141", {})
        devices: dict[int, dict[str, Any]] = {}
        for idx_str, fields in raw.items():
            typ = fields.get("100")
            if not isinstance(typ, str) or not typ or self._denied(typ):
                continue  # empty device slot
            devices[int(idx_str)] = {
                "type": typ,
                "name": (fields.get("119") or f"Device {idx_str}").strip(),
                "device_class": fields.get("146"),
            }
        return devices

    def devices(self) -> list[Device]:
        """All configured devices with current power and status.

        An expired session is renewed transparently.
        """
        with self._lock:
            meta = self._device_meta()
            power = self._getjp_auth({"782": None}).get("782", {})
            status = self._getjp_auth({"608": None}).get("608", {})

            result: list[Device] = []
            for idx in sorted(meta):
                cls = meta[idx]["device_class"]
                category = (
                    "inverter" if cls == _CLASS_INVERTER
                    else "meter" if cls == _CLASS_METER
                    else "other"
                )
                st = status.get(str(idx))
                status_str = st if isinstance(st, str) and not self._denied(st) else None
                power_w = self._to_int(power.get(str(idx)))
                result.append(
                    Device(
                        index=idx,
                        name=meta[idx]["name"],
                        type=meta[idx]["type"],
                        category=category,
                        power_w=power_w,
                        is_online=bool(status_str) and status_str.upper() != "OFFLINE",
                        is_active=bool(power_w and power_w > 0),
                        status=status_str,
                    )
                )
            return result

    def inverters(self) -> list[Device]:
        """Only the inverters (no meters or other devices)."""
        return [d for d in self.devices() if d.category == "inverter"]
