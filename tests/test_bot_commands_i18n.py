"""Bot buyruqlari i18n — seed fayllar va build_commands_for_lang."""

from __future__ import annotations

from tgplatform.presentation.bot.commands import BOT_COMMAND_KEYS, build_commands_for_lang
from tgplatform.shared.i18n import CORE_LANGS, DEFAULT_LANG


def test_all_langs_have_command_descriptions() -> None:
    keys = {key for _, key in BOT_COMMAND_KEYS}
    for lang in CORE_LANGS:
        commands = build_commands_for_lang(lang)
        assert len(commands) == len(BOT_COMMAND_KEYS)
        for item in commands:
            assert item["command"]
            assert item["description"]
            assert item["description"] != item["command"]
        described_keys = {f"cmd.{c['command']}" for c in commands}
        assert keys == described_keys


def test_fallback_to_default_lang() -> None:
    commands = build_commands_for_lang(DEFAULT_LANG)
    start = next(c for c in commands if c["command"] == "start")
    assert start["description"] == build_commands_for_lang("en")[0]["description"]
