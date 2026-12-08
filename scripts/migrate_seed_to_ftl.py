"""One-time migration: seed JSON (uz/ru/en/tg) -> Fluent locales/<lang>/messages.ftl (0008.37).

Message ids cannot contain dots, so ``lang.choose`` is written as ``lang-choose``
(loader maps ``-`` back to ``.``; no key contains a dash, checked below).
Placeholders ``{name}`` become ``{ $name }``. A value that has a newline or leading or
trailing spaces is written as string literals, so Fluent keeps every character.

Usage: python -X utf8 -I scripts/migrate_seed_to_ftl.py <seed_dir> <locales_dir>
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

LANGS = ("uz", "ru", "en", "tg")
PLACEHOLDER = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")


def ftl_id(key: str) -> str:
    if "-" in key:
        raise ValueError(f"key contains '-': {key}")
    return key.replace(".", "-")


def literal(text: str) -> str:
    escaped = text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\u000A")
    return '{ "' + escaped + '" }'


def encode(value: str) -> str:
    if "{" in PLACEHOLDER.sub("", value) or "}" in PLACEHOLDER.sub("", value):
        raise ValueError(f"stray brace in {value!r}")
    needs_literal = "\n" in value or value != value.strip()
    out: list[str] = []
    pos = 0
    for match in PLACEHOLDER.finditer(value):
        text = value[pos : match.start()]
        if text:
            out.append(literal(text) if needs_literal else text)
        out.append("{ $" + match.group(1) + " }")
        pos = match.end()
    tail = value[pos:]
    if tail:
        out.append(literal(tail) if needs_literal else tail)
    return "".join(out)


def main(seed_dir: Path, locales_dir: Path) -> None:
    for lang in LANGS:
        data: dict[str, str] = json.loads((seed_dir / f"{lang}.json").read_text(encoding="utf-8"))
        lines = [
            f"# {lang}: platform default texts (migrated from seed/{lang}.json, 0008.37).",
            "# Placeholders: { $name }. Edit here, not in the database.",
            "",
        ]
        for key, value in data.items():
            lines.append(f"{ftl_id(key)} = {encode(value)}")
        target = locales_dir / lang / "messages.ftl"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        print(f"{lang}: {len(data)} messages -> {target}")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
