"""billing_stars — pricing/kvota engine (PURE, billing repolar ustida).

`project01/osint_bot/core/pricing.py` mantiqini (bepul limit/quota, har qo'shimcha
foydalanish uchun haq yechib olish, Stars balansini to'ldirish) tenant-scoped, async
va DB-agnostik holatda qayta yozadi. Global state, to'g'ridan-to'g'ri SQL yoki sqlite
ulanishi yo'q — faqat `tgplatform.shared.models.billing` repolari ishlatiladi.

Asosiy funksiyalar (barchasi sof, tashqi I/O yoki tarmoq chaqiruvisiz):
    - check_quota(session, tenant_id, metric, amount=1) -> bool
    - consume(session, tenant_id, metric, amount=1) -> None
    - add_stars(session, tenant_id, delta, reason) -> int

Hisob davri (period) UTC bo'yicha oylik "YYYY-MM" formatida — UsageCounter ustidagi
(tenant_id, metric, period) noyob konstrainti shu davr doirasida quota hisobini beradi.
"""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.shared.models.billing import (
    StarLedger,
    StarLedgerRepo,
    UsageCounterRepo,
)


def _current_period(now: datetime | None = None) -> str:
    """Joriy hisob davri "YYYY-MM" (UTC). Test uchun `now` override qilinadi."""
    moment = now if now is not None else datetime.now(UTC)
    return moment.strftime("%Y-%m")


async def check_quota(
    session: AsyncSession,
    tenant_id: int,
    metric: str,
    amount: int = 1,
) -> bool:
    """`metric` bo'yicha `amount` birlikni sarflashga joriy davrda kvota yetadimi.

    Hisoblagich (UsageCounter) hali yaratilmagan bo'lsa — `quota` 0 deb qaraladi va
    (amount > 0 bo'lganda) False qaytadi. Bu konservativ: kvota oldindan ta'minlanishi
    (masalan, obuna boshlanganda) kutiladi. `amount <= 0` har doim True.
    """
    if amount <= 0:
        return True

    repo = UsageCounterRepo(session, tenant_id=tenant_id)
    counter = await repo.get_for(metric, _current_period())
    if counter is None:
        return False
    return counter.used + amount <= counter.quota


async def consume(
    session: AsyncSession,
    tenant_id: int,
    metric: str,
    amount: int = 1,
) -> None:
    """`metric` bo'yicha `amount` birlikni sarflangan deb belgilash (UsageCounter upsert).

    Joriy davr hisoblagichi mavjud bo'lsa `used` ustiga `amount` qo'shadi; bo'lmasa
    `used=amount, quota=0` bilan yangi yozuv yaratadi. Kvotani TEKSHIRMAYDI — chaqiruvchi
    avval `check_quota` ishlatishi kutiladi (yoki ataylab overage hisoblanadi).
    `amount <= 0` no-op.

    Eslatma: `upsert` konfliktda `excluded` qiymatini o'rnatadi (increment emas), shuning
    uchun yangi `used` qiymati avval Python'da hisoblanadi — atomik increment kerak bo'lsa
    chaqiruvchi tranzaksiya/lock darajasida ta'minlaydi.
    """
    if amount <= 0:
        return

    period = _current_period()
    repo = UsageCounterRepo(session, tenant_id=tenant_id)
    existing = await repo.get_for(metric, period)
    new_used = (existing.used if existing is not None else 0) + amount
    quota = existing.quota if existing is not None else 0

    await repo.upsert(
        {
            "metric": metric,
            "period": period,
            "used": new_used,
            "quota": quota,
        },
        index_elements=["metric", "period"],
        update_cols=["used"],
    )


async def add_stars(
    session: AsyncSession,
    tenant_id: int,
    delta: int,
    reason: str,
) -> int:
    """Tenant Stars balansiga `delta` qo'shadi (manfiy = sarflash) va yangi balansni qaytaradi.

    Append-only `StarLedger`ga yangi yozuv qo'shadi: oldingi balans + delta = yangi balans.
    `delta == 0` bo'lsa ham yozuv qo'shiladi (audit izi sifatida) — joriy balans qaytadi.
    """
    repo = StarLedgerRepo(session, tenant_id=tenant_id)
    current = await repo.get_balance()
    new_balance = current + delta
    row: StarLedger = await repo.add(
        delta=delta,
        balance=new_balance,
        reason=reason,
    )
    return row.balance
