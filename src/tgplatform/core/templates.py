"""Industry catalog va onboarding template'lari.

Yangi tenant signup'da industry tanlangach, shu tarmoqqa mos template avtomatik
tavsiya etiladi: yoqiladigan modullar + AI persona base prompt + salom xabar
shabloni. Bu owner uchun "darhol qiymat" his qildiradi (Notion uslubi).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

__all__ = [
    "DEFAULT_INDUSTRY",
    "INDUSTRIES",
    "PERSONA_TONES",
    "IndustryCode",
    "IndustryTemplate",
    "PersonaTone",
    "get_template",
]


class IndustryCode(StrEnum):
    """15 ta tarmoq + Boshqa (i18n kalitlari `industry.<code>` orqali)."""

    RESTAURANT = "restaurant"
    RETAIL = "retail"
    ONLINE_STORE = "online_store"
    PHARMACY = "pharmacy"
    CLINIC = "clinic"
    SALON = "salon"
    CONSULTING = "consulting"
    EDUCATION = "education"
    FITNESS = "fitness"
    DELIVERY = "delivery"
    REAL_ESTATE = "real_estate"
    IT_TECH = "it_tech"
    CREATOR = "creator"
    HOSPITALITY = "hospitality"
    OTHER = "other"


class PersonaTone(StrEnum):
    """AI yordamchi ohangi (wizard'da owner tanlaydi)."""

    FORMAL = "formal"
    FRIENDLY = "friendly"
    CONCISE = "concise"
    EMPATHETIC = "empathetic"
    PREMIUM = "premium"
    SALES = "sales"
    EXPERT = "expert"
    EDUCATIONAL = "educational"
    ENERGETIC = "energetic"
    CASUAL = "casual"
    REASSURING = "reassuring"
    MINIMAL = "minimal"
    LOCAL = "local"
    RELIGIOUS = "religious"


#: Persona wizard ko'rsatish tartibi (14 ta).
PERSONA_TONES: tuple[PersonaTone, ...] = (
    PersonaTone.FORMAL,
    PersonaTone.FRIENDLY,
    PersonaTone.CONCISE,
    PersonaTone.EMPATHETIC,
    PersonaTone.PREMIUM,
    PersonaTone.SALES,
    PersonaTone.EXPERT,
    PersonaTone.EDUCATIONAL,
    PersonaTone.ENERGETIC,
    PersonaTone.CASUAL,
    PersonaTone.REASSURING,
    PersonaTone.MINIMAL,
    PersonaTone.LOCAL,
    PersonaTone.RELIGIOUS,
)


#: Wizard'da ko'rsatish tartibi (Other doim oxirida).
INDUSTRIES: tuple[IndustryCode, ...] = (
    IndustryCode.RESTAURANT,
    IndustryCode.RETAIL,
    IndustryCode.ONLINE_STORE,
    IndustryCode.PHARMACY,
    IndustryCode.CLINIC,
    IndustryCode.SALON,
    IndustryCode.CONSULTING,
    IndustryCode.EDUCATION,
    IndustryCode.FITNESS,
    IndustryCode.DELIVERY,
    IndustryCode.REAL_ESTATE,
    IndustryCode.IT_TECH,
    IndustryCode.CREATOR,
    IndustryCode.HOSPITALITY,
    IndustryCode.OTHER,
)

DEFAULT_INDUSTRY = IndustryCode.OTHER

# Universal asosiy modullar — har tenant uchun yoqiladi.
_CORE_MODULES: tuple[str, ...] = ("ai", "crm", "billing", "settings")

# Kontent kreatori uchun keng modullar; mijoz-xizmat asoslilar uchun inbox.
_CONTENT_MODULES: tuple[str, ...] = ("content", "analytics")
_INBOX_MODULES: tuple[str, ...] = ("inbox", "moderation")


@dataclass(frozen=True, slots=True)
class IndustryTemplate:
    """Industry asosida tavsiya etiladigan default sozlamalar to'plami.

    Wizard'da owner ko'radi va tasdiqlaydi (yoki "Boshqacha sozlash" tanlaydi).
    """

    code: IndustryCode
    modules: tuple[str, ...]
    persona_base_key: str  # i18n kalit: persona.base.<code>
    greeting_key: str  # i18n kalit: greeting.template.<code>
    icon: str  # ko'rinish emojisi (i18n'da emas — universal)


_TEMPLATES: dict[IndustryCode, IndustryTemplate] = {
    IndustryCode.RESTAURANT: IndustryTemplate(
        code=IndustryCode.RESTAURANT,
        modules=(*_CORE_MODULES, *_INBOX_MODULES, "content"),
        persona_base_key="persona.base.restaurant",
        greeting_key="greeting.template.restaurant",
        icon="🍔",
    ),
    IndustryCode.RETAIL: IndustryTemplate(
        code=IndustryCode.RETAIL,
        modules=(*_CORE_MODULES, *_INBOX_MODULES),
        persona_base_key="persona.base.retail",
        greeting_key="greeting.template.retail",
        icon="🛒",
    ),
    IndustryCode.ONLINE_STORE: IndustryTemplate(
        code=IndustryCode.ONLINE_STORE,
        modules=(*_CORE_MODULES, *_INBOX_MODULES, *_CONTENT_MODULES),
        persona_base_key="persona.base.online_store",
        greeting_key="greeting.template.online_store",
        icon="🛍️",
    ),
    IndustryCode.PHARMACY: IndustryTemplate(
        code=IndustryCode.PHARMACY,
        modules=(*_CORE_MODULES, *_INBOX_MODULES),
        persona_base_key="persona.base.pharmacy",
        greeting_key="greeting.template.pharmacy",
        icon="💊",
    ),
    IndustryCode.CLINIC: IndustryTemplate(
        code=IndustryCode.CLINIC,
        modules=(*_CORE_MODULES, *_INBOX_MODULES),
        persona_base_key="persona.base.clinic",
        greeting_key="greeting.template.clinic",
        icon="🏥",
    ),
    IndustryCode.SALON: IndustryTemplate(
        code=IndustryCode.SALON,
        modules=(*_CORE_MODULES, *_INBOX_MODULES),
        persona_base_key="persona.base.salon",
        greeting_key="greeting.template.salon",
        icon="💆",
    ),
    IndustryCode.CONSULTING: IndustryTemplate(
        code=IndustryCode.CONSULTING,
        modules=(*_CORE_MODULES, *_INBOX_MODULES),
        persona_base_key="persona.base.consulting",
        greeting_key="greeting.template.consulting",
        icon="💼",
    ),
    IndustryCode.EDUCATION: IndustryTemplate(
        code=IndustryCode.EDUCATION,
        modules=(*_CORE_MODULES, *_INBOX_MODULES, *_CONTENT_MODULES),
        persona_base_key="persona.base.education",
        greeting_key="greeting.template.education",
        icon="🎓",
    ),
    IndustryCode.FITNESS: IndustryTemplate(
        code=IndustryCode.FITNESS,
        modules=(*_CORE_MODULES, *_INBOX_MODULES, "content"),
        persona_base_key="persona.base.fitness",
        greeting_key="greeting.template.fitness",
        icon="🏋️",
    ),
    IndustryCode.DELIVERY: IndustryTemplate(
        code=IndustryCode.DELIVERY,
        modules=(*_CORE_MODULES, *_INBOX_MODULES),
        persona_base_key="persona.base.delivery",
        greeting_key="greeting.template.delivery",
        icon="🚕",
    ),
    IndustryCode.REAL_ESTATE: IndustryTemplate(
        code=IndustryCode.REAL_ESTATE,
        modules=(*_CORE_MODULES, *_INBOX_MODULES, "content"),
        persona_base_key="persona.base.real_estate",
        greeting_key="greeting.template.real_estate",
        icon="🏠",
    ),
    IndustryCode.IT_TECH: IndustryTemplate(
        code=IndustryCode.IT_TECH,
        modules=(*_CORE_MODULES, *_INBOX_MODULES, *_CONTENT_MODULES),
        persona_base_key="persona.base.it_tech",
        greeting_key="greeting.template.it_tech",
        icon="💻",
    ),
    IndustryCode.CREATOR: IndustryTemplate(
        code=IndustryCode.CREATOR,
        modules=(*_CORE_MODULES, *_CONTENT_MODULES, "content", "monitor"),
        persona_base_key="persona.base.creator",
        greeting_key="greeting.template.creator",
        icon="📺",
    ),
    IndustryCode.HOSPITALITY: IndustryTemplate(
        code=IndustryCode.HOSPITALITY,
        modules=(*_CORE_MODULES, *_INBOX_MODULES, "content"),
        persona_base_key="persona.base.hospitality",
        greeting_key="greeting.template.hospitality",
        icon="🏨",
    ),
    IndustryCode.OTHER: IndustryTemplate(
        code=IndustryCode.OTHER,
        modules=(*_CORE_MODULES, *_INBOX_MODULES),
        persona_base_key="persona.base.other",
        greeting_key="greeting.template.other",
        icon="📦",
    ),
}


def get_template(code: IndustryCode | str) -> IndustryTemplate:
    """Industry kodi bo'yicha template qaytaradi (noma'lum bo'lsa OTHER)."""
    if isinstance(code, str):
        try:
            code = IndustryCode(code)
        except ValueError:
            code = DEFAULT_INDUSTRY
    return _TEMPLATES[code]
