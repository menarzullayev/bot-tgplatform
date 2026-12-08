"""Til tanlash klaviaturasi — custom emoji + A/B."""

from __future__ import annotations

from tgplatform.presentation.bot.keyboards.language import build_language_keyboard
from tgplatform.shared.i18n.emoji_flags import pick_flag_pack


def test_keyboard_uses_custom_emoji_icons() -> None:
    kb = build_language_keyboard("en", subject_id=1808327630, telegram_lang="en")
    flat = [btn for row in kb.inline_keyboard for btn in row]
    lang_btns = [b for b in flat if b.callback_data and b.callback_data.startswith("lang:set:")]
    assert len(lang_btns) == 4
    assert all(b.icon_custom_emoji_id for b in lang_btns)
    assert flat[0].callback_data == "lang:set:en"
    assert flat[0].style == "primary"
    assert all("🇺🇿" not in (b.text or "") for b in lang_btns)


def test_ab_pack_split_by_subject_id() -> None:
    packs = {pick_flag_pack(subject_id=i) for i in range(20)}
    assert packs == {"FlagsEmoji", "FlagsEmoji2024"}


def test_root_user_gets_stable_pack() -> None:
    uid = 1808327630
    kb1 = build_language_keyboard("en", subject_id=uid)
    kb2 = build_language_keyboard("en", subject_id=uid)
    id1 = kb1.inline_keyboard[0][0].icon_custom_emoji_id
    id2 = kb2.inline_keyboard[0][0].icon_custom_emoji_id
    assert id1 == id2
