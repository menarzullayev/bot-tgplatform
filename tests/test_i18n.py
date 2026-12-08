"""i18n testi — seed → kesh yuklash → t() fallback zanjiri + format."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.shared.i18n import load_catalog, seed_translations, t
from tgplatform.shared.i18n.locale import get_user_lang, set_user_lang
from tgplatform.shared.tenancy import TenantRepo


async def test_seed_and_translate(session: AsyncSession) -> None:
    seeded = await seed_translations(session)
    assert seeded > 0
    loaded = await load_catalog(session)
    assert loaded > 0

    # Haqiqiy tarjima (kalitning o'zi emas) va tillar farqi
    assert t("menu.title", "uz") != "menu.title"
    assert t("menu.title", "ru") != t("menu.title", "uz")
    assert t("menu.title", "tg") != "menu.title"

    # Noma'lum kalit → kalitning o'zi
    assert t("yoq.kalit", "uz") == "yoq.kalit"

    # Noma'lum til → DEFAULT_LANG (en) fallback
    assert t("menu.title", "zz") == t("menu.title", "en")

    # format parametr
    assert "Bob" in t("start.welcome", "en", name="Bob")


async def test_user_locale_roundtrip(session: AsyncSession) -> None:
    tenant = await TenantRepo(session).create_tenant(slug="loc", name="Loc", owner_telegram_id=1)
    assert await get_user_lang(session, tenant.id, 555) is None
    await set_user_lang(session, tenant.id, 555, "ru")
    await session.flush()
    assert await get_user_lang(session, tenant.id, 555) == "ru"
    # yangilash (upsert)
    await set_user_lang(session, tenant.id, 555, "tg")
    await session.flush()
    assert await get_user_lang(session, tenant.id, 555) == "tg"
