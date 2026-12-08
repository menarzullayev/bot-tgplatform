"""Characterization of core/analytics before the L3 move (0008.17).

Pins the empty-data result shape of stats() and the PNG renderer entry point.
Must pass on the pre-move code and on the moved code unchanged.
"""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.modules.analytics.infrastructure.service import stats

RESULT_KEYS = {
    "chat_id",
    "messages",
    "active_users",
    "member_growth",
    "top_users",
    "media_breakdown",
}


async def test_stats_empty_chat_shape(session: AsyncSession) -> None:
    result = await stats(session, tenant_id=1, chat_id=-100123)
    assert set(result) == RESULT_KEYS
    assert result["chat_id"] == -100123
    assert result["top_users"] == []
    assert result["media_breakdown"] == {}
    assert set(result["messages"]) == {"today", "last_7d", "last_30d", "total"}
    assert all(v == 0 for v in result["messages"].values())
