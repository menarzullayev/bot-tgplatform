"""Start template editor — CRUD, preset, import/export, preview."""

from __future__ import annotations

import copy
from typing import Any

from tgplatform.modules.start.application.meta import (
    DEFAULT_BUTTON_LABELS,
    HTML_PLACEHOLDERS,
    START_VIEW_KEYS,
    VIEW_BUTTON_CATALOG,
    VIEW_LABELS,
)
from tgplatform.modules.start.application.resolver import (
    apply_button_layout,
    render_start_html,
    resolve_button_layout,
    resolve_start_template,
)
from tgplatform.modules.start.domain.defaults import get_platform_default
from tgplatform.modules.start.domain.types import StartButtonSpec, StartViewKey, parse_button_spec
from tgplatform.modules.start.presentation.webapp import resolve_webapp_url
from tgplatform.shared.i18n import CORE_LANGS, DEFAULT_LANG, t
from tgplatform.shared.telegram.rich_message import build_styled_inline_keyboard, send_rich_message
from tgplatform.shared.templates import INDUSTRIES, get_template


def _button_to_dict(spec: StartButtonSpec) -> dict[str, Any]:
    return {
        "id": spec.id,
        "label": spec.label,
        "action": spec.action,
        "callback_data": spec.callback_data,
        "style": spec.style,
        "icon_custom_emoji_id": spec.icon_custom_emoji_id,
        "visible": spec.visible,
    }


def _template_to_dict(tmpl: Any) -> dict[str, Any]:
    return {
        "html": tmpl.html,
        "buttons": [_button_to_dict(b) for b in tmpl.buttons],
    }


def _sample_context(view_key: StartViewKey) -> dict[str, str]:
    samples: dict[str, str] = {
        "name": "Ali",
        "channels": "3",
        "contacts": "128",
        "pending": "2",
        "onboarding_row": "<tr><td>🚀 Onboarding</td><td>3/5</td></tr>",
        "done": "2",
        "total": "5",
        "checklist_lines": "✅ Shablon<br/>⬜ Salom xabar",
        "signup_body": "So'rovingiz ko'rib chiqilmoqda.",
        "tenants": "2",
        "tenant_users": "5",
        "linked_accounts": "3",
        "linked_owners": "2",
        "active_accounts": "3",
    }
    keys = HTML_PLACEHOLDERS.get(view_key, ())
    return {k: samples.get(k, "") for k in keys}


def get_editor_meta() -> dict[str, Any]:
    return {
        "views": [
            {
                "key": k,
                "label": VIEW_LABELS[k],
                "placeholders": list(HTML_PLACEHOLDERS.get(k, ())),
                "button_catalog": list(VIEW_BUTTON_CATALOG.get(k, ())),
            }
            for k in START_VIEW_KEYS
        ],
        "languages": list(CORE_LANGS),
        "default_lang": DEFAULT_LANG,
        "button_styles": ["primary", "success", "danger"],
        "industries": [{"code": c.value, "icon": get_template(c).icon} for c in INDUSTRIES],
    }


def get_effective(
    settings: dict[str, Any],
    *,
    lang: str,
    view_key: StartViewKey,
) -> dict[str, Any]:
    """Platform default + tenant override (merged)."""
    tmpl = resolve_start_template(view_key, lang, settings)
    layout = resolve_button_layout(settings, view_key)
    raw = settings.get("start_rich") or {}
    lang_block = raw.get(lang) if isinstance(raw, dict) else {}
    view_raw = lang_block.get(view_key) if isinstance(lang_block, dict) else None
    has_override = isinstance(view_raw, dict) and bool(view_raw.get("html"))
    return {
        "view_key": view_key,
        "lang": lang,
        "has_override": has_override,
        "html": tmpl.html,
        "buttons": [_button_to_dict(b) for b in tmpl.buttons],
        "button_layout": {"order": layout.order, "hidden": layout.hidden},
        "preview_html": render_start_html(tmpl, _sample_context(view_key)),
    }


def get_all_overrides(settings: dict[str, Any]) -> dict[str, Any]:
    start_rich = settings.get("start_rich")
    start_buttons = settings.get("start_buttons")
    return {
        "start_rich": copy.deepcopy(start_rich) if isinstance(start_rich, dict) else {},
        "start_buttons": copy.deepcopy(start_buttons) if isinstance(start_buttons, dict) else {},
    }


def save_view(
    settings: dict[str, Any],
    *,
    lang: str,
    view_key: StartViewKey,
    html: str,
    buttons: list[dict[str, Any]] | None,
    button_layout: dict[str, Any] | None,
) -> dict[str, Any]:
    """Tenant settings patch qaytaradi (to'liq settings emas)."""
    patch: dict[str, Any] = {}
    raw_rich = settings.get("start_rich")
    start_rich: dict[str, Any] = copy.deepcopy(raw_rich) if isinstance(raw_rich, dict) else {}
    lang_block = start_rich.setdefault(lang, {})
    view_block: dict[str, Any] = {"html": html.strip()}
    if buttons is not None:
        view_block["buttons"] = buttons
    lang_block[view_key] = view_block
    patch["start_rich"] = start_rich

    if button_layout is not None:
        raw_buttons = settings.get("start_buttons")
        start_buttons: dict[str, Any] = (
            copy.deepcopy(raw_buttons) if isinstance(raw_buttons, dict) else {}
        )
        start_buttons[view_key] = {
            "order": list(button_layout.get("order") or []),
            "hidden": list(button_layout.get("hidden") or []),
        }
        patch["start_buttons"] = start_buttons
    return patch


def reset_view(settings: dict[str, Any], *, lang: str, view_key: StartViewKey) -> dict[str, Any]:
    patch: dict[str, Any] = {}
    raw_rich = settings.get("start_rich")
    start_rich: dict[str, Any] = copy.deepcopy(raw_rich) if isinstance(raw_rich, dict) else {}
    lang_block = start_rich.get(lang)
    if isinstance(lang_block, dict) and view_key in lang_block:
        del lang_block[view_key]
        if not lang_block:
            del start_rich[lang]
        patch["start_rich"] = start_rich
    raw_buttons = settings.get("start_buttons")
    start_buttons: dict[str, Any] = (
        copy.deepcopy(raw_buttons) if isinstance(raw_buttons, dict) else {}
    )
    if view_key in start_buttons:
        del start_buttons[view_key]
        patch["start_buttons"] = start_buttons
    return patch


def build_industry_preset_html(industry: str, lang: str, *, business: str = "Biznes") -> str:
    """Industry greeting'dan customer welcome HTML."""
    tmpl = get_template(industry)
    greeting = t(tmpl.greeting_key, lang, business=business)
    return f"<h2>{greeting}</h2><p><i>Savolingizni yozing — yordam beramiz.</i></p>"


def apply_industry_preset(
    settings: dict[str, Any],
    *,
    industry: str,
    lang: str,
    view_key: StartViewKey = "customer",
    business: str = "Biznes",
) -> dict[str, Any]:
    html = build_industry_preset_html(industry, lang, business=business)
    default = get_platform_default(view_key, lang)
    return save_view(
        settings,
        lang=lang,
        view_key=view_key,
        html=html,
        buttons=[_button_to_dict(b) for b in default.buttons],
        button_layout=None,
    )


def export_config(settings: dict[str, Any]) -> dict[str, Any]:
    overrides = get_all_overrides(settings)
    return {
        "version": 1,
        "start_rich": overrides["start_rich"],
        "start_buttons": overrides["start_buttons"],
    }


def import_config(settings: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
    patch: dict[str, Any] = {}
    if isinstance(payload.get("start_rich"), dict):
        patch["start_rich"] = payload["start_rich"]
    if isinstance(payload.get("start_buttons"), dict):
        patch["start_buttons"] = payload["start_buttons"]
    return patch


async def send_preview(
    *,
    bot_token: str,
    chat_id: int,
    tenant_slug: str,
    settings: dict[str, Any],
    lang: str,
    view_key: StartViewKey,
    html_override: str | None = None,
    buttons_override: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Owner chat'iga preview yuboradi."""
    if html_override:
        tmpl = resolve_start_template(view_key, lang, settings)
        buttons = tmpl.buttons
        if buttons_override is not None:
            specs = [
                parse_button_spec(
                    b, fallback_label=DEFAULT_BUTTON_LABELS.get(str(b.get("id", "")), "")
                )
                for b in buttons_override
            ]
            buttons = [spec for spec in specs if spec is not None]
            buttons = [b for b in buttons if b is not None]
        from tgplatform.modules.start.domain.types import StartRichTemplate

        tmpl = StartRichTemplate(html=html_override, buttons=buttons)
    else:
        tmpl = resolve_start_template(view_key, lang, settings)

    layout = resolve_button_layout(settings, view_key)
    buttons = apply_button_layout(tmpl.buttons, layout)
    webapp_url = resolve_webapp_url(tenant_slug=tenant_slug, settings=settings)
    html = render_start_html(tmpl, _sample_context(view_key))
    markup = build_styled_inline_keyboard(buttons, webapp_url=webapp_url)
    result = await send_rich_message(bot_token, chat_id, html, reply_markup=markup)
    return {"message_id": result.get("message_id"), "ok": True}
