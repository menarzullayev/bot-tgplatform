#!/usr/bin/env python3
"""Changelog dan versiya bo'yicha ajratish (9.1+ tahlil uchun)."""

from __future__ import annotations

import re
import sys
from pathlib import Path


def split_versions(text: str) -> dict[str, str]:
    # **Bot API X.Y** dan keyingi blok
    parts = re.split(r"(?=\n\*\*Bot API \d+\.\d+\*\*)", text)
    out: dict[str, str] = {}
    for part in parts:
        m = re.search(r"\*\*Bot API (\d+\.\d+)\*\*", part)
        if m:
            out[m.group(1)] = part.strip()
    return out


def main() -> None:
    src = Path(sys.argv[1])
    out_dir = Path(sys.argv[2]) / "changelog-by-version"
    out_dir.mkdir(parents=True, exist_ok=True)
    text = src.read_text(encoding="utf-8")
    # frontmatter skip
    if text.startswith("---"):
        text = text.split("---", 2)[-1]
    versions = split_versions(text)
    for ver, body in versions.items():
        (out_dir / f"bot-api-{ver}.md").write_text(
            f"---\nversion: {ver}\nsource: https://core.telegram.org/bots/api-changelog\n---\n\n{body}\n",
            encoding="utf-8",
        )
    # 9.1+ index
    new = [
        v
        for v in sorted(versions.keys(), key=lambda x: tuple(map(int, x.split("."))))
        if tuple(map(int, v.split("."))) >= (9, 1)
    ]
    idx = ["# Bot API 9.1+ (yangi o'zgarishlar)\n\n"] + [
        f"- [Bot API {v}](./bot-api-{v}.md)" for v in new
    ]
    (out_dir / "INDEX-9.1-plus.md").write_text("\n".join(idx) + "\n", encoding="utf-8")
    print(f"Versions: {len(versions)}, 9.1+: {len(new)} -> {out_dir}")


if __name__ == "__main__":
    main()
