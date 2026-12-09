"""Process entry points: probes, heartbeat and logging are wired as 0008.22 / 0008.11 require."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Awaitable, Callable, Iterator
from contextlib import asynccontextmanager
from typing import Any

import pytest
from fastapi import FastAPI

from tgplatform.shared.config import get_settings
from tgplatform.shared.db.session import init_engine
from tgplatform.shared.observability import probes


@pytest.fixture
def settings_env(monkeypatch: pytest.MonkeyPatch) -> Iterator[Callable[..., None]]:
    """Sets env for one test and clears the settings cache around it."""

    def apply(**env: str) -> None:
        for key, value in env.items():
            monkeypatch.setenv(key.upper(), value)
        get_settings.cache_clear()

    yield apply
    get_settings.cache_clear()


async def _forever(*_args: Any, **_kwargs: Any) -> None:
    await asyncio.Event().wait()


def _recorder() -> tuple[list[tuple[Any, ...]], Callable[..., Awaitable[bool]]]:
    calls: list[tuple[Any, ...]] = []

    async def ping(*args: Any, **_kwargs: Any) -> bool:
        calls.append(args)
        return True

    return calls, ping


async def test_run_checks_writes_state_and_stops_on_cancel() -> None:
    state = probes.ReadyState()

    async def db() -> bool:
        return True

    async def tg() -> bool:
        return True

    task = asyncio.create_task(
        probes.run_checks(state, db_check=db, telegram_check=tg, interval_s=0)
    )
    for _ in range(50):
        if state.db_ok and state.last_telegram_ok is not None:
            break
        await asyncio.sleep(0)
    task.cancel()
    assert state.db_ok is True
    assert state.last_telegram_ok is not None


async def test_db_ok_and_telegram_check_without_token() -> None:
    init_engine("sqlite+aiosqlite:///:memory:")
    assert await probes.db_ok() is True
    assert await probes.telegram_check("")() is False


async def test_probe_server_binds_loopback_and_cleans_up() -> None:
    runner = await probes.start_probe_server(probes.ReadyState(), 0)
    await runner.cleanup()


async def test_bot_polling_pings_start_and_fail(
    monkeypatch: pytest.MonkeyPatch, settings_env: Callable[..., None]
) -> None:
    from tgplatform.presentation.bot import __main__ as bot_main

    settings_env(probe_port="0", hc_ping_key="KEY", hc_slug="bot")
    calls, ping = _recorder()
    monkeypatch.setattr(bot_main, "ping", ping)
    monkeypatch.setattr(bot_main, "heartbeat_loop", _forever)
    monkeypatch.setattr(bot_main, "minute_checks", _forever)

    class Boom:
        async def start_polling(self) -> None:
            raise RuntimeError("boom")

    import tgplatform.presentation.bot.application as application

    monkeypatch.setattr(application, "BotApplication", Boom)
    with pytest.raises(RuntimeError):
        await bot_main._run_polling()
    assert calls == [("KEY", "bot", "/start"), ("KEY", "bot", "/fail")]


async def test_bot_polling_without_heartbeat_has_no_pings(
    monkeypatch: pytest.MonkeyPatch, settings_env: Callable[..., None]
) -> None:
    from tgplatform.presentation.bot import __main__ as bot_main

    settings_env(probe_port="0", hc_ping_key="", hc_slug="")
    calls, ping = _recorder()
    monkeypatch.setattr(bot_main, "ping", ping)
    monkeypatch.setattr(bot_main, "minute_checks", _forever)

    class Done:
        async def start_polling(self) -> None:
            return None

    import tgplatform.presentation.bot.application as application

    monkeypatch.setattr(application, "BotApplication", Done)
    await bot_main._run_polling()
    assert calls == []


def test_bot_main_configures_logging_and_sentry(
    monkeypatch: pytest.MonkeyPatch, settings_env: Callable[..., None]
) -> None:
    import tgplatform.presentation.bot.dev_reload as dev_reload
    from tgplatform.presentation.bot import __main__ as bot_main

    settings_env(log_level="WARNING", sentry_dsn="", sentry_environment="test")
    seen: dict[str, Any] = {}
    monkeypatch.setattr(bot_main, "configure_logging", lambda level, **_: seen.update(level=level))
    monkeypatch.setattr(
        bot_main, "init_sentry", lambda dsn, env: seen.update(sentry=(dsn, env)) or False
    )
    monkeypatch.setattr(dev_reload, "maybe_run_with_reload", lambda fn: seen.update(run=fn))
    monkeypatch.setattr(bot_main, "_run_polling_sync", lambda: None)
    bot_main.main()
    assert seen["level"] == "WARNING"
    assert seen["sentry"] == ("", "test")
    assert seen["run"] is bot_main._run_polling_sync


def test_userbot_main_configures_logging_and_sentry(
    monkeypatch: pytest.MonkeyPatch, settings_env: Callable[..., None]
) -> None:
    import tgplatform.runtime.userbot.__main__ as userbot_main

    settings_env(log_level="INFO")
    seen: dict[str, Any] = {}
    monkeypatch.setattr(
        userbot_main, "configure_logging", lambda level, **_: seen.update(level=level)
    )
    monkeypatch.setattr(userbot_main, "init_sentry", lambda dsn, env: seen.update(sentry=dsn))

    def fake_run(coro: Any) -> None:
        seen["ran"] = True
        coro.close()

    monkeypatch.setattr(asyncio, "run", fake_run)
    userbot_main.main()
    assert seen == {"level": "INFO", "sentry": "", "ran": True}


async def test_api_lifespan_starts_probes_and_stops_them(
    monkeypatch: pytest.MonkeyPatch, settings_env: Callable[..., None]
) -> None:
    import tgplatform.presentation.api.main as api_main

    settings_env(probe_port="0", master_bot_token="")
    events: list[str] = []

    @asynccontextmanager
    async def inner(_app: FastAPI) -> AsyncIterator[None]:
        events.append("app-up")
        yield
        events.append("app-down")

    monkeypatch.setattr(api_main, "_app_lifespan", inner)
    monkeypatch.setattr(api_main, "minute_checks", _forever)
    async with api_main.lifespan(FastAPI()):
        events.append("serving")
    assert events == ["app-up", "serving", "app-down"]


def test_api_factory_configures_logging(
    monkeypatch: pytest.MonkeyPatch, settings_env: Callable[..., None]
) -> None:
    import tgplatform.presentation.api.main as api_main

    settings_env(log_level="DEBUG", sentry_dsn="")
    seen: dict[str, Any] = {}
    monkeypatch.setattr(api_main, "configure_logging", lambda level, **_: seen.update(level=level))
    monkeypatch.setattr(api_main, "init_sentry", lambda dsn, env: seen.update(dsn=dsn) or False)
    app = api_main.create_app()
    assert isinstance(app, FastAPI)
    assert seen == {"level": "DEBUG", "dsn": ""}


async def test_userbot_check_uses_get_me_and_reports_errors() -> None:
    import tgplatform.runtime.userbot.__main__ as userbot_main

    class Ok:
        async def get_me(self) -> None:
            return None

    class Down:
        async def get_me(self) -> None:
            raise ConnectionError("no route")

    assert await userbot_main._userbot_check(Ok())() is True
    assert await userbot_main._userbot_check(Down())() is False
