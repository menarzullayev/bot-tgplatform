"""Yagona konfiguratsiya — 3x takrorlangan config.py o'rniga (pydantic-settings)."""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ─── Database (DB-agnostik) ───
    #: Manba: faqat ``DATABASE_URL`` (.env). Default — dev fallback; prod'da .env majburiy.
    database_url: str = Field(
        default="sqlite+aiosqlite:///./data/tgplatform.db",
        description=(
            "SQLAlchemy async URL (.env: DATABASE_URL). Kod boshqa joyda path hardcode qilmaydi."
        ),
    )

    # ─── Security ───
    secret_encryption_key: str = Field(default="", description="Fernet key for tenant secrets.")
    jwt_secret: str = Field(
        default="dev-insecure-change-me-0123456789abcdef",  # >=32 bayt (dev fallback)
        description="JWT signing secret (prod'da .env orqali kuchli qiymat).",
    )

    # ─── Telegram ───
    api_id: int = 0
    api_hash: str = ""
    #: Dev bootstrap: reset-db --bootstrap uchun (DB bo'sh bo'lganda botni tiklash).
    master_bot_token: str = ""
    master_bot_username: str = ""

    # ─── AI ───
    anthropic_api_key: str = ""
    ai_model: str = "claude-sonnet-4-6"
    ai_model_light: str = "claude-haiku-4-5-20251001"

    # ─── Runtime ───
    env: Literal["dev", "prod"] = "dev"
    log_level: str = "INFO"
    #: "json" everywhere; "console" only for local runs (0008.78). Validated in configure_logging.
    log_format: str = "json"
    #: Sentry DSN (.env: SENTRY_DSN). Bo'sh bo'lsa Sentry o'chiq.
    sentry_dsn: str = ""
    sentry_environment: str = "dev"
    #: Healthchecks ping kaliti va slug (.env: HC_PING_KEY, HC_SLUG). Bo'sh bo'lsa heartbeat o'chiq.
    hc_ping_key: str = ""
    hc_slug: str = ""
    #: /health /ready /metrics porti — faqat 127.0.0.1 da (0008.22). 0 — o'chiq.
    probe_port: int = 8081
    #: Diagnostika: har Telegram update'ining xom JSON'ini data/last_update.json ga yozadi.
    debug_capture: bool = False
    #: Dev: ``src/tgplatform`` o'zgarganda bot/API process avtomatik restart (prod'da e'tiborsiz).
    bot_dev_reload: bool = Field(
        default=True,
        description="ENV=dev: kod o'zgarganda bot avtomatik qayta ishga tushadi.",
    )

    #: Mini App bazaviy URL — tenant slug qo'shiladi: ``{webapp_base_url}/{slug}``.
    webapp_base_url: str = Field(
        default="https://app.tgplatform.local",
        description="WebApp base; per-tenant URL = base/slug yoki settings.webapp_url_override.",
    )

    #: Dev: userbot session_string'larni ``data/userbots/*.session.txt`` ga plaintext saqlash.
    userbot_store_plaintext: bool = Field(
        default=True,
        description="True bo'lsa login paytida session data/userbots/ ga shifrlanmasdan yoziladi.",
    )

    #: Platform ROOT adminlar (vergul bilan Telegram ID).
    root_telegram_ids: str = Field(
        default="",
        description="ROOT admin telegram_id ro'yxati (session export, platform setup).",
    )

    #: Private chat message effect (Bot API 7.4+) — til tanlash / tanlangan payt.
    lang_picker_message_effect_id: str = Field(
        default="5104841245755180586",
        description="sendRichMessage: til picker effekt ID (🔥 default; emoji yoki allowlist ID).",
    )
    lang_selected_message_effect_id: str = Field(
        default="5046509860389126442",
        description="sendRichMessage: til tanlanganda effekt ID (🎉 default; faqat yangi xabar).",
    )

    #: Bot update yetkazish: polling (dev) yoki webhook (API + tunnel/prod).
    bot_update_mode: Literal["polling", "webhook"] = Field(
        default="polling",
        description=(
            "polling — python -m tgplatform.presentation.bot; webhook — API server + setWebhook."
        ),
    )
    #: Webhook bazaviy URL (bo'sh bo'lsa webapp_base_url ishlatiladi).
    webhook_base_url: str = Field(
        default="",
        description="Masalan https://app.bugvector.uz — setWebhook uchun.",
    )
    webhook_path_prefix: str = Field(
        default="/telegram/webhook",
        description="Webhook path prefiksi; to'liq URL = base + prefix + /{bot_id}.",
    )
    webhook_secret: str = Field(
        default="",
        description="setWebhook secret_token va X-Telegram-Bot-Api-Secret-Token tekshiruvi.",
    )

    def webhook_base(self) -> str:
        raw = self.webhook_base_url.strip() or self.webapp_base_url.strip()
        return raw.rstrip("/")

    def webhook_url_for(self, bot_id: int) -> str:
        prefix = self.webhook_path_prefix.rstrip("/")
        return f"{self.webhook_base()}{prefix}/{bot_id}"

    @property
    def is_webhook_mode(self) -> bool:
        return self.bot_update_mode == "webhook"

    @property
    def is_polling_mode(self) -> bool:
        return self.bot_update_mode == "polling"

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")

    @property
    def is_postgres(self) -> bool:
        return self.database_url.startswith("postgresql")

    @property
    def is_mysql(self) -> bool:
        return self.database_url.startswith("mysql")


@lru_cache
def get_settings() -> Settings:
    return Settings()
