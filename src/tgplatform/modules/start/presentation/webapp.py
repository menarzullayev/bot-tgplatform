"""Mini App URL — slug-based + tenant override."""

from __future__ import annotations

from typing import Any

from tgplatform.shared.config import get_settings


def is_valid_telegram_webapp_url(url: str) -> bool:
    """Telegram Mini App faqat HTTPS URL qabul qiladi."""
    return url.strip().lower().startswith("https://")


def resolve_webapp_url(*, tenant_slug: str, settings: dict[str, Any]) -> str:
    """``{WEBAPP_BASE_URL}/app/{slug}`` yoki ``settings.webapp_url_override``."""
    override = settings.get("webapp_url_override")
    if isinstance(override, str) and override.strip():
        return override.strip().rstrip("/")
    base = get_settings().webapp_base_url.rstrip("/")
    slug = tenant_slug.strip().strip("/")
    return f"{base}/app/{slug}"
