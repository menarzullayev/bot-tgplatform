"""Tenancy repolari: TenantRepo (platforma-darajada) + TenantBotRepo (scoped, shifrli)."""

from __future__ import annotations

import sqlalchemy as sa

from tgplatform.shared.db.repository import BaseRepository
from tgplatform.shared.tenancy.context import UserRole
from tgplatform.shared.tenancy.crypto import decrypt_secret, encrypt_secret
from tgplatform.shared.tenancy.models import BotKind, Tenant, TenantBot, TenantUser


class TenantRepo(BaseRepository[Tenant]):
    """Platforma-darajadagi repo — tenant_scoped EMAS (tenantlarning o'zini boshqaradi)."""

    model = Tenant
    tenant_scoped = False

    async def get_by_slug(self, slug: str) -> Tenant | None:
        stmt = sa.select(Tenant).where(Tenant.slug == slug)
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def create_tenant(
        self, *, slug: str, name: str, owner_telegram_id: int, owner_username: str | None = None
    ) -> Tenant:
        tenant = Tenant(slug=slug, name=name)
        self.session.add(tenant)
        await self.session.flush()  # tenant.id kerak
        self.session.add(
            TenantUser(
                tenant_id=tenant.id,
                telegram_id=owner_telegram_id,
                username=owner_username,
                role=UserRole.OWNER,
            )
        )
        await self.session.flush()
        return tenant


class TenantBotRepo(BaseRepository[TenantBot]):
    """Tenant-scoped; sirlar (token/session) shifrlanib saqlanadi."""

    model = TenantBot

    async def add_bot(
        self,
        *,
        kind: BotKind,
        bot_token: str | None = None,
        session_string: str | None = None,
        business_connection_id: str | None = None,
        bot_user_id: int | None = None,
    ) -> TenantBot:
        return await self.add(
            kind=kind,
            bot_token_enc=encrypt_secret(bot_token) if bot_token else None,
            session_string_enc=encrypt_secret(session_string) if session_string else None,
            business_connection_id=business_connection_id,
            bot_user_id=bot_user_id,
        )

    @staticmethod
    def reveal_token(bot: TenantBot) -> str | None:
        return decrypt_secret(bot.bot_token_enc) if bot.bot_token_enc else None

    @staticmethod
    def reveal_session(bot: TenantBot) -> str | None:
        return decrypt_secret(bot.session_string_enc) if bot.session_string_enc else None
