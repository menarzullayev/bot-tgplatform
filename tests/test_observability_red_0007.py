"""Observability guards (decisions 0008.11c, 0008.76, 0007.16): red tests for this PR.

One file on purpose: each test names the rule it checks. They fail on origin/master first.
"""

import asyncio
import contextlib
import logging
import uuid
from collections.abc import Iterator
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any, cast

import pytest
import sentry_sdk
import structlog
from aiogram import Bot, Dispatcher
from aiogram.types import Chat, ErrorEvent, Message, Update, User
from aiohttp import web
from aiohttp.test_utils import make_mocked_request
from sentry_sdk import Transport
from sentry_sdk.envelope import Envelope

from tgplatform.shared.i18n import seed
from tgplatform.shared.observability import heartbeat, probes
from tgplatform.shared.observability.context_aiogram import HandlerLogContext, UpdateLogContext
from tgplatform.shared.observability.context_aiohttp import aiohttp_log_context
from tgplatform.shared.observability.context_asgi import RequestLogContext
from tgplatform.shared.observability.context_kurigram import log_context
from tgplatform.shared.observability.sentry import init_sentry

DSN = "https://public@o0.ingest.sentry.io/1"
stdlib_log = logging.getLogger("tgplatform.sentry_guard_test")


class _Capture(Transport):
    def __init__(self) -> None:
        super().__init__()
        self.envelopes: list[Envelope] = []

    def capture_envelope(self, envelope: Envelope) -> None:
        self.envelopes.append(envelope)


@pytest.fixture
def sentry_capture(monkeypatch: pytest.MonkeyPatch) -> Iterator[_Capture]:
    transport = _Capture()
    real_init = sentry_sdk.init

    def init_with_capture(**kwargs: Any) -> None:
        kwargs["transport"] = transport
        real_init(**kwargs)

    monkeypatch.setattr(sentry_sdk, "init", init_with_capture)
    assert init_sentry(DSN, "test") is True
    yield transport
    sentry_sdk.get_client().close()


def _handler(message_text: str, user_name: str, token: str) -> None:
    # The locals hold the private values; sentry-sdk 3 used to send them with the frame.
    if message_text and user_name and token:
        raise ValueError("handler failed")


def test_sentry_logged_error_sends_one_clean_event(sentry_capture: _Capture) -> None:
    text = f"private-message-{uuid.uuid4().hex}"
    name = f"user-name-{uuid.uuid4().hex}"
    token = f"{uuid.uuid4().int % 10**9}:{uuid.uuid4().hex}"
    try:
        _handler(text, name, token)
    except ValueError:
        stdlib_log.exception("handler_failed")
    sentry_sdk.flush(timeout=5)
    events = [
        item for env in sentry_capture.envelopes for item in env.items if item.type == "event"
    ]
    assert len(events) == 1, f"expected exactly one event, got {len(events)}"
    data = b"".join(env.serialize() for env in sentry_capture.envelopes).decode("utf-8", "replace")
    assert "ValueError" in data
    for value in (text, name, token):
        assert value not in data


async def test_aiogram_error_keeps_the_context() -> None:
    dp = Dispatcher()
    dp.update.outer_middleware(UpdateLogContext())
    dp.message.middleware(HandlerLogContext())
    seen: dict[int, dict[str, Any]] = {}

    async def fails(message: Message) -> None:
        raise ValueError("boom")

    async def on_error(event: ErrorEvent) -> bool:
        seen[event.update.update_id] = dict(structlog.contextvars.get_contextvars())
        return True

    dp.message.register(fails)
    dp.errors.register(on_error)
    message = Message(
        message_id=1,
        date=datetime.fromtimestamp(0, tz=UTC),
        chat=Chat(id=-1, type="private"),
        from_user=User(id=1001, is_bot=False, first_name="A"),
        text="t",
    )
    bot = Bot("123456:" + "A" * 35)
    await dp.feed_update(bot, Update(update_id=1, message=message))
    await bot.session.close()
    assert seen[1]["user_id"] == 1001
    structlog.contextvars.clear_contextvars()


async def test_kurigram_error_keeps_the_handler_context() -> None:
    structlog.contextvars.clear_contextvars()

    @log_context
    async def fails(client: object, update: object) -> None:
        raise ValueError("boom")

    with contextlib.suppress(ValueError):
        await fails(None, None)
    assert "fails" in structlog.contextvars.get_contextvars()["handler"]
    structlog.contextvars.clear_contextvars()


async def test_asgi_error_keeps_the_request_context() -> None:
    structlog.contextvars.clear_contextvars()

    async def app(scope: Any, receive: Any, send: Any) -> None:
        raise ValueError("boom")

    scope = {"type": "http", "method": "GET", "path": "/x", "headers": [(b"x-request-id", b"r1")]}
    with pytest.raises(ValueError, match="boom"):
        await RequestLogContext(app)(scope, cast(Any, None), cast(Any, None))
    assert structlog.contextvars.get_contextvars()["request_id"] == "r1"
    structlog.contextvars.clear_contextvars()


async def test_aiohttp_error_keeps_the_request_context() -> None:
    structlog.contextvars.clear_contextvars()

    async def boom(request: web.Request) -> web.StreamResponse:
        raise RuntimeError("boom")

    request = make_mocked_request("GET", "/x", headers={"X-Request-ID": "r1"})
    with pytest.raises(RuntimeError, match="boom"):
        await aiohttp_log_context(request, boom)
    assert structlog.contextvars.get_contextvars()["request_id"] == "r1"
    structlog.contextvars.clear_contextvars()


def test_fluent_argument_limit_is_lifted() -> None:
    from fluent.runtime import FluentBundle, FluentResource

    assert seed is not None  # importing the module applies the limit
    bundle = FluentBundle(["uz"], use_isolating=False)
    bundle.add_resource(FluentResource("long-value = { $value }"))
    value = "a" * 6000
    message = bundle.get_message("long-value")
    assert message is not None and message.value is not None
    rendered, errors = bundle.format_pattern(message.value, {"value": value})
    assert not errors
    assert rendered == value


async def test_heartbeat_reports_fail_when_not_ready_and_ok_when_ready(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sent: list[str] = []

    async def fake_ping(key: str, slug: str, suffix: str = "", **_: object) -> bool:
        sent.append(suffix)
        return True

    monkeypatch.setattr(heartbeat, "ping", fake_ping)
    answers = iter([True, False, True])

    async def on_tick() -> bool:
        return next(answers)

    task = asyncio.create_task(
        heartbeat.heartbeat_loop("KEY", "bot", on_tick=on_tick, interval_s=0.001)
    )
    await asyncio.sleep(0.05)
    task.cancel()
    assert sent[:3] == ["", "/fail", ""]


async def test_keyless_heartbeat_still_checks_readiness_and_sends_nothing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sent: list[str] = []
    checks: list[int] = []

    async def fake_ping(key: str, slug: str, suffix: str = "", **_: object) -> bool:
        sent.append(suffix)
        return True

    async def is_ready() -> bool:
        checks.append(1)
        return True

    monkeypatch.setattr(heartbeat, "ping", fake_ping)
    task = asyncio.create_task(
        heartbeat.heartbeat_loop(None, "bot", on_tick=is_ready, interval_s=0.001)
    )
    await asyncio.sleep(0.05)
    task.cancel()
    assert len(checks) >= 2
    assert sent == []


async def test_a_hung_database_check_times_out(monkeypatch: pytest.MonkeyPatch) -> None:
    class HungConnect:
        async def __aenter__(self) -> None:
            await asyncio.sleep(3600)

        async def __aexit__(self, *args: object) -> None:
            return None

    engine = SimpleNamespace(connect=lambda: HungConnect())
    monkeypatch.setattr(probes, "get_engine", lambda: engine)
    assert await asyncio.wait_for(probes.db_ok(), timeout=5) is False


async def test_a_hung_telegram_check_times_out(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(probes, "TELEGRAM_TIMEOUT_S", 0.05)

    class HungBot:
        def __init__(self, token: str) -> None:
            self.session = SimpleNamespace(close=_noop)

        async def get_me(self) -> None:
            await asyncio.sleep(3600)

    async def _noop() -> None:
        return None

    monkeypatch.setattr(probes, "Bot", HungBot)
    assert await asyncio.wait_for(probes.telegram_check("123456:TOKEN")(), timeout=5) is False


async def test_first_ping_after_start_is_not_fail_when_the_checks_pass(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The first tick runs the checks before it pings, so the first ping is never /fail.

    On master the checks task and the heartbeat started together: the first tick read the state
    before any check had finished, and said /fail (red on 7c3b3b4).
    """
    sent: list[str] = []

    async def fake_ping(key: str, slug: str, suffix: str = "", **_: object) -> bool:
        sent.append(suffix)
        return True

    async def ok() -> bool:
        await asyncio.sleep(0.01)  # a real round trip
        return True

    monkeypatch.setattr(heartbeat, "ping", fake_ping)
    state = probes.ReadyState()

    async def tick() -> bool:
        return await probes.minute_checks(state, db_check=ok, telegram_check=ok)

    beat = asyncio.create_task(heartbeat.heartbeat_loop("KEY", "bot", on_tick=tick, interval_s=60))
    await asyncio.sleep(0.05)
    beat.cancel()
    assert sent, "no ping was sent"
    assert sent[0] == "", f"the first ping was {sent[0]!r}"
