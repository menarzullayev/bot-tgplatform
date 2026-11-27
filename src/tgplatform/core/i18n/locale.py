"""Per-user til (UserLocale) — saqlash/o'qish. Fallback handlerda hal qilinadi."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.core.db.repository import BaseRepository
from tgplatform.core.i18n.models import UserLocale


class UserLocaleRepo(BaseRepository[UserLocale]):
    model = UserLocale


async def get_user_lang(session: AsyncSession, tenant_id: int, telegram_id: int) -> str | None:
    repo = UserLocaleRepo(session, tenant_id=tenant_id)
    rows = await repo.find(UserLocale.telegram_id == telegram_id, limit=1)
    return rows[0].lang if rows else None


async def set_user_lang(
    session: AsyncSession, tenant_id: int, telegram_id: int, lang: str
) -> None:
    repo = UserLocaleRepo(session, tenant_id=tenant_id)
    await repo.upsert(
        {"telegram_id": telegram_id, "lang": lang},
        index_elements=["telegram_id"],
        update_cols=["lang"],
    )
