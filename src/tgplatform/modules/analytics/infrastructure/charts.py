"""Analitika grafiklari — matplotlib PNG (lazy). Bot rasm sifatida yuboradi.

Ranglar Claude Design dizayn-tokenlariga mos (#229ED9 / dark) — brend izchil.
matplotlib LAZY import (Agg backend, GUI yo'q); o'rnatilmasa tushunarli RuntimeError.
Import paytida hech narsa import qilinmaydi/chizilmaydi.
"""

from __future__ import annotations

from io import BytesIO
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from tgplatform.modules.analytics.infrastructure.service import StatsResult


# Dizayn tokenlari (claudeDesign/tgplatform :root bilan bir xil).
class _Palette:
    def __init__(self, *, dark: bool) -> None:
        if dark:
            self.bg = "#101926"
            self.text = "#e8eef6"
            self.muted = "#93a3b8"
            self.accent = "#3aaee4"
            self.grid = "#223046"
        else:
            self.bg = "#ffffff"
            self.text = "#0f172a"
            self.muted = "#64748b"
            self.accent = "#229ED9"
            self.grid = "#e6eaf0"


def _require_pyplot() -> Any:
    """matplotlib.pyplot ni lazy yuklaydi (Agg). Qaytish: pyplot moduli (untyped → Any)."""
    try:
        import matplotlib
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("matplotlib o'rnatilmagan — `uv sync --extra runtime`") from exc
    matplotlib.use("Agg")  # GUI-siz backend
    import matplotlib.pyplot as plt

    return plt


def render_bar_chart(
    title: str,
    data: dict[str, float],
    *,
    dark: bool = False,
    horizontal: bool = False,
) -> bytes:
    """Yagona, dizaynga mos bar-chartni PNG bayt sifatida qaytaradi."""
    plt = _require_pyplot()
    pal = _Palette(dark=dark)

    labels = list(data.keys())
    values = [float(v) for v in data.values()]

    fig, ax = plt.subplots(figsize=(7, 4), dpi=110)
    fig.patch.set_facecolor(pal.bg)
    ax.set_facecolor(pal.bg)

    if horizontal:
        ax.barh(labels, values, color=pal.accent)
        ax.invert_yaxis()
        ax.grid(axis="x", color=pal.grid, linewidth=0.6)
    else:
        ax.bar(labels, values, color=pal.accent)
        ax.grid(axis="y", color=pal.grid, linewidth=0.6)

    ax.set_title(title, color=pal.text, fontsize=14, fontweight="bold", loc="left", pad=12)
    ax.tick_params(colors=pal.muted)
    for spine in ax.spines.values():
        spine.set_visible(False)

    fig.tight_layout()
    buf = BytesIO()
    fig.savefig(buf, format="png", facecolor=pal.bg)
    plt.close(fig)
    return buf.getvalue()


def render_stats_png(stats: StatsResult, *, dark: bool = False) -> bytes:
    """`StatsResult` dan ikki panelli xulosa grafigi (faollik + media) — PNG bayt."""
    plt = _require_pyplot()
    pal = _Palette(dark=dark)

    au = stats["active_users"]
    media = stats["media_breakdown"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4), dpi=110)
    fig.patch.set_facecolor(pal.bg)

    # Panel 1 — DAU/WAU/MAU
    ax1.bar(["DAU", "WAU", "MAU"], [au["dau"], au["wau"], au["mau"]], color=pal.accent)
    ax1.set_title("Faol foydalanuvchilar", color=pal.text, fontweight="bold", loc="left")

    # Panel 2 — media taqsimot (bo'sh bo'lsa placeholder)
    if media:
        ax2.bar(list(media.keys()), [float(v) for v in media.values()], color=pal.accent)
    else:
        ax2.text(0.5, 0.5, "Ma'lumot yo'q", ha="center", va="center", color=pal.muted)
    ax2.set_title("Media taqsimot (30 kun)", color=pal.text, fontweight="bold", loc="left")

    for ax in (ax1, ax2):
        ax.set_facecolor(pal.bg)
        ax.tick_params(colors=pal.muted)
        ax.grid(axis="y", color=pal.grid, linewidth=0.6)
        for spine in ax.spines.values():
            spine.set_visible(False)

    fig.tight_layout()
    buf = BytesIO()
    fig.savefig(buf, format="png", facecolor=pal.bg)
    plt.close(fig)
    return buf.getvalue()
