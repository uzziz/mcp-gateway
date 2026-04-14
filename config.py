"""Configuration loader for MCP Gateway."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

import yaml
from pydantic import BaseModel, Field


class ServerConfig(BaseModel):
    host: str = "0.0.0.0"
    port: int = 8080


class DatabaseConfig(BaseModel):
    path: str = "gateway.db"


class RateLimitDefaults(BaseModel):
    requests_per_minute: int = 60
    requests_per_day: int = 10000


class UpstreamServer(BaseModel):
    name: str
    url: str
    transport: str = "sse"  # "sse" or "stdio"


class GatewayConfig(BaseModel):
    server: ServerConfig = Field(default_factory=ServerConfig)
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    rate_limits: RateLimitDefaults = Field(default_factory=RateLimitDefaults)
    servers: list[UpstreamServer] = Field(default_factory=list)


def load_config(config_path: Optional[str] = None) -> GatewayConfig:
    """Load gateway configuration from YAML file.

    Looks for config at:
      1. Explicit config_path argument
      2. GATEWAY_CONFIG env var
      3. gateway.yaml in current directory
    """
    if config_path is None:
        config_path = os.environ.get("GATEWAY_CONFIG", "gateway.yaml")

    path = Path(config_path)
    if not path.exists():
        return GatewayConfig()

    with open(path, "r") as f:
        raw = yaml.safe_load(f) or {}

    return GatewayConfig(**raw)
