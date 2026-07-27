"""Application configuration, loaded once from the environment / .env file."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    host: str
    account: str
    password: str
    server_host: str
    server_port: int


def load_settings() -> Settings:
    password = os.getenv("SOLARLOG_PASSWORD")
    if not password:
        raise SystemExit("SOLARLOG_PASSWORD is not set – add it to your .env file.")
    return Settings(
        host=os.getenv("SOLARLOG_HOST", "solarlog.local"),
        account=os.getenv("SOLARLOG_ACCOUNT", "admin"),
        password=password,
        server_host=os.getenv("SERVER_HOST", "0.0.0.0"),
        server_port=int(os.getenv("SERVER_PORT", "8000")),
    )


settings = load_settings()
