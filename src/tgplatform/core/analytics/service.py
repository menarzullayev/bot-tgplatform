"""Analitika hisob-kitobi xizmati — PURE, domain repolar ustida.

modbot/main.py'dagi `stats_report` mantig'i shu yerga ko'chirildi va multi-tenant +
async + DB-agnostik kontraktga moslab qayta yozildi. Global state YO'Q: har chaqiruv
session + tenant_id oladi. Tenant xavfsizligi repo `_scope()` choke-point orqali
saqlanadi — qo'lda `tenant_id` filtri yozilmaydi.

Natija MATNLI/RAQAMLI dict (chart EMAS): DAU/WAU/MAU, xabar hajmi (today/7d/30d/total),
top-userlar (30k) va media taqsimoti (30k). Privacy-by-default: faqat metadata.

Manbalar (tgplatform.core.models.analytics):
- DailyAggregate — xabar/aktiv-user agregatlari (uzoq muddatli)
- EventLog       — media-tur taqsimoti (xom oqim, 30 kun)
- Membership     — a'zo o'sishi (join/leave)
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, TypedDict

import sqlalchemy as sa

from tgplatform.core.models.analytics import (
    DailyAggregate,
    DailyAggregateRepo,
    EventLog,
    EventLogRepo,
    Membership,
    MembershipAction,
    MembershipRepo,
)

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


# ─────────────────────────── natija sxemasi ───────────────────────────


class MessageCounts(TypedDict):
    """Xabar hajmi — agregatlardan jamlangan."""

    today: int
    last_7d: int
    last_30d: int
    total: int


class ActiveUsers(TypedDict):
    """Faol noyob foydalanuvchilar (COUNT DISTINCT)."""

    dau: int
    wau: int
    mau: int


class MemberGrowthWindow(TypedDict):
    """Bitta vaqt oynasidagi a'zo harakati."""

    joined: int
    left: int
    net: int


class MemberGrowth(TypedDict):
    """A'zo o'sishi — 7 va 30 kunlik oynalar."""

    last_7d: MemberGrowthWindow
    last_30d: MemberGrowthWindow


class TopUser(TypedDict):
    """Top faol foydalanuvchi (30 kun, xabarlar bo'yicha)."""

    user_id: int
    messages: int


class StatsResult(TypedDict):
    """`stats()` to'liq natijasi — matnli/raqamli, chartsiz."""

    chat_id: int
    messages: MessageCounts
    active_users: ActiveUsers
    member_growth: MemberGrowth
    top_users: list[TopUser]
    #: mtype → 30 kunlik hodisalar soni (kamayish tartibida).
    media_breakdown: dict[str, int]


# ─────────────────────────── yordamchilar ───────────────────────────


def _iso_day(dt: datetime) -> str:
    """`DailyAggregate.day` formatiga mos ISO sana — "YYYY-MM-DD"."""
    return dt.date().isoformat()


# ─────────────────────────── xizmat ───────────────────────────


async def stats(session: AsyncSession, tenant_id: int, chat_id: int) -> StatsResult:
    """Bitta guruh uchun analitika xulosasini hisoblaydi (tenant-scoped, PURE).

    Hech qanday tarmoq/AI/Telegram chaqiruvi yo'q — faqat DB agregatlari. Barcha
    so'rovlar repo `_scope()` orqali avtomatik `tenant_id` bilan filtrlanadi, shuning
    uchun cross-tenant sizish mumkin emas.
    """
    daily_repo = DailyAggregateRepo(session, tenant_id)
    event_repo = EventLogRepo(session, tenant_id)
    member_repo = MembershipRepo(session, tenant_id)

    now = datetime.now(UTC)
    today = _iso_day(now)
    day_7 = _iso_day(now - timedelta(days=6))
    day_30 = _iso_day(now - timedelta(days=29))
    ts_30 = now - timedelta(days=30)
    ts_7 = now - timedelta(days=7)

    chat = DailyAggregate.chat_id == chat_id

    messages = await _message_counts(session, daily_repo, chat, today, day_7, day_30)
    active_users = await _active_users(session, daily_repo, chat, today, day_7, day_30)
    member_growth = await _member_growth(session, member_repo, chat_id, ts_7, ts_30)
    top_users = await _top_users(session, daily_repo, chat, day_30)
    media_breakdown = await _media_breakdown(session, event_repo, chat_id, ts_30)

    return StatsResult(
        chat_id=chat_id,
        messages=messages,
        active_users=active_users,
        member_growth=member_growth,
        top_users=top_users,
        media_breakdown=media_breakdown,
    )


# ─────────────────────────── bo'limlar ───────────────────────────


async def _message_counts(
    session: AsyncSession,
    daily_repo: DailyAggregateRepo,
    chat: sa.ColumnElement[bool],
    today: str,
    day_7: str,
    day_30: str,
) -> MessageCounts:
    """`DailyAggregate.msgs` yig'indilari — today/7d/30d/total."""
    total_col = sa.func.coalesce(sa.func.sum(DailyAggregate.msgs), 0)

    async def _sum(*extra: sa.ColumnElement[bool]) -> int:
        stmt = daily_repo._scope(sa.select(total_col)).where(chat)
        for clause in extra:
            stmt = stmt.where(clause)
        return int((await session.execute(stmt)).scalar_one())

    return MessageCounts(
        today=await _sum(DailyAggregate.day == today),
        last_7d=await _sum(DailyAggregate.day >= day_7),
        last_30d=await _sum(DailyAggregate.day >= day_30),
        total=await _sum(),
    )


async def _active_users(
    session: AsyncSession,
    daily_repo: DailyAggregateRepo,
    chat: sa.ColumnElement[bool],
    today: str,
    day_7: str,
    day_30: str,
) -> ActiveUsers:
    """Noyob faol foydalanuvchilar — DAU/WAU/MAU (COUNT DISTINCT user_id)."""
    distinct_col = sa.func.count(sa.distinct(DailyAggregate.user_id))

    async def _distinct(day_clause: sa.ColumnElement[bool]) -> int:
        stmt = daily_repo._scope(sa.select(distinct_col)).where(chat).where(day_clause)
        return int((await session.execute(stmt)).scalar_one())

    return ActiveUsers(
        dau=await _distinct(DailyAggregate.day == today),
        wau=await _distinct(DailyAggregate.day >= day_7),
        mau=await _distinct(DailyAggregate.day >= day_30),
    )


async def _member_growth(
    session: AsyncSession,
    member_repo: MembershipRepo,
    chat_id: int,
    ts_7: datetime,
    ts_30: datetime,
) -> MemberGrowth:
    """Join/leave hisoblagichlari — 7 va 30 kunlik oynalar (net = join minus leave)."""
    count_col = sa.func.count()

    async def _count(action: MembershipAction, since: datetime) -> int:
        stmt = (
            member_repo._scope(sa.select(count_col))
            .where(Membership.chat_id == chat_id)
            .where(Membership.action == action)
            .where(Membership.ts >= since)
        )
        return int((await session.execute(stmt)).scalar_one())

    async def _window(since: datetime) -> MemberGrowthWindow:
        joined = await _count(MembershipAction.JOIN, since)
        left = await _count(MembershipAction.LEAVE, since)
        return MemberGrowthWindow(joined=joined, left=left, net=joined - left)

    return MemberGrowth(
        last_7d=await _window(ts_7),
        last_30d=await _window(ts_30),
    )


async def _top_users(
    session: AsyncSession,
    daily_repo: DailyAggregateRepo,
    chat: sa.ColumnElement[bool],
    day_30: str,
) -> list[TopUser]:
    """Top-10 faol foydalanuvchi (30 kun) — user_id bo'yicha xabar yig'indisi."""
    msg_sum = sa.func.sum(DailyAggregate.msgs).label("c")
    stmt = (
        daily_repo._scope(sa.select(DailyAggregate.user_id, msg_sum))
        .where(chat)
        .where(DailyAggregate.day >= day_30)
        .group_by(DailyAggregate.user_id)
        .order_by(msg_sum.desc())
        .limit(10)
    )
    rows = (await session.execute(stmt)).all()
    return [TopUser(user_id=int(user_id), messages=int(count or 0)) for user_id, count in rows]


async def _media_breakdown(
    session: AsyncSession,
    event_repo: EventLogRepo,
    chat_id: int,
    ts_30: datetime,
) -> dict[str, int]:
    """Media-tur taqsimoti (30 kun) — `EventLog.mtype` bo'yicha hodisalar soni."""
    count_col = sa.func.count().label("n")
    stmt = (
        event_repo._scope(sa.select(EventLog.mtype, count_col))
        .where(EventLog.chat_id == chat_id)
        .where(EventLog.ts >= ts_30)
        .group_by(EventLog.mtype)
        .order_by(count_col.desc())
    )
    rows = (await session.execute(stmt)).all()
    return {str(mtype): int(n) for mtype, n in rows}


__all__ = [
    "ActiveUsers",
    "MemberGrowth",
    "MemberGrowthWindow",
    "MessageCounts",
    "StatsResult",
    "TopUser",
    "stats",
]
