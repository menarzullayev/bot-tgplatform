"""Telegram private-chat message effects — faqat 6 ta bepul effect (allowlist)."""

from __future__ import annotations

# Telegram blog (2024-05): hammaga ochiq 6 ta effect.
# ID lar vaqt o'tishi bilan o'zgarishi mumkin — faqat allowlist orqali.
FREE_MESSAGE_EFFECT_BY_EMOJI: dict[str, str] = {
    "🔥": "5104841245755180586",
    "👍": "5107584321108051014",
    "👎": "5104858069142078462",
    "❤️": "5044134455711629726",
    "🎉": "5046509860389126442",
    "💩": "5046589136895476101",
}

FREE_MESSAGE_EFFECT_IDS: frozenset[str] = frozenset(FREE_MESSAGE_EFFECT_BY_EMOJI.values())

DEFAULT_PICKER_EFFECT_ID = FREE_MESSAGE_EFFECT_BY_EMOJI["🔥"]
DEFAULT_SELECTED_EFFECT_ID = FREE_MESSAGE_EFFECT_BY_EMOJI["🎉"]

__all__ = [
    "DEFAULT_PICKER_EFFECT_ID",
    "DEFAULT_SELECTED_EFFECT_ID",
    "FREE_MESSAGE_EFFECT_BY_EMOJI",
    "FREE_MESSAGE_EFFECT_IDS",
    "resolve_message_effect_id",
]


def resolve_message_effect_id(raw: str, *, default: str | None = None) -> str | None:
    """`.env` qiymati: allowlist ID, emoji (🔥), yoki bo'sh → default."""
    value = raw.strip()
    if not value:
        return default
    if value in FREE_MESSAGE_EFFECT_IDS:
        return value
    if value in FREE_MESSAGE_EFFECT_BY_EMOJI:
        return FREE_MESSAGE_EFFECT_BY_EMOJI[value]
    return None
