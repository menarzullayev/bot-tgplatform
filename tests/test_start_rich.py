"""Start Rich resolver va markup testlari."""

from __future__ import annotations

from tgplatform.modules.start.application.resolver import (
    apply_button_layout,
    render_start_html,
    resolve_start_template,
)
from tgplatform.modules.start.domain.types import StartButtonLayout, StartButtonSpec
from tgplatform.modules.start.presentation.webapp import resolve_webapp_url
from tgplatform.shared.telegram.rich_message import build_styled_inline_keyboard


def test_resolve_tenant_html_override() -> None:
    settings = {
        "start_rich": {
            "uz": {
                "customer": {
                    "html": "<h2>Custom {name}</h2>",
                }
            }
        }
    }
    tmpl = resolve_start_template("customer", "uz", settings)
    html = render_start_html(tmpl, {"name": "Ali"})
    assert html == "<h2>Custom Ali</h2>"


def test_button_layout_order_and_hidden() -> None:
    buttons = [
        StartButtonSpec(id="a", label="A", callback_data="a"),
        StartButtonSpec(id="b", label="B", callback_data="b"),
        StartButtonSpec(id="c", label="C", callback_data="c"),
    ]
    layout = StartButtonLayout(order=["c", "a"], hidden=["b"])
    out = apply_button_layout(buttons, layout)
    assert [b.id for b in out] == ["c", "a"]


def test_styled_webapp_button() -> None:
    spec = StartButtonSpec(
        id="web_app",
        label="App",
        action="web_app",
        style="primary",
    )
    kb = build_styled_inline_keyboard([spec], webapp_url="https://app.example.com/acme")
    row = kb["inline_keyboard"][0][0]
    assert row["style"] == "primary"
    assert row["web_app"]["url"] == "https://app.example.com/acme"


def test_webapp_slug_url() -> None:
    url = resolve_webapp_url(tenant_slug="my-shop", settings={})
    assert url.endswith("/app/my-shop")


def test_webapp_button_skipped_for_http() -> None:
    spec = StartButtonSpec(id="web_app", label="App", action="web_app")
    kb = build_styled_inline_keyboard([spec], webapp_url="http://127.0.0.1:8001/app/x")
    assert kb["inline_keyboard"] == []


def test_webapp_override() -> None:
    url = resolve_webapp_url(
        tenant_slug="ignored",
        settings={"webapp_url_override": "https://custom.app/"},
    )
    assert url == "https://custom.app"
