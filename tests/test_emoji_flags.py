"""emoji_flags seed — A/B pack lookup."""

from __future__ import annotations

from tgplatform.shared.i18n.emoji_flags import (
    AB_VARIANTS,
    lang_flag_icon_id,
    load_manifest,
    pick_flag_pack,
)


def test_manifest_two_packs() -> None:
    m = load_manifest()
    assert set(m["packs"]) == set(AB_VARIANTS)
    assert m["packs"]["FlagsEmoji"]["count"] >= 250
    assert m["packs"]["FlagsEmoji2024"]["count"] == 200


def test_lang_flags_both_packs() -> None:
    for pack in AB_VARIANTS:
        assert lang_flag_icon_id("uz", pack_key=pack)
        assert lang_flag_icon_id("ru", pack_key=pack)
        assert lang_flag_icon_id("en", pack_key=pack)
        assert lang_flag_icon_id("tg", pack_key=pack)


def test_ab_pick_stable() -> None:
    assert pick_flag_pack(subject_id=1808327630) in AB_VARIANTS
    assert pick_flag_pack(subject_id=1808327630) == pick_flag_pack(subject_id=1808327630)


def test_flags_emoji_uz_id_known() -> None:
    assert lang_flag_icon_id("uz", pack_key="FlagsEmoji") == "5445378486711623503"


def test_search_icon_fallback() -> None:
    from tgplatform.shared.i18n.emoji_flags import search_flag_icon_id

    assert search_flag_icon_id(pack_key="FlagsEmoji") == "5188311512791393083"
    assert search_flag_icon_id(pack_key="FlagsEmoji2024") == "5188311512791393083"
