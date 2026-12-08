"""Tenant AI system prompt — industry base + owner tanlagan ohin."""

from __future__ import annotations

from tgplatform.shared.i18n import t
from tgplatform.shared.templates import IndustryCode, PersonaTone, get_template

__all__ = [
    "build_tenant_system_prompt",
    "recommended_persona_tone",
    "resolve_persona_tone",
]

# Soha bo'yicha tavsiya (onboarding persona qadamida).
_INDUSTRY_TONE: dict[IndustryCode, PersonaTone] = {
    IndustryCode.IT_TECH: PersonaTone.CONCISE,
    IndustryCode.CONSULTING: PersonaTone.EXPERT,
    IndustryCode.CLINIC: PersonaTone.EMPATHETIC,
    IndustryCode.PHARMACY: PersonaTone.REASSURING,
    IndustryCode.REAL_ESTATE: PersonaTone.PREMIUM,
    IndustryCode.RESTAURANT: PersonaTone.FRIENDLY,
    IndustryCode.SALON: PersonaTone.PREMIUM,
    IndustryCode.HOSPITALITY: PersonaTone.PREMIUM,
    IndustryCode.CREATOR: PersonaTone.CASUAL,
    IndustryCode.FITNESS: PersonaTone.ENERGETIC,
    IndustryCode.EDUCATION: PersonaTone.EDUCATIONAL,
    IndustryCode.DELIVERY: PersonaTone.MINIMAL,
    IndustryCode.ONLINE_STORE: PersonaTone.SALES,
    IndustryCode.RETAIL: PersonaTone.SALES,
    IndustryCode.OTHER: PersonaTone.FRIENDLY,
}


def _industry_code(raw: str | None) -> IndustryCode:
    if not raw:
        return IndustryCode.OTHER
    try:
        return IndustryCode(raw)
    except ValueError:
        return IndustryCode.OTHER


def recommended_persona_tone(industry: IndustryCode | str) -> PersonaTone:
    code = industry if isinstance(industry, IndustryCode) else _industry_code(str(industry))
    return _INDUSTRY_TONE.get(code, PersonaTone.FRIENDLY)


def resolve_persona_tone(settings: dict[str, object]) -> PersonaTone:
    raw = settings.get("ai_persona_tone")
    if raw:
        try:
            return PersonaTone(str(raw))
        except ValueError:
            pass
    return recommended_persona_tone(str(settings.get("industry") or IndustryCode.OTHER.value))


def build_tenant_system_prompt(settings: dict[str, object], lang: str) -> str:
    """Industry persona + ohin qoidasi — mijoz AI va business oqimlari uchun."""
    industry = str(settings.get("industry") or IndustryCode.OTHER.value)
    tmpl = get_template(industry)
    base = t(tmpl.persona_base_key, lang)
    tone = resolve_persona_tone(settings)
    overlay = t(f"persona.tone.{tone.value}", lang)
    parts = [base.strip(), overlay.strip()]
    greeting = settings.get("greeting")
    if greeting and str(greeting).strip():
        parts.append(
            t(
                "persona.greeting_context",
                lang,
                greeting=str(greeting).strip()[:512],
            )
        )
    return "\n\n".join(p for p in parts if p)
