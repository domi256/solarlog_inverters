"""FastAPI application factory and error handling."""

from __future__ import annotations

from pathlib import Path

import requests
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.v1 import router as api_v1_router
from app.solarlog.client import SolarLogAuthError, SolarLogError
from app.web.routes import router as web_router

_STATIC_DIR = Path(__file__).resolve().parent / "static"


def create_app() -> FastAPI:
    app = FastAPI(title="Solar-Log Inverter API", version="1.0.0")

    app.mount("/static", StaticFiles(directory=_STATIC_DIR), name="static")
    app.include_router(api_v1_router)
    app.include_router(web_router)

    @app.exception_handler(SolarLogAuthError)
    async def _auth_error(_: Request, exc: SolarLogAuthError):
        return JSONResponse(status_code=502, content={"error": "auth", "detail": str(exc)})

    @app.exception_handler(SolarLogError)
    async def _solarlog_error(_: Request, exc: SolarLogError):
        return JSONResponse(status_code=502, content={"error": "solarlog", "detail": str(exc)})

    @app.exception_handler(requests.RequestException)
    async def _network_error(_: Request, exc: requests.RequestException):
        return JSONResponse(
            status_code=503,
            content={"error": "unreachable", "detail": str(exc)},
        )

    return app


app = create_app()
