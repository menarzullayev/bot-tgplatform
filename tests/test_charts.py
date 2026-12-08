"""Analitika grafik pipeline testi — matplotlib haqiqiy PNG bayt qaytaradi."""

from __future__ import annotations

from tgplatform.modules.analytics.domain.results import StatsResult
from tgplatform.modules.analytics.infrastructure.charts import render_bar_chart, render_stats_png

_PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def test_bar_chart_returns_png() -> None:
    png = render_bar_chart("Test", {"A": 3, "B": 7, "C": 2})
    assert png[:8] == _PNG_MAGIC
    assert len(png) > 1000  # haqiqiy rasm, bo'sh emas


def test_bar_chart_dark_and_horizontal() -> None:
    png = render_bar_chart("Top", {"@a": 9, "@b": 4}, dark=True, horizontal=True)
    assert png[:8] == _PNG_MAGIC


def test_stats_png_renders() -> None:
    result: StatsResult = {
        "chat_id": 0,
        "messages": {"today": 0, "last_7d": 0, "last_30d": 0, "total": 0},
        "active_users": {"dau": 3, "wau": 10, "mau": 25},
        "member_growth": {
            "last_7d": {"joined": 0, "left": 0, "net": 0},
            "last_30d": {"joined": 0, "left": 0, "net": 0},
        },
        "top_users": [],
        "media_breakdown": {"photo": 12, "video": 5},
    }
    png = render_stats_png(result, dark=False)
    assert png[:8] == _PNG_MAGIC
    # bo'sh media bilan ham (placeholder) ishlaydi
    result["media_breakdown"] = {}
    assert render_stats_png(result, dark=True)[:8] == _PNG_MAGIC
