"""Webhook URL va rejim sozlamalari."""

from tgplatform.core.config import Settings


def test_webhook_url_for_bot_id() -> None:
    s = Settings(
        bot_update_mode="webhook",
        webapp_base_url="https://app.bugvector.uz",
        webhook_path_prefix="/telegram/webhook",
    )
    assert s.webhook_url_for(8989776383) == (
        "https://app.bugvector.uz/telegram/webhook/8989776383"
    )


def test_webhook_base_override() -> None:
    s = Settings(
        webhook_base_url="https://hooks.example.com",
        webapp_base_url="https://app.bugvector.uz",
    )
    assert s.webhook_base() == "https://hooks.example.com"


def test_default_polling_mode() -> None:
    s = Settings()
    assert s.is_polling_mode is True
    assert s.is_webhook_mode is False
