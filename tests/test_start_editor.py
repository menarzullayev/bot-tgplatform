"""Start template editor service tests."""

from __future__ import annotations

from typing import Any

from tgplatform.modules.start.application.editor import (
    apply_industry_preset,
    export_config,
    get_effective,
    import_config,
    reset_view,
    save_view,
)


def test_save_and_get_effective() -> None:
    settings: dict[str, Any] = {}
    patch = save_view(
        settings,
        lang="uz",
        view_key="customer",
        html="<h2>Test {name}</h2>",
        buttons=[
            {"id": "cust:ask", "label": "Savol", "action": "callback", "callback_data": "cust:ask"}
        ],
        button_layout={"order": ["cust:ask"], "hidden": []},
    )
    merged = {**settings, **patch}
    eff = get_effective(merged, lang="uz", view_key="customer")
    assert eff["has_override"] is True
    assert "{name}" in eff["html"]
    assert "Ali" in eff["preview_html"]


def test_reset_view() -> None:
    settings = {"start_rich": {"uz": {"customer": {"html": "<p>x</p>"}}}}
    patch = reset_view(settings, lang="uz", view_key="customer")
    merged = {**settings, **patch}
    eff = get_effective(merged, lang="uz", view_key="customer")
    assert eff["has_override"] is False


def test_export_import() -> None:
    settings = {
        "start_rich": {"uz": {"intent": {"html": "<p>i</p>"}}},
        "start_buttons": {"intent": {"order": [], "hidden": []}},
    }
    blob = export_config(settings)
    patch = import_config({}, blob)
    assert "start_rich" in patch


def test_industry_preset() -> None:
    patch = apply_industry_preset({}, industry="restaurant", lang="uz")
    merged = patch
    eff = get_effective(merged, lang="uz", view_key="customer")
    assert eff["has_override"] is True
    assert len(eff["html"]) > 10
