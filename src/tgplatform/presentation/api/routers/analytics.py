"""Analytics router — guruh statistikasi (core.analytics.service ustida).

Hisob-kitob PURE service'da; bu router faqat tenant-scoped chaqiruvni o'rab beradi.
Natija matnli/raqamli (StatsResult) — chart EMAS.
"""

from __future__ import annotations

from fastapi import APIRouter

from tgplatform.modules.analytics.domain.results import StatsResult
from tgplatform.modules.analytics.infrastructure.service import stats
from tgplatform.presentation.api.deps import SessionDep, TenantDep

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/stats/{chat_id}", response_model=None)
async def get_stats(chat_id: int, session: SessionDep, ctx: TenantDep) -> StatsResult:
    """Bitta guruh uchun DAU/WAU/MAU, xabar hajmi, top-userlar va media taqsimoti."""
    return await stats(session, ctx.tenant_id, chat_id)
