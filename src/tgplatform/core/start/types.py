"""Start experience turlari — Bosqich 1 Rich welcome schema."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal, cast

StartViewKey = Literal[
    "root_home",
    "staff_home",
    "staff_checklist",
    "customer",
    "signup",
    "intent",
    "marketplace",
]

ButtonAction = Literal["callback", "web_app", "url"]
ButtonStyle = Literal["primary", "success", "danger"] | None


@dataclass(frozen=True)
class StartButtonSpec:
    """Bitta /start tugmasi — template JSON va platform defaultlari."""

    id: str
    label: str
    action: ButtonAction = "callback"
    callback_data: str | None = None
    style: ButtonStyle = None
    icon_custom_emoji_id: str | None = None
    url: str | None = None
    visible: bool = True


@dataclass
class StartRichTemplate:
    """Per-view Rich welcome (HTML + tugmalar)."""

    html: str
    buttons: list[StartButtonSpec] = field(default_factory=list)


@dataclass
class StartButtonLayout:
    """Tenant tugma tartibi va yashirish (fixed action + order)."""

    order: list[str] = field(default_factory=list)
    hidden: list[str] = field(default_factory=list)


def parse_button_layout(raw: Any) -> StartButtonLayout:
    if not isinstance(raw, dict):
        return StartButtonLayout()
    order = raw.get("order")
    hidden = raw.get("hidden")
    return StartButtonLayout(
        order=[str(x) for x in order] if isinstance(order, list) else [],
        hidden=[str(x) for x in hidden] if isinstance(hidden, list) else [],
    )


def parse_button_spec(raw: Any, *, fallback_label: str = "") -> StartButtonSpec | None:
    if not isinstance(raw, dict):
        return None
    btn_id = str(raw.get("id") or "")
    if not btn_id:
        return None
    action_raw = str(raw.get("action") or "callback")
    action: ButtonAction = (
        cast(ButtonAction, action_raw)
        if action_raw in ("callback", "web_app", "url")
        else "callback"
    )
    style_raw = raw.get("style")
    style: ButtonStyle = None
    if style_raw in ("primary", "success", "danger"):
        style = style_raw
    return StartButtonSpec(
        id=btn_id,
        label=str(raw.get("label") or fallback_label),
        action=action,
        callback_data=str(raw.get("callback_data") or raw.get("id") or btn_id)
        if action == "callback"
        else None,
        style=style,
        icon_custom_emoji_id=(
            str(raw["icon_custom_emoji_id"]) if raw.get("icon_custom_emoji_id") else None
        ),
        url=str(raw["url"]) if raw.get("url") else None,
        visible=bool(raw.get("visible", True)),
    )
