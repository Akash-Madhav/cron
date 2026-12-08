"""Health check endpoint designed for external cron tools with live console output."""

from datetime import datetime, timezone
import json
import logging
import time
from typing import Any

from fastapi import APIRouter, Request, Response

from app.models.schemas import CronPingRecord, HealthResponse

logger = logging.getLogger("cron.health")

router = APIRouter(tags=["health"])


async def _extract_payload(request: Request) -> Any | None:
    """Safely extract query parameters or POST body sent by a cron tool."""
    query = dict(request.query_params)
    body_data: Any | None = None

    if request.method == "POST":
        raw_body = await request.body()
        stripped = raw_body.strip()
        if stripped:
            try:
                body_data = json.loads(stripped)
            except (UnicodeDecodeError, json.JSONDecodeError):
                body_data = stripped.decode("utf-8", errors="replace")[:500]

    if query and body_data is not None:
        return {"query": query, "body": body_data}
    if body_data is not None:
        return body_data
    if query:
        return query
    return None


def _resolve_client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "").strip()
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


@router.api_route(
    "/health",
    methods=["GET", "HEAD", "POST"],
    response_model=HealthResponse,
    summary="Service health check & cron ping receiver",
)
async def health_check(request: Request, response: Response) -> HealthResponse:
    """Handle external cron probes, print a live console notification, and return health JSON."""
    response.headers["Cache-Control"] = "no-store"

    settings = request.app.state.settings
    started_at = request.app.state.started_at
    now_utc = datetime.now(timezone.utc).isoformat(timespec="seconds")
    uptime = round(max(0.0, time.monotonic() - started_at), 2)

    client_ip = _resolve_client_ip(request)
    user_agent = request.headers.get("user-agent", "unknown")
    payload = await _extract_payload(request)

    with request.app.state.health_lock:
        request.app.state.cron_ping_count += 1
        ping_number = request.app.state.cron_ping_count
        ping_record = CronPingRecord(
            ping_number=ping_number,
            method=request.method,
            client_ip=client_ip,
            user_agent=user_agent,
            received_at_utc=now_utc,
            payload=payload,
        )
        request.app.state.last_cron_ping = ping_record

    payload_suffix = (
        f" | payload={json.dumps(payload, default=str)}"
        if payload is not None
        else ""
    )
    logger.info(
        "CRONJOB RECEIVED (#%d) | method=%s | path=/health | client=%s | agent=%s | status=200 OK | uptime=%.2fs%s",
        ping_number,
        request.method,
        client_ip,
        user_agent,
        uptime,
        payload_suffix,
        extra={
            "ping_number": ping_number,
            "method": request.method,
            "path": "/health",
            "status_code": 200,
            "client_ip": client_ip,
            "user_agent": user_agent,
            "payload": payload,
        },
    )

    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        timestamp_utc=now_utc,
        uptime_seconds=uptime,
        cron_pings_received=ping_number,
        last_cron_ping=ping_record,
    )
