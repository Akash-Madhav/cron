"""Integration tests for /health console logging, response tracking, and middleware."""

import json
import logging

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.logging import JsonLogFormatter
from app.main import create_app


def test_root_returns_service_metadata(client):
    resp = client.get("/")
    assert resp.status_code == 200
    body = resp.json()
    assert body["service"] == "Backend Health Service"
    assert body["endpoints"]["health"] == "/health"
    assert client.head("/").status_code == 200


def test_get_health_logs_cron_ping_and_tracks_count(client, caplog):
    caplog.set_level(logging.INFO, logger="cron.health")

    resp1 = client.get(
        "/health",
        headers={"X-Request-ID": "cron-probe-1", "User-Agent": "cron-job.org/1.0"},
    )
    assert resp1.status_code == 200
    assert resp1.headers["X-Request-ID"] == "cron-probe-1"
    assert resp1.headers["X-Content-Type-Options"] == "nosniff"
    assert resp1.headers["X-Frame-Options"] == "DENY"
    assert resp1.headers["Cache-Control"] == "no-store"

    body1 = resp1.json()
    assert body1["status"] == "ok"
    assert body1["cron_pings_received"] == 1
    assert body1["last_cron_ping"]["ping_number"] == 1
    assert body1["last_cron_ping"]["method"] == "GET"
    assert body1["last_cron_ping"]["user_agent"] == "cron-job.org/1.0"
    assert body1["last_cron_ping"]["payload"] is None

    assert any(
        "CRONJOB RECEIVED (#1)" in rec.message and "cron-job.org/1.0" in rec.message
        for rec in caplog.records
    )

    resp2 = client.head("/health", headers={"User-Agent": "UptimeRobot/2.0"})
    assert resp2.status_code == 200
    assert any("CRONJOB RECEIVED (#2)" in rec.message and "method=HEAD" in rec.message for rec in caplog.records)


def test_post_and_query_health_displays_received_payload(client, caplog):
    caplog.set_level(logging.INFO, logger="cron.health")

    post_resp = client.post(
        "/health",
        json={"job": "nightly-sync", "result": "success"},
        headers={"User-Agent": "curl/8.7.1"},
    )
    assert post_resp.status_code == 200
    body = post_resp.json()
    assert body["cron_pings_received"] == 1
    assert body["last_cron_ping"]["method"] == "POST"
    assert body["last_cron_ping"]["payload"] == {"job": "nightly-sync", "result": "success"}

    assert any(
        "CRONJOB RECEIVED (#1)" in rec.message and "nightly-sync" in rec.message
        for rec in caplog.records
    )

    query_resp = client.get("/health?source=scheduler")
    assert query_resp.status_code == 200
    assert query_resp.json()["last_cron_ping"]["payload"] == {"source": "scheduler"}


def test_json_log_formatter_serializes_cron_extras():
    formatter = JsonLogFormatter()
    record = logging.LogRecord(
        name="cron.health",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="CRONJOB RECEIVED (#1)",
        args=(),
        exc_info=None,
    )
    record.ping_number = 1
    record.client_ip = "127.0.0.1"
    record.payload = {"ok": True}

    parsed = json.loads(formatter.format(record))
    assert parsed["message"] == "CRONJOB RECEIVED (#1)"
    assert parsed["ping_number"] == 1
    assert parsed["client_ip"] == "127.0.0.1"
    assert parsed["payload"] == {"ok": True}


def test_production_hides_docs_and_keeps_health_available(prod_client):
    assert prod_client.get("/health").status_code == 200
    assert prod_client.head("/health").status_code == 200
    assert prod_client.get("/docs").status_code == 404
    assert prod_client.get("/openapi.json").status_code == 404


def test_unhandled_exception_returns_safe_json():
    app = create_app(Settings(environment="production", docs_enabled=False))

    @app.get("/boom")
    def boom():
        raise RuntimeError("sensitive internal trace")

    with TestClient(app, raise_server_exceptions=False) as tc:
        resp = tc.get("/boom")
    assert resp.status_code == 500
    data = resp.json()
    assert data["detail"] == "Internal server error"
    assert data["request_id"]
    assert "sensitive" not in resp.text
