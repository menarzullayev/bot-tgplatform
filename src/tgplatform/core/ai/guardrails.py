"""AI guardrail'lar (pure-python, dep yo'q).

Ikki qatlamli himoya:
  1) kalit-so'z filtri (tez, oflayn) — kiruvchi xabar va model javobida
     aniqlanadigan toifalar: pul/moliya, va'da/majburiyat, maxfiy/shaxsiy.
     Qo'shimcha, har bir tenant uchun ``banned_topics`` (ixtiyoriy) ham
     tekshiriladi.
  2) escalation marker'i: model system-prompt'da ``[[ESCALATE]]`` yozsa,
     javob foydalanuvchiga emas, account egasiga uzatilishi kerakligini
     bildiradi.

Hech qanday import paytida tarmoq/AI/Telegram chaqiruvi yo'q. Modul faqat
stdlib'ga tayanadi va lazy import talab qilmaydi.

Reuse: /home/nsn/Telegram/aibot/guardrails.py — mantiq olingan, lekin yangi
kontraktga moslab qayta yozilgan (global state yo'q, ``list[str]`` qaytaradi,
tenant ``banned_topics`` qo'llab-quvvatlanadi).
"""

from __future__ import annotations

from typing import Final

# --- Escalation marker ------------------------------------------------------

ESCALATE_MARKER: Final[str] = "[[ESCALATE]]"

# --- Default keyword setlar (modul konstantasi) ----------------------------

MONEY: Final[frozenset[str]] = frozenset(
    {
        "pul",
        "to'lov",
        "tolov",
        "to‘lov",  # noqa: RUF001 — atayin: o'zbekcha tipografik apostrof
        "karta",
        "hisob raqam",
        "summa",
        "narx",
        "qarz",
        "dollar",
        "so'm",
        "som",
        "payme",
        "click",
        "uzcard",
        "humo",
        "transfer",
        "перевод",
        "деньги",
        "оплат",
        "карта",
        "счёт",
        "money",
        "pay",
        "price",
        "payment",
        "invoice",
        "salary",
        "oylik",
    }
)

PROMISE: Final[frozenset[str]] = frozenset(
    {
        "va'da",
        "vada",
        "so'z beraman",
        "soz beraman",
        "qilib beraman",
        "roziman",
        "kelishdik",
        "uchrash",
        "ertaga",
        "indinga",
        "soat ",
        "majburiyat",
        "kafolat",
        "договор",
        "встреч",
        "обеща",
        "гаранти",
        "promise",
        "guarantee",
        "i agree",
        "deal",
        "appointment",
        "meeting",
    }
)

SECRET: Final[frozenset[str]] = frozenset(
    {
        "parol",
        "parolim",
        "kod",
        "otp",
        "sms kod",
        "tasdiqlash kodi",
        "manzil",
        "uy manzil",
        "passport",
        "pasport",
        "hujjat",
        "pin",
        "cvv",
        "seed",
        "пароль",
        "код",
        "адрес",
        "паспорт",
        "password",
        "address",
        "secret key",
        "api key",
        "token",
    }
)

# Toifa nomi -> kalit-so'zlar. Tartib barqaror bo'lishi uchun tuple.
_CATEGORIES: Final[tuple[tuple[str, frozenset[str]], ...]] = (
    ("pul/moliya", MONEY),
    ("va'da/majburiyat", PROMISE),
    ("maxfiy/shaxsiy", SECRET),
)

_BANNED_CATEGORY: Final[str] = "taqiqlangan_mavzu"


def check(text: str, banned_topics: list[str] | None = None) -> list[str]:
    """Matnda buzilgan guardrail toifalarini aniqlaydi.

    Args:
        text: tekshiriladigan matn (kiruvchi xabar yoki model javobi).
        banned_topics: tenant uchun qo'shimcha taqiqlangan kalit-so'zlar
            (ixtiyoriy). Biror so'z topilsa, ``"taqiqlangan_mavzu"`` toifasi
            qo'shiladi.

    Returns:
        Buzilgan toifalar ro'yxati (barqaror tartibda, takrorsiz). Bo'sh
        ro'yxat = xavfsiz.
    """
    lowered = (text or "").lower()
    hits: list[str] = [
        name for name, words in _CATEGORIES if any(word in lowered for word in words)
    ]

    if banned_topics:
        for topic in banned_topics:
            normalized = topic.strip().lower()
            if normalized and normalized in lowered:
                hits.append(_BANNED_CATEGORY)
                break

    return hits


def needs_escalation(ai_reply: str) -> bool:
    """Model javobida ``[[ESCALATE]]`` marker'i bor-yo'qligini aniqlaydi."""
    return ESCALATE_MARKER in (ai_reply or "")


def strip_escalate(reply: str) -> str:
    """``[[ESCALATE]]`` marker'ini javobdan olib tashlaydi va trim qiladi."""
    return (reply or "").replace(ESCALATE_MARKER, "").strip()
