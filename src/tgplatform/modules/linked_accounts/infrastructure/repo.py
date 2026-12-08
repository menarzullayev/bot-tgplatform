"""UserLinkedAccountRepo — owner bo'yicha CRUD, cheksiz account."""

from __future__ import annotations

import re
from dataclasses import dataclass

import sqlalchemy as sa

from tgplatform.modules.linked_accounts.infrastructure.models import LinkMethod, UserLinkedAccount
from tgplatform.modules.linked_accounts.infrastructure.sync import (
    mirror_account_to_disk,
    remove_account_from_disk,
)
from tgplatform.shared.db.repository import BaseRepository
from tgplatform.shared.tenancy.crypto import decrypt_secret, encrypt_secret

# Cheksiz — eski limit olib tashlandi (ROOT qarori 8/8).
MAX_ACCOUNTS_PER_USER: int | None = None


def mask_phone(phone: str | None) -> str | None:
    if not phone:
        return None
    digits = re.sub(r"\D", "", phone)
    if len(digits) < 7:
        return f"+{digits}"
    return f"+{digits[:3]} *** ** {digits[-2:]}"


def normalize_phone(phone: str) -> str:
    digits = re.sub(r"\D", "", phone.strip())
    return f"+{digits}" if digits else phone.strip()


@dataclass(frozen=True, slots=True)
class OwnerSummary:
    owner_telegram_id: int
    account_count: int


class UserLinkedAccountRepo(BaseRepository[UserLinkedAccount]):
    model = UserLinkedAccount
    tenant_scoped = False

    async def count_by_owner(self, owner_telegram_id: int) -> int:
        stmt = (
            sa.select(sa.func.count())
            .select_from(UserLinkedAccount)
            .where(UserLinkedAccount.owner_telegram_id == owner_telegram_id)
        )
        return int((await self.session.execute(stmt)).scalar_one() or 0)

    async def list_by_owner(self, owner_telegram_id: int) -> list[UserLinkedAccount]:
        stmt = (
            sa.select(UserLinkedAccount)
            .where(UserLinkedAccount.owner_telegram_id == owner_telegram_id)
            .order_by(UserLinkedAccount.created_at.desc())
        )
        return list((await self.session.execute(stmt)).scalars().all())

    async def list_all(
        self,
        *,
        owner_telegram_id: int | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[UserLinkedAccount]:
        stmt = sa.select(UserLinkedAccount).order_by(UserLinkedAccount.created_at.desc())
        if owner_telegram_id is not None:
            stmt = stmt.where(UserLinkedAccount.owner_telegram_id == owner_telegram_id)
        stmt = stmt.limit(limit).offset(offset)
        return list((await self.session.execute(stmt)).scalars().all())

    async def list_owner_summaries(self, *, limit: int = 50) -> list[OwnerSummary]:
        stmt = (
            sa.select(
                UserLinkedAccount.owner_telegram_id,
                sa.func.count().label("cnt"),
            )
            .group_by(UserLinkedAccount.owner_telegram_id)
            .order_by(sa.desc("cnt"))
            .limit(limit)
        )
        rows = (await self.session.execute(stmt)).all()
        return [OwnerSummary(owner_telegram_id=int(r[0]), account_count=int(r[1])) for r in rows]

    async def get_owned(self, account_id: int, owner_telegram_id: int) -> UserLinkedAccount | None:
        stmt = sa.select(UserLinkedAccount).where(
            UserLinkedAccount.id == account_id,
            UserLinkedAccount.owner_telegram_id == owner_telegram_id,
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def get_by_linked_id(
        self, owner_telegram_id: int, linked_telegram_id: int
    ) -> UserLinkedAccount | None:
        stmt = sa.select(UserLinkedAccount).where(
            UserLinkedAccount.owner_telegram_id == owner_telegram_id,
            UserLinkedAccount.linked_telegram_id == linked_telegram_id,
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def add_account(
        self,
        *,
        owner_telegram_id: int,
        linked_telegram_id: int,
        session_string: str,
        phone: str | None = None,
        username: str | None = None,
        first_name: str | None = None,
        label: str | None = None,
        link_method: LinkMethod = LinkMethod.QR,
        is_premium: bool = False,
        media_chat_id: int | None = None,
        media_chat_username: str | None = None,
    ) -> UserLinkedAccount:
        existing = await self.get_by_linked_id(owner_telegram_id, linked_telegram_id)
        enc = encrypt_secret(session_string)
        if existing is not None:
            existing.session_string_enc = enc
            existing.phone_masked = mask_phone(phone)
            existing.username = username
            existing.first_name = first_name
            existing.label = label or existing.label
            existing.link_method = link_method
            existing.is_premium = is_premium
            existing.is_active = True
            if media_chat_id is not None:
                existing.media_chat_id = media_chat_id
            if media_chat_username is not None:
                existing.media_chat_username = media_chat_username
            await self.session.flush()
            mirror_account_to_disk(existing, session_string=session_string, phone=phone)
            return existing

        row = await self.add(
            owner_telegram_id=owner_telegram_id,
            linked_telegram_id=linked_telegram_id,
            session_string_enc=enc,
            phone_masked=mask_phone(phone),
            username=username,
            first_name=first_name,
            label=label,
            link_method=link_method,
            is_premium=is_premium,
            media_chat_id=media_chat_id,
            media_chat_username=media_chat_username,
        )
        mirror_account_to_disk(row, session_string=session_string, phone=phone)
        return row

    async def delete_account_row(self, row: UserLinkedAccount) -> None:
        remove_account_from_disk(int(row.owner_telegram_id), int(row.linked_telegram_id))
        await self.session.delete(row)

    @staticmethod
    def reveal_session(account: UserLinkedAccount) -> str:
        return decrypt_secret(account.session_string_enc)
