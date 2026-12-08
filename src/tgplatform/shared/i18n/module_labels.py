"""Modul slug → foydalanuvchiga ko'rinadigan nom."""

from __future__ import annotations

from tgplatform.shared.i18n import t

__all__ = ["CORE_MODULE_CODES", "format_module_labels_html", "format_module_labels_plain"]

CORE_MODULE_CODES: frozenset[str] = frozenset({"ai", "crm", "billing", "settings"})


def _module_label(code: str, lang: str) -> str:
    key = f"module.label.{code}"
    label = t(key, lang)
    return label if label != key else code


def format_module_labels_html(modules: tuple[str, ...] | list[str], lang: str) -> str:
    """Modullarni asosiy + qo'shimcha qatorlarda (odam tili)."""
    core = [_module_label(m, lang) for m in modules if m in CORE_MODULE_CODES]
    extra = [_module_label(m, lang) for m in modules if m not in CORE_MODULE_CODES]
    parts: list[str] = []
    if core:
        parts.append(t("platform_setup.modules_core_line", lang, modules=" · ".join(core)))
    if extra:
        parts.append(t("platform_setup.modules_extra_line", lang, modules=" · ".join(extra)))
    return "".join(f"<p>{part}</p>" for part in parts)


def format_module_labels_plain(modules: tuple[str, ...] | list[str], lang: str) -> str:
    """Modul nomlari — oddiy matn (onboarding wizard)."""
    return " · ".join(_module_label(m, lang) for m in modules)
