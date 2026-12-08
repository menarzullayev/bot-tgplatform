"""Modul yorliqlari."""

from __future__ import annotations

from tgplatform.shared.i18n.module_labels import (
    format_module_labels_html,
    format_module_labels_plain,
)


def test_module_labels_plain() -> None:
    text = format_module_labels_plain(("ai", "crm", "inbox"), "uz")
    assert "AI yordamchi" in text
    assert "Kiruvchi xabarlar" in text
    assert "ai," not in text


def test_module_labels_html_grouped() -> None:
    html = format_module_labels_html(("ai", "crm", "billing", "settings", "inbox"), "uz")
    assert "Asosiy" in html
    assert "Qo'shimcha" in html
    assert "Kiruvchi" in html
