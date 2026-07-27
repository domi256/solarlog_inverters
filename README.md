<div align="center">

# ☀️ Solar-Log Inverter API

A small, always-on service for a **Solar-Log** data logger — a live dashboard
plus a clean JSON API for every inverter's current output.

<img src="docs/dashboard.png" alt="Solar-Log dashboard showing live per-inverter output" width="820">

</div>

---

## Features

- **Live dashboard** at `/` — flat, responsive, works with any number of inverters, auto-refreshes every 5s.
- **JSON API** — per-inverter power, status and an `is_active` flag.
- **Resilient** — the Solar-Log session is renewed automatically when it expires.
- **Container-ready** — one `docker compose up` and it stays running.

## Quick start

```bash
cp .env.example .env      # then edit with your Solar-Log details
docker compose up -d --build
```

Open the dashboard at `http://localhost:8000/`.

Full setup — Docker and non-Docker — is in **[docs/INSTALL.md](docs/INSTALL.md)**.

## Endpoints

| Route                        | Purpose                                            |
| ---------------------------- | -------------------------------------------------- |
| `GET /`                      | Responsive dashboard (all inverters, auto-refresh) |
| `GET /api/v1/inverters`      | Current output + status per inverter (JSON)        |
| `GET /api/v1/devices`        | Every configured device, including meters (JSON)   |
| `GET` / `PUT /api/v1/settings` | Read / update the active-hours window            |
| `GET /health`                | Liveness (app is up)                               |
| `GET /health/solarlog`       | Readiness (Solar-Log reachable)                    |

Example `GET /api/v1/inverters`:

```json
{
  "timestamp": "2026-07-27T16:50:00+00:00",
  "host": "solarlog.local",
  "total_power_w": 22231,
  "inverter_count": 6,
  "inverters": [
    {
      "index": 1,
      "name": "WR1 BT1",
      "type": "SMA ethernet",
      "category": "inverter",
      "power_w": 5013,
      "is_online": true,
      "is_active": true,
      "status": "MPP"
    }
  ]
}
```

- **`is_online`** — `true` unless the logger reports the inverter as `OFFLINE`.
- **`is_active`** — `true` when `power_w > 0`. Inverters stay online at night but
  produce 0 W; to have them still report `is_active: true` during those hours,
  enable an **active-hours window** in the dashboard's settings (⚙) or via
  `PUT /api/v1/settings`. Set the container's `TZ` so the window matches local time.

## Configuration

All settings come from environment variables (or a `.env` file). See
[`.env.example`](.env.example) for the full list and
[docs/INSTALL.md](docs/INSTALL.md) for details.

## Project layout

```
app/
  main.py            FastAPI app factory, static mount, error handlers
  config.py          Settings loaded from the environment / .env
  runtime_settings.py  File-backed active-hours window (settings modal)
  dependencies.py    Shared Solar-Log client
  api/v1.py          Versioned JSON API (/api/v1/*)
  web/routes.py      Dashboard page (/) and health checks
  solarlog/
    client.py        Solar-Log client (login, device/power queries)
    models.py        Device + response models
  static/            Dashboard front-end (index.html, styles.css, app.js)
docs/                Documentation
run.py               Entry point
```

## How it works

The Solar-Log login (client-side bcrypt, the firmware's swapped account→salt
mapping) and the parameter groups used (`782` = power, `608` = status,
`141` = device master data, `801:170:101` = plant total) are documented in the
docstring of [`app/solarlog/client.py`](app/solarlog/client.py). Sessions expire
on inactivity; the client re-authenticates transparently.
