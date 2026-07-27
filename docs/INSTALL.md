<div align="center">

# 🛠️ Installation guide

Set up the Solar-Log Inverter API — with or without Docker.

<img src="dashboard.png" alt="Solar-Log dashboard" width="720">

</div>

---

## Prerequisites

| You need | Details |
|----------|---------|
| A Solar-Log logger | Reachable on your network, with the **open JSON interface enabled** |
| An account password | The `admin` / "Installateur" account is the default |
| A runtime | **Docker** (recommended) *or* **Python 3.11+** |

## 1 · Configure

Copy the example environment file and fill in your own values:

```bash
cp .env.example .env
```

```ini
SOLARLOG_PASSWORD='change-me'          # password of the Solar-Log account
SOLARLOG_HOST=your-solar-log.local     # IP address or hostname of the logger
SOLARLOG_ACCOUNT=admin                 # admin = "Installateur" in the web UI
SERVER_PORT=8000                       # port the server listens on
TZ=Europe/Berlin                       # timezone for the active-hours window
```

> ⚠️ `.env` holds your credentials and is git-ignored — never commit it.

## 2a · Run with Docker  *(recommended)*

```bash
docker compose up -d --build
```

- `SERVER_PORT` from `.env` drives both the container and the host port mapping (`${SERVER_PORT}:${SERVER_PORT}`).
- `restart: unless-stopped` keeps the service running across reboots.
- A liveness healthcheck polls `/health`.

Handy commands:

```bash
docker compose logs -f      # follow logs
docker compose ps           # status (should show "healthy")
docker compose down         # stop and remove the container
```

> 💡 The container must reach the Solar-Log on your network (`SOLARLOG_HOST`).
> With Docker's default bridge network this works through the host's NAT.

## 2b · Run without Docker

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python run.py     # listens on 0.0.0.0:${SERVER_PORT}
```

For a permanent service, run `run.py` under a process manager such as **systemd**
(Linux) or **launchd** (macOS).

## 3 · Open it

| What | URL |
|------|-----|
| Dashboard | `http://<server-host>:<SERVER_PORT>/` |
| JSON API | `http://<server-host>:<SERVER_PORT>/api/v1/inverters` |

## Changing the port

Change `SERVER_PORT` in `.env`, then re-apply:

```bash
docker compose up -d        # Docker
# or restart run.py         # without Docker
```
