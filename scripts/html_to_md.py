#!/usr/bin/env python3
"""Minimal HTML -> markdown for Telegram dev pages (dev_page_content)."""

from __future__ import annotations

import re
import sys
from html.parser import HTMLParser
from pathlib import Path


class DevPageExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._in_content = False
        self._depth = 0
        self._buf: list[str] = []
        self._skip = False
        self._tag_stack: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "div":
            for k, v in attrs:
                if k == "id" and v == "dev_page_content_wrap":
                    self._in_content = True
                    self._depth = 1
                    return
            if self._in_content:
                self._depth += 1
        if not self._in_content:
            return
        self._tag_stack.append(tag)
        if tag in ("script", "style"):
            self._skip = True
            return
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            level = int(tag[1])
            self._buf.append("\n" + "#" * level + " ")
        elif tag == "p":
            self._buf.append("\n\n")
        elif tag == "br":
            self._buf.append("\n")
        elif tag == "li":
            self._buf.append("\n* ")
        elif tag == "code":
            self._buf.append("`")
        elif tag == "pre":
            self._buf.append("\n\n```\n")
        elif tag == "strong" or tag == "b":
            self._buf.append("**")
        elif tag == "em" or tag == "i":
            self._buf.append("_")
        elif tag == "hr":
            self._buf.append("\n\n---\n\n")
        elif tag == "blockquote":
            self._buf.append("\n\n> ")

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style") and self._skip:
            self._skip = False
        if not self._in_content:
            return
        if tag == "div":
            self._depth -= 1
            if self._depth <= 0:
                self._in_content = False
            return
        if self._skip:
            return
        if tag == "code":
            self._buf.append("`")
        elif tag == "pre":
            self._buf.append("\n```\n")
        elif tag in ("strong", "b", "em", "i"):
            self._buf.append("**" if tag in ("strong", "b") else "_")

    def handle_data(self, data: str) -> None:
        if self._in_content and not self._skip:
            self._buf.append(data)

    def text(self) -> str:
        raw = "".join(self._buf)
        raw = re.sub(r"[ \t]+\n", "\n", raw)
        raw = re.sub(r"\n{3,}", "\n\n", raw)
        return raw.strip() + "\n"


def main() -> None:
    html_path, md_path, source = sys.argv[1], sys.argv[2], sys.argv[3]
    html = Path(html_path).read_text(encoding="utf-8", errors="replace")
    p = DevPageExtractor()
    p.feed(html)
    body = p.text()
    if len(body) < 200:
        # fallback: strip tags roughly
        body = re.sub(r"<script[^>]*>.*?</script>", "", html, flags=re.S | re.I)
        body = re.sub(r"<style[^>]*>.*?</style>", "", body, flags=re.S | re.I)
        body = re.sub(r"<[^>]+>", " ", body)
        body = re.sub(r"\s+", " ", body).strip()
    header = f"""---
source: {source}
format: markdown
---

"""
    Path(md_path).write_text(header + body, encoding="utf-8")


if __name__ == "__main__":
    main()
