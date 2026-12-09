"""Operational surface (0008.22): JSON logs, Sentry scrubbing, probes on 127.0.0.1, heartbeat."""

from __future__ import annotations

import json
import logging
from typing import Any

import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

from tgplatform.shared.observability import heartbeat, probes, sentry
from tgplatform.shared.observability.logging import configure_logging

FAKE_TOKEN = "123456789:" + "A" * 35


def test_logs_are_json_and_include_stdlib_records(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging("INFO")
    logging.getLogger("tgplatform.test").info("hello_event")
    lines = [ln for ln in capsys.readouterr().out.splitlines() if ln.strip()]
    record = json.loads(lines[-1])
    assert record["event"] == "hello_event"
    assert record["level"] == "info"
    assert record["logger"] == "tgplatform.test"


def test_sentry_scrubs_tokens_and_drops_log_params() -> None:
    event: dict[str, Any] = {
        "logentry": {"message": f"bad token {FAKE_TOKEN}", "params": [1808327630]},
        "exception": {"values": [{"value": f"boom {FAKE_TOKEN}"}]},
    }
    out = sentry.before_send(event, {})
    assert FAKE_TOKEN not in out["logentry"]["message"]
    assert out["logentry"]["params"] == []
    assert FAKE_TOKEN not in out["exception"]["values"][0]["value"]


def test_sentry_disabled_without_dsn() -> None:
    assert sentry.init_sentry("", "dev") is False


def test_ready_state_requires_db_and_recent_telegram() -> None:
    state = probes.ReadyState()
    assert state.check(now=1000.0) == (False, ["db", "telegram"])
    state.db_ok = True
    state.mark_telegram_ok(now=1000.0)
    assert state.check(now=1000.0 + probes.READY_MAX_AGE_S) == (True, [])
    assert state.check(now=1000.0 + probes.READY_MAX_AGE_S + 1) == (False, ["telegram"])


async def test_probe_endpoints_respond_on_the_app() -> None:
    state = probes.ReadyState()
    async with TestClient(TestServer(probes.make_app(state))) as client:
        assert (await client.get("/health")).status == 200
        assert (await client.get("/ready")).status == 503
        state.db_ok = True
        state.mark_telegram_ok()
        ready = await client.get("/ready")
        assert ready.status == 200
        assert (await ready.json()) == {"ready": True, "failing": []}
        metrics = await client.get("/metrics")
        assert metrics.status == 200
        assert "tgplatform_ready" in await metrics.text()


async def test_heartbeat_ping_hits_create_and_suffix() -> None:
    seen: list[str] = []

    async def handler(request: web.Request) -> web.Response:
        seen.append(request.path_qs)
        return web.Response(text="OK")

    app = web.Application()
    app.router.add_get("/{tail:.*}", handler)
    async with TestServer(app) as server:
        base = f"http://127.0.0.1:{server.port}"
        assert await heartbeat.ping("KEY", "bot", "/start", base=base) is True
        assert await heartbeat.ping("KEY", "bot", base=base) is True
    assert seen == ["/KEY/bot/start?create=1", "/KEY/bot?create=1"]


async def test_heartbeat_is_off_without_key_and_never_raises() -> None:
    assert await heartbeat.ping("", "bot") is False
    assert await heartbeat.ping("KEY", "bot", base="http://127.0.0.1:9") is False


def test_ping_url_format() -> None:
    assert heartbeat.ping_url("K", "s", "/fail") == "https://hc-ping.com/K/s/fail?create=1"
