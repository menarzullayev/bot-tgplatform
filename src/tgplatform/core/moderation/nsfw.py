"""NSFW rasm/video skoring — NudeNet (lazy) + ffmpeg kadr ajratish.

Bu modul tenant-bog'liq emas: u faqat sof skoring funksiyalarini beradi
(``score_image`` / ``score_video``). Eshik (threshold) qiyoslash va tenant
sozlamalari yuqori qatlamning (handler) zimmasida.

QAT'IY: og'ir/untyped kutubxonalar (``nudenet``, ``onnxruntime``) modul import
paytida EMAS, faqat birinchi ishlatishda (lazy) import qilinadi; o'rnatilmagan
bo'lsa tushunarli ``RuntimeError`` ko'tariladi. Import paytida hech qanday
tarmoq/AI/Telegram chaqiruvi yo'q.

Reuse: ``/home/nsn/Telegram/modbot/main.py`` (``score_image`` / ``score_video``),
lekin global ``cid``/``threshold`` holatisiz va sof ``float`` qaytaruvchi
kontraktga moslab qayta yozildi.
"""

from __future__ import annotations

import asyncio
import glob
import os
import shutil
import subprocess
import tempfile
import threading
from typing import TYPE_CHECKING, Any, Final, Protocol

if TYPE_CHECKING:
    from collections.abc import Sequence

# NudeNet explicit klass allowlist'i — faqat shu yorliqlar "explicit" hisoblanadi.
# Env orqali override qilish handler/config qatlamining ishi; bu yerda barqaror
# default konstanta.
EXPLICIT_LABELS: Final[frozenset[str]] = frozenset(
    {
        "FEMALE_GENITALIA_EXPOSED",
        "MALE_GENITALIA_EXPOSED",
        "FEMALE_BREAST_EXPOSED",
        "MALE_BREAST_EXPOSED",
        "BUTTOCKS_EXPOSED",
        "ANUS_EXPOSED",
        "FEET_EXPOSED",
        "BELLY_EXPOSED",
        "ARMPITS_EXPOSED",
    },
)

# NudeNet ONNX modeli yo'li (env orqali sozlanadi). Bo'sh bo'lsa NudeNet o'zining
# ichki standart modelini yuklaydi.
_MODEL_PATH_ENV: Final[str] = "NUDENET_ONNX_PATH"
_FFMPEG_BIN_ENV: Final[str] = "FFMPEG_BIN"
_FFMPEG_TIMEOUT_SEC: Final[int] = 120
_DEFAULT_VIDEO_FRAMES: Final[int] = 15


class _Detector(Protocol):
    """NudeNet ``NudeDetector`` ning bizga kerakli minimal yuzasi."""

    def detect(self, image_path: str) -> Sequence[dict[str, Any]]: ...


# Lazy singleton detektor + uni yaratishni himoyalovchi qulf (thread-safe).
_detector: _Detector | None = None
_detector_lock: Final[threading.Lock] = threading.Lock()


def _build_detector() -> _Detector:
    """NudeNet detektorini yaratadi (LAZY import). Kutubxona yo'q bo'lsa xato."""
    try:
        # onnxruntime — nudenet'ning tranzitiv bog'liqligi; ikkalasi ham og'ir va
        # untyped, shuning uchun shu yerda lazy import qilinadi.
        from nudenet import NudeDetector
    except ImportError as exc:  # pragma: no cover - o'rnatilmagan muhitda
        raise RuntimeError(
            "NudeNet o'rnatilmagan. NSFW skoring uchun 'nudenet' va 'onnxruntime' "
            "paketlarini o'rnating (pip install nudenet onnxruntime).",
        ) from exc

    model_path = os.getenv(_MODEL_PATH_ENV, "").strip()
    detector: _Detector
    if model_path:
        detector = NudeDetector(model_path=model_path)
    else:
        detector = NudeDetector()
    return detector


def _get_detector() -> _Detector:
    """Lazy singleton detektorni qaytaradi (birinchi chaqiruvda yaratiladi)."""
    global _detector
    if _detector is None:
        with _detector_lock:
            if _detector is None:
                _detector = _build_detector()
    return _detector


def _label_of(det: dict[str, Any]) -> str:
    raw = det.get("class") or det.get("label") or ""
    return str(raw)


def _confidence_of(det: dict[str, Any]) -> float:
    try:
        return float(det.get("score", 0.0))
    except (TypeError, ValueError):
        return 0.0


def _score_image_sync(path: str) -> float:
    """Bitta rasm uchun explicit ehtimol (0..1) — bloklovchi (sync) ish."""
    detections = _get_detector().detect(path) or []
    scores = [
        _confidence_of(det) for det in detections if _label_of(det) in EXPLICIT_LABELS
    ]
    return max(scores, default=0.0)


async def score_image(path: str) -> float:
    """Rasm uchun explicit kontent ehtimolini (0..1) qaytaradi.

    NudeNet detektsiyasini ishga soladi va EXPLICIT_LABELS to'plamiga tushadigan
    eng yuqori ishonch (confidence) skorini qaytaradi. Hech qanday explicit yorliq
    topilmasa ``0.0`` qaytadi.

    Og'ir CPU/IO ishi bo'lgani uchun bloklovchi qism alohida ip (thread)da
    bajariladi — event loop bloklanmaydi.

    Raises:
        RuntimeError: NudeNet/onnxruntime o'rnatilmagan bo'lsa.
    """
    return await asyncio.to_thread(_score_image_sync, path)


def _extract_frames(path: str, frames: int, out_dir: str) -> None:
    """ffmpeg bilan videodan ``frames`` ta kadr ajratadi (LAZY subprocess)."""
    ffmpeg_bin = os.getenv(_FFMPEG_BIN_ENV, "ffmpeg")
    pattern = os.path.join(out_dir, "f%03d.jpg")
    try:
        subprocess.run(
            [
                ffmpeg_bin,
                "-y",
                "-i",
                path,
                "-vf",
                "fps=1",
                "-frames:v",
                str(int(frames)),
                pattern,
            ],
            capture_output=True,
            timeout=_FFMPEG_TIMEOUT_SEC,
            check=False,
        )
    except FileNotFoundError as exc:
        raise RuntimeError(
            f"ffmpeg topilmadi ({ffmpeg_bin!r}). Video skoring uchun ffmpeg "
            "o'rnatilgan bo'lishi yoki FFMPEG_BIN env to'g'ri bo'lishi kerak.",
        ) from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(
            f"ffmpeg kadr ajratish {_FFMPEG_TIMEOUT_SEC}s ichida tugamadi.",
        ) from exc


def _score_video_sync(path: str, frames: int) -> float:
    """Video uchun eng yuqori kadr explicit skori (0..1) — bloklovchi (sync)."""
    tmp_dir = tempfile.mkdtemp(prefix="tgp_nsfw_")
    try:
        _extract_frames(path, frames, tmp_dir)
        best = 0.0
        for frame_path in sorted(glob.glob(os.path.join(tmp_dir, "*.jpg"))):
            score = _score_image_sync(frame_path)
            if score > best:
                best = score
        return best
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


async def score_video(path: str, frames: int = _DEFAULT_VIDEO_FRAMES) -> float:
    """Video uchun explicit kontent ehtimolini (0..1) qaytaradi.

    ffmpeg yordamida (sekundiga 1 kadr) ko'pi bilan ``frames`` ta kadr ajratadi,
    har birini ``score_image`` mantig'i bilan baholaydi va kadrlar bo'yicha eng
    yuqori skorni qaytaradi. Kadr topilmasa ``0.0`` qaytadi.

    Og'ir ish alohida ip (thread)da bajariladi — event loop bloklanmaydi.

    Args:
        path: Lokal video fayl yo'li.
        frames: Ajratiladigan maksimal kadrlar soni (default 15).

    Raises:
        RuntimeError: NudeNet/onnxruntime yoki ffmpeg o'rnatilmagan/ishlamasa.
    """
    return await asyncio.to_thread(_score_video_sync, path, frames)
