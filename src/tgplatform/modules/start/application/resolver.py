"""Start Rich template resolver — hybrid defaults + tenant.settings per lang."""

from __future__ import annotations

from typing import Any

from tgplatform.modules.start.domain.defaults import get_platform_default
from tgplatform.modules.start.domain.types import (
    StartButtonLayout,
    StartButtonSpec,
    StartRichTemplate,
    StartViewKey,
    parse_button_layout,
    parse_button_spec,
)


def _tenant_view_raw(settings: dict[str, Any], lang: str, view_key: StartViewKey) -> dict[str, Any]:
    start_rich = settings.get("start_rich")
    if not isinstance(start_rich, dict):
        return {}
    lang_block = start_rich.get(lang)
    if not isinstance(lang_block, dict):
        return {}
    view = lang_block.get(view_key)
    return view if isinstance(view, dict) else {}


def resolve_start_template(
    view_key: StartViewKey,
    lang: str,
    settings: dict[str, Any],
) -> StartRichTemplate:
    """Platform default + tenant ``start_rich.{lang}.{view_key}`` merge."""
    base = get_platform_default(view_key, lang)
    raw = _tenant_view_raw(settings, lang, view_key)

    html = str(raw["html"]) if raw.get("html") else base.html

    buttons: list[StartButtonSpec] = list(base.buttons)
    if isinstance(raw.get("buttons"), list):
        tenant_buttons: list[StartButtonSpec] = []
        for item in raw["buttons"]:
            spec = parse_button_spec(item)
            if spec is not None:
                tenant_buttons.append(spec)
        if tenant_buttons:
            buttons = tenant_buttons

    return StartRichTemplate(html=html, buttons=buttons)


def resolve_button_layout(settings: dict[str, Any], view_key: StartViewKey) -> StartButtonLayout:
    start_buttons = settings.get("start_buttons")
    if not isinstance(start_buttons, dict):
        return StartButtonLayout()
    return parse_button_layout(start_buttons.get(view_key))


def apply_button_layout(
    buttons: list[StartButtonSpec],
    layout: StartButtonLayout,
) -> list[StartButtonSpec]:
    """Tartib va yashirish — fixed action ID bo'yicha."""
    hidden = set(layout.hidden)
    visible = [b for b in buttons if b.visible and b.id not in hidden]
    if not layout.order:
        return visible
    by_id = {b.id: b for b in visible}
    ordered: list[StartButtonSpec] = []
    seen: set[str] = set()
    for btn_id in layout.order:
        if btn_id in by_id and btn_id not in seen:
            ordered.append(by_id[btn_id])
            seen.add(btn_id)
    for b in visible:
        if b.id not in seen:
            ordered.append(b)
    return ordered


def render_start_html(template: StartRichTemplate, context: dict[str, Any]) -> str:
    """HTML placeholder'larni to'ldiradi."""
    safe = {k: str(v) for k, v in context.items()}
    return template.html.format_map(_SafeFormat(safe))


class _SafeFormat(dict[str, str]):
    def __missing__(self, key: str) -> str:
        return ""
