"""Media yordamchilari: ovozli xabarni matnga, rasmni vision content-blokga.

Ikki public funksiya:

- ``transcribe(path, model='base')`` — ovoz/audio faylini matnga aylantiradi.
  ``faster_whisper`` LAZY (funksiya ichida) import qilinadi. Paket o'rnatilmagan
  bo'lsa tushunarli ``RuntimeError`` ko'tariladi.
- ``image_block(path)`` — rasmni Claude messages (vision) API uchun base64
  content-blokga aylantiradi. PIL/ML kerak emas: media_type faqat fayl
  kengaytmasidan aniqlanadi.

Modul import paytida HECH QANDAY og'ir kutubxona import qilinmaydi va hech qanday
tarmoq/AI/Telegram chaqiruvi bo'lmaydi. WhisperModel'lar (model nomi bo'yicha)
birinchi ishlatishda lazy yaratiladi va keshlanadi.
"""

from __future__ import annotations

import base64
import threading
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from faster_whisper import WhisperModel

# Model nomi -> yuklangan WhisperModel keshi (process-darajada qayta ishlatish uchun).
_MODELS: dict[str, WhisperModel] = {}
_MODELS_LOCK = threading.Lock()

# Fayl kengaytmasi -> Claude vision tomonidan qo'llab-quvvatlanadigan media_type.
_MIME: dict[str, str] = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".gif": "image/gif",
}
_DEFAULT_MIME = "image/jpeg"


def _load_model(model: str) -> WhisperModel:
    """Berilgan nomli WhisperModel'ni lazy yuklaydi va keshlaydi.

    ``faster_whisper`` o'rnatilmagan bo'lsa ``RuntimeError`` ko'taradi.
    """
    cached = _MODELS.get(model)
    if cached is not None:
        return cached

    with _MODELS_LOCK:
        cached = _MODELS.get(model)
        if cached is not None:
            return cached
        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:  # pragma: no cover - muhitga bog'liq
            raise RuntimeError(
                "Ovozni matnga aylantirish uchun 'faster-whisper' o'rnatilmagan. "
                "O'rnatish: pip install 'tgplatform[ml]'."
            ) from exc
        instance: WhisperModel = WhisperModel(model, device="cpu", compute_type="int8")
        _MODELS[model] = instance
        return instance


def transcribe(path: str, model: str = "base") -> str:
    """Ovoz/audio faylini matnga aylantiradi (faster-whisper, lokal).

    Args:
        path: Audio fayl yo'li.
        model: Whisper model nomi (masalan ``base``, ``small``, ``medium``).

    Returns:
        Transkripsiya matni (bo'sh bo'lishi mumkin).

    Raises:
        RuntimeError: ``faster_whisper`` o'rnatilmagan yoki transkripsiya muvaffaqiyatsiz.
    """
    whisper_model = _load_model(model)
    try:
        segments, _info = whisper_model.transcribe(path, beam_size=1)
        text: str = " ".join(segment.text for segment in segments).strip()
    except Exception as exc:  # tashqi C-kengaytma har xil xato turlari berishi mumkin
        raise RuntimeError(f"Transkripsiya muvaffaqiyatsiz: {exc}") from exc
    return text


def image_block(path: str) -> dict[str, Any]:
    """Rasmni Claude messages API uchun base64 image content-blokga aylantiradi.

    media_type faqat fayl kengaytmasidan aniqlanadi (PIL kerak emas); noma'lum
    kengaytma uchun ``image/jpeg`` ishlatiladi.

    Args:
        path: Rasm fayli yo'li.

    Returns:
        ``{"type": "image", "source": {...}}`` ko'rinishidagi content-blok.

    Raises:
        RuntimeError: Faylni o'qib bo'lmasa.
    """
    file_path = Path(path)
    media_type = _MIME.get(file_path.suffix.lower(), _DEFAULT_MIME)
    try:
        raw = file_path.read_bytes()
    except OSError as exc:
        raise RuntimeError(f"Rasmni o'qib bo'lmadi: {path}: {exc}") from exc
    data = base64.standard_b64encode(raw).decode("ascii")
    return {
        "type": "image",
        "source": {"type": "base64", "media_type": media_type, "data": data},
    }
