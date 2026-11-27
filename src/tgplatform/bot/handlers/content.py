"""RichText post buyrug'i — ``content.PostRepo`` dan post olib kanalga yuborish.

Buyruq: ``/post <post_id>`` — DB'dagi :class:`~tgplatform.core.models.content.Post`
ni o'qiydi va uning ``PostTarget`` lari bo'yicha bog'langan kanallarga aiogram
orqali yuboradi (``body_text`` + ``entities`` + ``parse_mode``). Yuborilgach har
bir ``PostTarget.sent_message_id`` / ``sent_at`` yangilanadi va post holati
``PUBLISHED`` ga o'tadi.

``entities`` DB'da xom JSON (``list[dict]``) saqlanadi; bu yerda aiogram
:class:`MessageEntity` ga validatsiya qilinadi. ``entities`` berilganda
``parse_mode`` ataylab ``None`` uzatiladi (Telegram ikkalasini birga qabul
qilmaydi).

10.1 "Rich Messages" (kengaytirilgan formatlash) kerak bo'lsa
``core.raw_api.telegram.call_raw`` orqali raw ``messages.sendMessage`` ishlatish
mumkin — hozircha aiogram yetarli (TODO).

Import paytida tarmoq/DB chaqiruvi YO'Q.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence
from datetime import UTC, datetime

from aiogram import Bot, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message, MessageEntity

from tgplatform.core.db.session import session_scope
from tgplatform.core.models.content import (
    Channel,
    ChannelRepo,
    Post,
    PostRepo,
    PostStatus,
    PostTarget,
    PostTargetRepo,
)
from tgplatform.core.tenancy import TenantContext

__all__ = ["router"]

_log = logging.getLogger(__name__)
router = Router(name="content")


def _to_entities(raw: Sequence[object]) -> list[MessageEntity] | None:
    """Xom JSON entity'larni aiogram :class:`MessageEntity` ro'yxatiga aylantiradi.

    Bo'sh yoki yaroqsiz bo'lsa ``None`` qaytadi (parse_mode'ga tushish uchun).
    """
    entities: list[MessageEntity] = [
        MessageEntity.model_validate(item) for item in raw if isinstance(item, dict)
    ]
    return entities or None


@router.message(Command("post"))
async def handle_post(
    message: Message,
    command: CommandObject,
    bot: Bot,
    tenant: TenantContext,
) -> None:
    """``/post <post_id>`` — postni bog'langan kanallarga yuboradi.

    ``bot`` va ``tenant`` aiogram DI / ``TenantMiddleware`` orqali inject qilinadi.
    """
    raw_arg = (command.args or "").strip()
    try:
        post_id = int(raw_arg)
    except ValueError:
        await message.answer("Foydalanish: /post <post_id>")
        return

    async with session_scope() as session:
        post_repo = PostRepo(session, tenant_id=tenant.tenant_id)
        post: Post | None = await post_repo.get(post_id)
        if post is None:
            await message.answer("Post topilmadi.")
            return

        target_repo = PostTargetRepo(session, tenant_id=tenant.tenant_id)
        channel_repo = ChannelRepo(session, tenant_id=tenant.tenant_id)
        targets: Sequence[PostTarget] = await target_repo.for_post(post.id)
        if not targets:
            await message.answer("Bu post uchun maqsad kanal yo'q.")
            return

        entities = _to_entities(post.entities)
        sent_count = 0
        failed = 0
        for target in targets:
            channel: Channel | None = await channel_repo.get(target.channel_id)
            if channel is None or not channel.is_active:
                failed += 1
                continue
            try:
                sent = await bot.send_message(
                    chat_id=channel.chat_id,
                    text=post.body_text,
                    entities=entities,
                    # entities berilsa parse_mode None — aks holda saqlangan rejim.
                    parse_mode=None if entities else post.parse_mode,
                )
            except Exception:  # bitta kanal xatosi boshqasini to'xtatmaydi
                _log.warning(
                    "send_message failed for channel %s", target.channel_id, exc_info=True
                )
                failed += 1
                continue
            target.sent_message_id = sent.message_id
            target.sent_at = datetime.now(UTC)
            sent_count += 1

        post.status = PostStatus.PUBLISHED if sent_count else PostStatus.FAILED

    await message.answer(f"Yuborildi: {sent_count} kanal, xato: {failed}.")
