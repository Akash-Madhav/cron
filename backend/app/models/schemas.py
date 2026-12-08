"""Pydantic schemas for backend service metadata and health responses."""

from typing import Any, Literal
from pydantic import BaseModel


class CronPingRecord(BaseModel):
    """Details of the latest request received by /health from a cron tool."""

    ping_number: int
    method: str
    client_ip: str
    user_agent: str
    received_at_utc: str
    payload: Any | None = None


class HealthResponse(BaseModel):
    """Health check payload returned by /health."""

    status: Literal["ok"]
    service: str
    version: str
    environment: str
    timestamp_utc: str
    uptime_seconds: float
    cron_pings_received: int
    last_cron_ping: CronPingRecord | None = None


class ServiceInfoResponse(BaseModel):
    """Metadata payload returned by GET /."""

    service: str
    version: str
    environment: str
    endpoints: dict[str, str]
