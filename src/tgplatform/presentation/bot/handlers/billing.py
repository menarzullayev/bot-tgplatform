"""Telegram Stars billing handlerlari (invoice -> pre_checkout -> payment).

Oqim (aiogram 3):
    1. ``/buy`` -> ``Message.answer_invoice(currency="XTR", ...)`` — Stars invoice.
    2. ``pre_checkout_query`` -> ``query.answer(ok=True)`` — to'lovni tasdiqlash.
    3. ``successful_payment`` -> :func:`tgplatform.modules.billing.application.stars.add_stars`
       bilan tenant balansiga Stars qo'shish (``session_scope`` ichida).

Reuse: ``project01/osint_bot/bot.py`` (``buy_stars`` / ``pre_checkout`` /
``successful_payment``) — pyrogram'dan aiogram 3 ga, ko'p-tenantli + DB-backed
``StarLedger`` ga moslab qayta yozildi. Eski kodda balans global ``PricingEngine``
da edi; bu yerda har bir tenant uchun ``stars.add_stars`` orqali append-only
jurnalga yoziladi.

Stars invoice'da ``provider_token`` bo'sh bo'ladi va ``currency="XTR"`` —
narxlar (``LabeledPrice.amount``) Stars donasida (eng kichik birlik = 1 Star).

Import paytida tarmoq/DB chaqiruvi YO'Q.
"""

from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import LabeledPrice, Message, PreCheckoutQuery

from tgplatform.modules.billing.application import stars
from tgplatform.shared.db.session import session_scope
from tgplatform.shared.tenancy import TenantContext

__all__ = ["STARS_PACKAGE", "router"]

router = Router(name="billing")

# Sotuvga qo'yilgan yagona paket (kelajakda tenant settings'dan kelishi mumkin).
STARS_PACKAGE: int = 50
_PAYLOAD_PREFIX: str = "topup_stars:"
_CURRENCY: str = "XTR"  # Telegram Stars


def _payload(tenant_id: int, amount: int) -> str:
    """Invoice payload'ini tuzadi: ``topup_stars:<tenant_id>:<amount>``."""
    return f"{_PAYLOAD_PREFIX}{tenant_id}:{amount}"


def _parse_payload(payload: str) -> int | None:
    """Payload'dan Stars miqdorini ajratadi; format noto'g'ri bo'lsa ``None``."""
    if not payload.startswith(_PAYLOAD_PREFIX):
        return None
    _, _, tail = payload.partition(_PAYLOAD_PREFIX)
    _, _, amount_str = tail.partition(":")
    try:
        return int(amount_str)
    except ValueError:
        return None


@router.message(Command("buy"))
async def handle_buy(message: Message, tenant: TenantContext) -> None:
    """``/buy`` — ``STARS_PACKAGE`` dona Stars uchun XTR invoice yuboradi."""
    await message.answer_invoice(
        title="Stars to'ldirish",
        description=f"Hisobingizga {STARS_PACKAGE} ta ⭐️ qo'shiladi.",
        payload=_payload(tenant.tenant_id, STARS_PACKAGE),
        provider_token="",  # Stars uchun bo'sh
        currency=_CURRENCY,
        prices=[LabeledPrice(label=f"{STARS_PACKAGE} ⭐️", amount=STARS_PACKAGE)],
    )


@router.pre_checkout_query()
async def handle_pre_checkout(query: PreCheckoutQuery) -> None:
    """Pre-checkout — Stars to'lovini tasdiqlaydi (har doim ``ok=True``)."""
    await query.answer(ok=True)


@router.message(F.successful_payment)
async def handle_successful_payment(message: Message, tenant: TenantContext) -> None:
    """Muvaffaqiyatli to'lov — tenant balansiga Stars qo'shadi va tasdiq yuboradi.

    Miqdor avval payload'dan (ishonchli, biz tuzganmiz) o'qiladi; topilmasa
    Telegram bergan ``total_amount`` ga tushiladi.
    """
    payment = message.successful_payment
    if payment is None:  # pragma: no cover — filtr buni kafolatlaydi
        return

    amount = _parse_payload(payment.invoice_payload)
    if amount is None:
        amount = payment.total_amount

    async with session_scope() as session:
        new_balance = await stars.add_stars(
            session,
            tenant.tenant_id,
            amount,
            reason="topup",
        )

    await message.answer(f"✅ To'lov qabul qilindi! +{amount} ⭐️\nJoriy balans: {new_balance} ⭐️")
