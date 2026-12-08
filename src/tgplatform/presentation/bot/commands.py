"""Bot buyruqlar ro'yxati — setMyCommands uchun yagona manba (44 buyruq).

Har buyruq i18n kaliti (`cmd.<name>`) orqali 4 tilga tarjima qilinadi.
Telegram buyruq *nomlari* lotincha qoladi; faqat *tavsif* til bo'yicha o'zgaradi.

✅ = handler ulangan; 🔜 = reja (fallback "tez orada" javob beradi).
Telegram limiti: 100 buyruq; tavsif ≤256 belgi.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from tgplatform.shared.i18n import CORE_LANGS, DEFAULT_LANG

__all__ = [
    "BOT_COMMAND_KEYS",
    "build_all_localized_commands",
    "build_commands_for_lang",
]

#: (command, i18n kaliti) — Telegram menyusida shu tartibda ko'rinadi.
BOT_COMMAND_KEYS: list[tuple[str, str]] = [
    ("start", "cmd.start"),
    ("menu", "cmd.menu"),
    ("help", "cmd.help"),
    ("onboarding", "cmd.onboarding"),
    ("post", "cmd.post"),
    ("drafts", "cmd.drafts"),
    ("channels", "cmd.channels"),
    ("schedule", "cmd.schedule"),
    ("ai", "cmd.ai"),
    ("knowledge", "cmd.knowledge"),
    ("ask", "cmd.ask"),
    ("persona", "cmd.persona"),
    ("inbox", "cmd.inbox"),
    ("takeover", "cmd.takeover"),
    ("resolve", "cmd.resolve"),
    ("pause", "cmd.pause"),
    ("modsettings", "cmd.modsettings"),
    ("ban", "cmd.ban"),
    ("whitelist", "cmd.whitelist"),
    ("modstats", "cmd.modstats"),
    ("targets", "cmd.targets"),
    ("addtarget", "cmd.addtarget"),
    ("stories", "cmd.stories"),
    ("audit", "cmd.audit"),
    ("contacts", "cmd.contacts"),
    ("deals", "cmd.deals"),
    ("tags", "cmd.tags"),
    ("find", "cmd.find"),
    ("balance", "cmd.balance"),
    ("buy", "cmd.buy"),
    ("plan", "cmd.plan"),
    ("usage", "cmd.usage"),
    ("settings", "cmd.settings"),
    ("team", "cmd.team"),
    ("invite", "cmd.invite"),
    ("invites", "cmd.invites"),
    ("ref", "cmd.ref"),
    ("refs", "cmd.refs"),
    ("vanity", "cmd.vanity"),
    ("workspace", "cmd.workspace"),
    ("language", "cmd.language"),
    ("webapp", "cmd.webapp"),
    ("stats", "cmd.stats"),
    ("overview", "cmd.overview"),
    ("digest", "cmd.digest"),
    ("export", "cmd.export"),
    ("cancel", "cmd.cancel"),
    ("id", "cmd.id"),
    ("ping", "cmd.ping"),
    ("version", "cmd.version"),
]

_SEED_DIR = Path(__file__).resolve().parents[2] / "shared" / "i18n" / "seed"


@lru_cache
def _load_seed_lang(lang: str) -> dict[str, str]:
    path = _SEED_DIR / f"{lang}.json"
    if not path.is_file():
        return {}
    data: dict[str, str] = json.loads(path.read_text(encoding="utf-8"))
    return data


def build_commands_for_lang(lang: str) -> list[dict[str, str]]:
    """Berilgan til uchun Telegram ``setMyCommands`` payload'ini quradi."""
    texts = _load_seed_lang(lang)
    fallback = _load_seed_lang(DEFAULT_LANG)
    commands: list[dict[str, str]] = []
    for command, key in BOT_COMMAND_KEYS:
        description = texts.get(key) or fallback.get(key) or key
        commands.append({"command": command, "description": description})
    return commands


def build_all_localized_commands() -> dict[str, Any]:
    """Barcha core tillar + default (fallback) uchun buyruq ro'yxatlari."""
    out: dict[str, Any] = {"default_lang": DEFAULT_LANG, "languages": {}}
    for lang in CORE_LANGS:
        out["languages"][lang] = build_commands_for_lang(lang)
    out["default"] = build_commands_for_lang(DEFAULT_LANG)
    return out
