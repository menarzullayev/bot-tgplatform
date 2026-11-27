"""Dev auto-reload — faqat ENV=dev."""

from tgplatform.bot.dev_reload import maybe_run_with_reload, uvicorn_reload_enabled


def test_uvicorn_reload_only_in_dev(monkeypatch) -> None:
    monkeypatch.setenv("ENV", "prod")
    monkeypatch.setenv("BOT_DEV_RELOAD", "1")
    from tgplatform.core.config import get_settings

    get_settings.cache_clear()
    assert uvicorn_reload_enabled() is False


def test_uvicorn_reload_respects_bot_dev_reload(monkeypatch) -> None:
    monkeypatch.setenv("ENV", "dev")
    monkeypatch.setenv("BOT_DEV_RELOAD", "0")
    from tgplatform.core.config import get_settings

    get_settings.cache_clear()
    assert uvicorn_reload_enabled() is False
