"""The userbot and the database check (0008.11c): red tests for this PR.

Each test names the rule it checks; they must fail on 885b339 before the fix.
"""

import asyncio
import socket
from typing import Any

import pytest
from aiohttp.test_utils import TestClient, TestServer

from tgplatform.runtime.userbot import __main__ as userbot_main
from tgplatform.shared.observability import heartbeat, probes


class _RefusedConnect:
    async def __aenter__(self) -> None:
        raise ConnectionRefusedError(111, "Connect call failed (refused)")

    async def __aexit__(self, *args: object) -> None:
        return None


class _RefusedEngine:
    def connect(self) -> _RefusedConnect:
        return _RefusedConnect()


async def test_db_ok_returns_false_when_the_connection_is_refused(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # asyncpg raises a plain OSError here, not a SQLAlchemyError; the check must still answer.
    monkeypatch.setattr(probes, "get_engine", lambda: _RefusedEngine())
    assert await probes.db_ok() is False


async def test_ready_is_503_after_a_good_minute_and_then_a_refused_database(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    refuse = {"on": False}

    class _Connect:
        async def __aenter__(self) -> _Connect:
            if refuse["on"]:
                raise ConnectionRefusedError(111, "refused")
            return self

        async def __aexit__(self, *args: object) -> None:
            return None

        async def execute(self, *args: Any) -> None:
            return None

    class _Engine:
        def connect(self) -> _Connect:
            return _Connect()

    monkeypatch.setattr(probes, "get_engine", lambda: _Engine())

    async def telegram() -> bool:
        return True

    state = probes.ReadyState()
    assert await probes.minute_checks(state, db_check=probes.db_ok, telegram_check=telegram)
    refuse["on"] = True
    assert not await probes.minute_checks(state, db_check=probes.db_ok, telegram_check=telegram)
    async with TestClient(TestServer(probes.make_app(state))) as client:
        response = await client.get("/ready")
        assert response.status == 503


async def test_userbot_first_signal_after_start_is_a_normal_ping(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sent: list[tuple[str, str]] = []

    async def fake_ping(key: str, slug: str, suffix: str = "", **_: object) -> bool:
        sent.append((slug, suffix))
        return True

    async def db() -> bool:
        await asyncio.sleep(0.01)  # a real round trip
        return True

    class _App:
        async def get_me(self) -> None:
            return None

    monkeypatch.setattr(heartbeat, "ping", fake_ping)
    monkeypatch.setattr(userbot_main, "ping", fake_ping)
    task = await userbot_main.start_userbot_heartbeat(
        _App(), probes.ReadyState(), key="KEY", slug="bot-userbot", db_check=db, interval_s=60
    )
    await asyncio.sleep(0.05)
    task.cancel()
    assert sent[0] == ("bot-userbot", "/start")
    assert sent[1] == ("bot-userbot", ""), f"the first signal after /start was {sent[1]!r}"


async def test_userbot_starts_with_a_busy_probe_port() -> None:
    busy = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    busy.bind(("127.0.0.1", 0))
    busy.listen(1)
    port = busy.getsockname()[1]
    try:
        runner = await userbot_main.start_userbot_probes(probes.ReadyState(), port)
    finally:
        busy.close()
    assert runner is None


async def test_heartbeat_loop_stops_on_cancel() -> None:
    async def ok() -> bool:
        return True

    task = asyncio.create_task(heartbeat.heartbeat_loop(None, "bot", on_tick=ok, interval_s=0))
    await asyncio.sleep(0.01)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
