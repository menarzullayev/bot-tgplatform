"""Pure core-servislar uchun xulq-atvor testlari (credential/og'ir dep talab qilmaydi)."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.modules.ai.domain import guardrails
from tgplatform.modules.billing.application import stars
from tgplatform.modules.moderation.domain import scam
from tgplatform.shared.models.billing import UsageCounterRepo
from tgplatform.shared.tenancy import TenantRepo


# ─── guardrails ───
def test_guardrails_escalation() -> None:
    assert guardrails.needs_escalation("javob [[ESCALATE]] kerak") is True
    assert guardrails.needs_escalation("oddiy javob") is False
    assert "[[ESCALATE]]" not in guardrails.strip_escalate("matn [[ESCALATE]]")
    assert isinstance(guardrails.check("salom"), list)


# ─── scam ───
def test_scam_scoring() -> None:
    score, hits = scam.scam_score("oddiy xabar")
    assert isinstance(score, float)
    assert isinstance(hits, list)
    assert scam.action_for(0.0) == "ok"
    assert scam.action_for(0.95, 0.5) in {"warn", "ban"}
    # fingerprint determinated
    assert scam.fingerprint("bir xil matn") == scam.fingerprint("bir xil matn")


# ─── billing: quota + stars ───
async def test_billing_quota_and_stars(session: AsyncSession) -> None:
    t = await TenantRepo(session).create_tenant(slug="b", name="B", owner_telegram_id=1)

    # kvota yo'q → False
    assert await stars.check_quota(session, t.id, "ai_reply", 1) is False

    # kvota ta'minlaymiz (quota=10)
    period = stars._current_period()
    await UsageCounterRepo(session, tenant_id=t.id).upsert(
        {"metric": "ai_reply", "period": period, "used": 0, "quota": 10},
        index_elements=["metric", "period"],
        update_cols=["quota", "used"],
    )
    await session.flush()

    assert await stars.check_quota(session, t.id, "ai_reply", 5) is True
    await stars.consume(session, t.id, "ai_reply", 6)
    await session.flush()
    # 6 ishlatildi → yana 5 so'rov 10 dan oshadi
    assert await stars.check_quota(session, t.id, "ai_reply", 5) is False

    # Stars ledger
    assert await stars.add_stars(session, t.id, 50, "topup") == 50
    assert await stars.add_stars(session, t.id, -20, "search") == 30
