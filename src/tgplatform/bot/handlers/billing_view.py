"""Billing ko'rinishi — ``/balance`` Stars balansi + kvota o'lchagichlari + plan.

Bu modul faqat **ko'rinish** (read-only): tenant'ning Telegram Stars balansi
(:class:`~tgplatform.core.models.billing.StarLedger`), joriy obuna plani/holati
(:class:`~tgplatform.core.models.billing.Subscription`) va joriy hisob davridagi
foydalanish kvotalari (:class:`~tgplatform.core.models.billing.UsageCounter`)
matn progress-bar sifatida ko'rsatiladi.

Oqim:
    * ``/balance`` -> hisob kartasini chizadi (DB ``session_scope`` ichida).
    * ``billing_view:refresh`` callback -> kartani joyida yangilaydi.
    * ``billing_view:topup`` callback -> mavjud ``billing`` router'idagi ``/buy``
      invoice oqimiga yo'naltiradi (foydalanuvchiga ``/buy`` yuborishni aytadi).
      To'ldirish mantig'i ``bot/handlers/billing.py`` da — bu yerda takrorlanmaydi.

Reuse: ``project01/osint_bot/core/pricing.py`` (``get_user_state`` — Stars balansi
+ bepul limit/qolgan o'lchagich) va ``bot.py`` (``buy_stars`` yo'naltirish) —
pyrogram/global-state o'rniga tenant-scoped, async, DB-backed ledger/quota ustida
qayta yozildi.

Import paytida tarmoq/DB chaqiruvi YO'Q — barcha I/O handler ichida.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)
from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.core.db.session import session_scope
from tgplatform.core.models.billing import (
    StarLedgerRepo,
    Subscription,
    SubscriptionRepo,
    UsageCounter,
    UsageCounterRepo,
)
from tgplatform.core.tenancy import TenantContext

__all__ = ["router"]

router = Router(name="billing_view")

#: Callback sxema (boshqa modul prefikslari bilan to'qnashmaydi).
_CB_PREFIX: str = "billing_view:"
_CB_REFRESH: str = f"{_CB_PREFIX}refresh"
_CB_TOPUP: str = f"{_CB_PREFIX}topup"

#: Matn progress-bar uzunligi (belgi soni).
_BAR_WIDTH: int = 10
_BAR_FILLED: str = "█"
_BAR_EMPTY: str = "░"


def _current_period(now: datetime | None = None) -> str:
    """Joriy hisob davri "YYYY-MM" (UTC) — ``billing.stars._current_period`` bilan mos.

    ``UsageCounter`` yozuvlari shu davr satri bilan saqlanadi; bir xil formatni
    ishlatmasak kvota o'lchagichlari noto'g'ri davrni o'qiydi.
    """
    moment = now if now is not None else datetime.now(UTC)
    return moment.strftime("%Y-%m")


def _progress_bar(used: int, quota: int) -> str:
    """``used``/``quota`` ni matn progress-bar sifatida chizadi (0..``_BAR_WIDTH``).

    ``quota <= 0`` bo'lsa o'lchov yo'q (cheksiz/ta'minlanmagan) — bo'sh bar va
    faqat ``used`` ko'rsatiladi.
    """
    if quota <= 0:
        return f"{_BAR_EMPTY * _BAR_WIDTH} {used}/∞"
    ratio = min(max(used / quota, 0.0), 1.0)
    filled = round(ratio * _BAR_WIDTH)
    bar = _BAR_FILLED * filled + _BAR_EMPTY * (_BAR_WIDTH - filled)
    return f"{bar} {used}/{quota}"


def _format_subscription(sub: Subscription | None) -> str:
    """Obuna qatorini tuzadi (yo'q bo'lsa — bepul/trial bo'lmagan holat)."""
    if sub is None:
        return "📦 Reja: <i>obuna yo'q</i>"
    return f"📦 Reja: <b>{sub.plan}</b> ({sub.status.value})"


def _format_quotas(counters: Sequence[UsageCounter]) -> str:
    """Kvota o'lchagichlari bloki — har metric uchun bitta progress qatori."""
    if not counters:
        return "📊 Kvota: <i>joriy davrda foydalanish yo'q</i>"
    lines = ["📊 Kvota (joriy davr):"]
    for counter in sorted(counters, key=lambda c: c.metric):
        bar = _progress_bar(counter.used, counter.quota)
        lines.append(f"  • <code>{counter.metric}</code>  {bar}")
    return "\n".join(lines)


async def _render_card(session: AsyncSession, tenant_id: int) -> str:
    """Hisob kartasi matnini DB'dan yig'adi (balans + reja + kvotalar)."""
    balance = await StarLedgerRepo(session, tenant_id=tenant_id).get_balance()
    sub = await SubscriptionRepo(session, tenant_id=tenant_id).get_active()
    counters = await UsageCounterRepo(session, tenant_id=tenant_id).find(
        UsageCounter.period == _current_period(),
    )
    return (
        "💼 <b>Hisobingiz</b>\n\n"
        f"⭐️ Stars balansi: <b>{balance}</b>\n"
        f"{_format_subscription(sub)}\n\n"
        f"{_format_quotas(counters)}"
    )


def _build_keyboard() -> InlineKeyboardMarkup:
    """To'ldirish + yangilash tugmalari (sof funksiya, tarmoqsiz)."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💳 To'ldirish", callback_data=_CB_TOPUP)],
            [InlineKeyboardButton(text="🔄 Yangilash", callback_data=_CB_REFRESH)],
        ]
    )


@router.message(Command("balance"))
async def handle_balance(message: Message, tenant: TenantContext) -> None:
    """``/balance`` — Stars balansi, reja va kvota o'lchagichlarini ko'rsatadi."""
    async with session_scope() as session:
        text = await _render_card(session, tenant.tenant_id)
    await message.answer(text, reply_markup=_build_keyboard(), parse_mode="HTML")


@router.callback_query(F.data == _CB_REFRESH)
async def handle_refresh(callback: CallbackQuery, tenant: TenantContext) -> None:
    """``billing_view:refresh`` — hisob kartasini joyida qayta chizadi."""
    if not isinstance(callback.message, Message):
        await callback.answer()
        return
    async with session_scope() as session:
        text = await _render_card(session, tenant.tenant_id)
    await callback.message.edit_text(
        text, reply_markup=_build_keyboard(), parse_mode="HTML"
    )
    await callback.answer("Yangilandi")


@router.callback_query(F.data == _CB_TOPUP)
async def handle_topup(callback: CallbackQuery, tenant: TenantContext) -> None:
    """``billing_view:topup`` — ``/buy`` invoice oqimiga yo'naltiradi.

    Stars invoice ``bot/handlers/billing.py`` (``/buy``) tomonidan beriladi —
    bu yerda takrorlanmaydi; foydalanuvchi shu buyruqqa yo'naltiriladi.
    """
    await callback.answer()
    if isinstance(callback.message, Message):
        await callback.message.answer(
            "To'ldirish uchun /buy buyrug'ini yuboring — Telegram Stars "
            "invoice'i ochiladi."
        )
