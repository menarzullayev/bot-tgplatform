"""Analitika natija sxemasi (TypedDict) — domain qatlami, I/O yo'q."""

from __future__ import annotations

from typing import TypedDict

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
