"""Dev auto-reload — faqat ENV=dev."""

import pytest

from tgplatform.presentation.bot.dev_reload import uvicorn_reload_enabled


def test_uvicorn_reload_only_in_dev(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENV", "prod")
    monkeypatch.setenv("BOT_DEV_RELOAD", "1")
    from tgplatform.shared.config import get_settings

    get_settings.cache_clear()
    assert uvicorn_reload_enabled() is False


def test_uvicorn_reload_respects_bot_dev_reload(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENV", "dev")
    monkeypatch.setenv("BOT_DEV_RELOAD", "0")
    from tgplatform.shared.config import get_settings

    get_settings.cache_clear()
    assert uvicorn_reload_enabled() is False
