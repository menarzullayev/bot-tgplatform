"""Telegram Business handlerlari — business_connection + business_message.

Oqim:
    * ``business_connection`` -> ulanish yoqilgan/o'chirilganini acknowledge qiladi
      (``business_connection_id`` -> tenant bog'lash onboarding bosqichida
      ``TenantBot`` da saqlanadi — TODO).
    * ``business_message`` -> mijoz xabariga AI bilan **grounded** javob:
        1. kiruvchi matnni guardrail orqali tekshirish;
        2. suhbat tarixini (``MessageRepo``) yig'ish;
        3. ``AIClient.generate`` bilan javob olish (persona + faktlar grounding);
        4. javobni guardrail + ``needs_escalation`` orqali tekshirish;
        5. xavfsiz bo'lsa mijozga yuborish, aks holda eskalatsiya (handoff).

AI javobini mijoz nomidan yuborish uchun
``bot.send_message(..., business_connection_id=...)`` ishlatiladi.

Reuse: ``aibot/main.py`` (history -> llm -> guardrails -> escalate oqimi) —
global state'siz, tenant-scoped, async holatda qayta yozildi.

Import paytida AI/Telegram/DB chaqiruvi YO'Q — ``AIClient`` lazy (birinchi
``generate`` da ulanadi), barcha I/O handler ichida.
"""

from __future__ import annotations

from functools import lru_cache

from aiogram import Bot, Router
from aiogram.types import BusinessConnection, Message
from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.modules.ai.domain import guardrails
from tgplatform.modules.ai.infrastructure.client import AIClient
from tgplatform.shared.config import get_settings
from tgplatform.shared.db.session import session_scope
from tgplatform.shared.models.conversation import (
    Conversation,
    ConversationRepo,
    EscalationRepo,
    MessageRepo,
    MessageRole,
)
from tgplatform.shared.tenancy import TenantContext

__all__ = ["build_ai_client", "router"]

router = Router(name="business")

# Suhbat tarixidan modelga uzatiladigan oxirgi xabarlar soni.
_HISTORY_LIMIT: int = 12

# Grounded javob uchun default persona (tenant settings'dan kelishi mumkin — TODO).
_DEFAULT_PERSONA: str = (
    "Sen biznes-akkaunt nomidan yozadigan xushmuomala yordamchisan. Qisqa, "
    "aniq va do'stona javob ber. Faqat berilgan FAKTLAR doirasida gapir — "
    "ma'lumot yetmasa yoki pul/shaxsiy ma'lumot so'ralsa, javob oxiriga "
    f"{guardrails.ESCALATE_MARKER} belgisini qo'shib, operatorga yo'naltirilishini bildir."
)

_ESCALATION_NOTICE: str = "Rahmat! So'rovingiz operatorga yuborildi — tez orada javob beramiz."


@lru_cache
def build_ai_client() -> AIClient:
    """Settings'dan :class:`AIClient` quradi (jarayon bo'yicha keshlangan, lazy).

    ``anthropic`` mijozi faqat birinchi ``generate`` da ulanadi — bu chaqiruv
    import paytida emas, handler ichida bo'ladi.
    """
    settings = get_settings()
    return AIClient(
        api_key=settings.anthropic_api_key,
        model=settings.ai_model,
        model_light=settings.ai_model_light,
    )


@router.business_connection()
async def handle_business_connection(connection: BusinessConnection) -> None:
    """Business ulanish event'i — acknowledge (tenant bog'lash onboarding'da)."""
    # TODO(onboarding): connection.id -> TenantBot.business_connection_id saqlash.
    _ = connection.is_enabled


async def _get_or_create_conversation(
    repo: ConversationRepo, *, chat_id: int, peer_user_id: int
) -> Conversation:
    """Peer bo'yicha mavjud suhbatni qaytaradi yoki yangisini ochadi (business)."""
    existing = await repo.get_by_peer(chat_id, peer_user_id)
    if existing is not None:
        return existing
    return await repo.add(
        chat_id=chat_id,
        peer_user_id=peer_user_id,
        channel_kind="business",
    )


async def _load_history(repo: MessageRepo, conversation_id: int) -> list[dict[str, object]]:
    """Suhbat tarixini AIClient kutadigan ``[{role, content}]`` ko'rinishida yig'adi."""
    rows = await repo.recent(conversation_id, _HISTORY_LIMIT)
    history: list[dict[str, object]] = []
    for row in rows:
        # Operator xabarlari modelga "assistant" sifatida ko'rinadi.
        role = "user" if row.role == MessageRole.USER else "assistant"
        history.append({"role": role, "content": row.content})
    return history


async def _escalate(
    session: AsyncSession,
    tenant: TenantContext,
    conversation: Conversation,
    *,
    reason: str,
    category: str,
) -> None:
    """Suhbat uchun ochiq eskalatsiya (handoff) yozuvini yaratadi."""
    repo = EscalationRepo(session, tenant_id=tenant.tenant_id)
    await repo.add(
        conversation_id=conversation.id,
        reason=reason,
        category=category,
    )


async def _grounded_reply(history: list[dict[str, object]]) -> str:
    """AIClient orqali grounded javob (marker bo'lsa o'sha holicha — chaqiruvchi tekshiradi)."""
    client = build_ai_client()
    # Faktlar grounding'i bilim bazasidan keladi — hozircha bo'sh (TODO: KnowledgeRepo).
    system = AIClient.build_system(_DEFAULT_PERSONA, context_examples=[], facts=None)
    return await client.generate(system, history)


@router.business_message()
async def handle_business_message(
    message: Message,
    bot: Bot,
    tenant: TenantContext,
) -> None:
    """Business mijoz xabariga grounded AI javob (guardrails + handoff)."""
    text = message.text or message.caption
    if not text or message.from_user is None:
        return
    connection_id = message.business_connection_id
    if connection_id is None:  # pragma: no cover — business_message buni beradi
        return

    # 1) Kiruvchi xabar guardrail'i — buzilsa darrov eskalatsiya.
    inbound_hits = guardrails.check(text)

    async with session_scope() as session:
        conv_repo = ConversationRepo(session, tenant_id=tenant.tenant_id)
        msg_repo = MessageRepo(session, tenant_id=tenant.tenant_id)

        conversation = await _get_or_create_conversation(
            conv_repo, chat_id=message.chat.id, peer_user_id=message.from_user.id
        )
        await msg_repo.add(
            conversation_id=conversation.id,
            role=MessageRole.USER,
            content=text,
        )

        history = await _load_history(msg_repo, conversation.id)

        if inbound_hits:
            await _escalate(
                session,
                tenant,
                conversation,
                reason="inbound guardrail",
                category=",".join(inbound_hits),
            )
            reply_text = _ESCALATION_NOTICE
        else:
            generated = await _grounded_reply(history)
            outbound_hits = guardrails.check(generated)
            if guardrails.needs_escalation(generated) or outbound_hits:
                await _escalate(
                    session,
                    tenant,
                    conversation,
                    reason="outbound guardrail/escalate",
                    category=",".join(outbound_hits) or "escalate",
                )
                reply_text = _ESCALATION_NOTICE
            else:
                reply_text = generated
                await msg_repo.add(
                    conversation_id=conversation.id,
                    role=MessageRole.ASSISTANT,
                    content=reply_text,
                )

    await bot.send_message(
        chat_id=message.chat.id,
        text=reply_text,
        business_connection_id=connection_id,
    )
