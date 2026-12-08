"""Message effect allowlist va resolve."""

from tgplatform.shared.telegram.message_effects import (
    DEFAULT_PICKER_EFFECT_ID,
    DEFAULT_SELECTED_EFFECT_ID,
    resolve_message_effect_id,
)


def test_defaults_fire_and_party() -> None:
    assert DEFAULT_PICKER_EFFECT_ID == "5104841245755180586"
    assert DEFAULT_SELECTED_EFFECT_ID == "5046509860389126442"


def test_resolve_by_emoji() -> None:
    assert resolve_message_effect_id("🔥", default=None) == DEFAULT_PICKER_EFFECT_ID
    assert resolve_message_effect_id("🎉", default=None) == DEFAULT_SELECTED_EFFECT_ID


def test_resolve_empty_uses_default() -> None:
    assert (
        resolve_message_effect_id("", default=DEFAULT_PICKER_EFFECT_ID) == DEFAULT_PICKER_EFFECT_ID
    )


def test_invalid_returns_none() -> None:
    assert resolve_message_effect_id("not-an-effect", default=None) is None
